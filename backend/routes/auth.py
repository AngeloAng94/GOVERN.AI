from fastapi import APIRouter, HTTPException, Depends, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone, timedelta
from typing import Optional
import uuid
import logging

import bcrypt
import jwt

import config
from database import db
from models import UserCreate, UserLogin, AuditLog, AuditOutcome, ROLE_HIERARCHY
from organizations import public_org
from rate_limiter import limiter, allowed, consume, parse as parse_limit, get_remote_address, READ_LIMIT
from tenancy import TenantDB

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)
router = APIRouter(prefix="/api/auth", tags=["auth"])

_LOGIN_USER_LIMIT = parse_limit(config.LOGIN_USER_RATE_LIMIT)
# bcrypt only looks at the first 72 bytes; longer inputs are rejected explicitly.
_BCRYPT_MAX_BYTES = 72
# Failed logins for usernames that belong to nobody: kept, but visible to no company.
UNASSIGNED_ORG = "_unassigned"


# ── Password hashing ────────────────────────────────────────────────
def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > _BCRYPT_MAX_BYTES:
        raise ValueError("Password too long")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")
    if len(raw) > _BCRYPT_MAX_BYTES or not password_hash:
        return False
    try:
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except ValueError:
        return False


# ── Tokens ──────────────────────────────────────────────────────────
def create_token(data: dict) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRATION_HOURS)
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.JWT_ALGORITHM)


def verify_token(token: str) -> dict:
    try:
        return jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def _extract_token(request: Request, credentials: Optional[HTTPAuthorizationCredentials]) -> Optional[str]:
    """Bearer header (API clients) first, then the httpOnly session cookie (browser)."""
    if credentials and credentials.credentials:
        return credentials.credentials
    return request.cookies.get(config.SESSION_COOKIE_NAME)


async def get_current_user(request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = _extract_token(request, credentials)
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = verify_token(token)
    user = await db.users.find_one({"username": payload.get("sub")}, {"_id": 0})
    if not user or user.get("disabled"):
        raise HTTPException(status_code=401, detail="User not found")
    if not user.get("org_id"):
        raise HTTPException(status_code=403, detail="User is not assigned to an organization")
    return user


async def tenant_db(user: dict = Depends(get_current_user)) -> TenantDB:
    """Database access limited to the caller's organization (read from the database, not from the token)."""
    return TenantDB(user["org_id"])


async def require_platform_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("platform_admin") is not True or user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return user


def require_role(min_role: str):
    async def role_checker(user: dict = Depends(get_current_user)):
        user_level = ROLE_HIERARCHY.get(user.get("role"), 0)
        required_level = ROLE_HIERARCHY.get(min_role, 0)
        if user_level < required_level:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return role_checker


async def _public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "full_name": user.get("full_name", ""),
        "organization": await public_org(user["org_id"]) if user.get("org_id") else None,
        "platform_admin": user.get("platform_admin") is True,
    }


def _set_session_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        key=config.SESSION_COOKIE_NAME,
        value=token,
        max_age=config.JWT_EXPIRATION_HOURS * 3600,
        httponly=True,
        secure=config.cookie_secure_for(request.url.scheme),
        samesite="lax",
        path="/",
    )


# ── Endpoints ───────────────────────────────────────────────────────
@router.post("/login")
@limiter.limit(config.LOGIN_RATE_LIMIT, key_func=get_remote_address)
async def login(request: Request, response: Response, data: UserLogin):
    username = data.username.strip()
    # Per-username limit on top of the per-IP one: an attacker rotating IPs
    # (or spoofing X-Forwarded-For) still gets a bounded number of guesses.
    if not allowed(_LOGIN_USER_LIMIT, "login-user", username.lower()):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")

    user = await db.users.find_one({"username": username}, {"_id": 0})
    if not user or user.get("disabled") or not verify_password(data.password, user.get("password_hash", "")):
        consume(_LOGIN_USER_LIMIT, "login-user", username.lower())
        log = AuditLog(action="user_login_failed", resource="/auth/login", outcome=AuditOutcome.blocked,
                       details=f"Failed login for '{username[:64]}'", user=username[:64])
        await TenantDB((user or {}).get("org_id") or UNASSIGNED_ORG).audit_logs.insert_one(log.model_dump())
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.get("org_id"):
        raise HTTPException(status_code=403, detail="User is not assigned to an organization")
    token = create_token({"sub": user["username"], "role": user["role"]})
    _set_session_cookie(response, request, token)
    log = AuditLog(action="user_login", resource="/auth/login", outcome=AuditOutcome.allowed,
                   details=f"User '{username}' logged in", user=username)
    await TenantDB(user["org_id"]).audit_logs.insert_one(log.model_dump())
    # The token is also returned for API clients (Bearer). The browser SPA
    # does not store it: it relies on the httpOnly cookie.
    return {"token": token, "user": await _public_user(user)}


@router.post("/register")
@limiter.limit("10/minute")
async def register(request: Request, data: UserCreate, admin: dict = Depends(require_role("admin"))):
    existing = await db.users.find_one({"$or": [{"username": data.username}, {"email": data.email}]})
    if existing:
        raise HTTPException(status_code=409, detail="Username or email already exists")
    try:
        password_hash = hash_password(data.password)
    except ValueError:
        raise HTTPException(status_code=422, detail="Password too long")
    user_doc = {
        "id": str(uuid.uuid4()),
        "org_id": admin["org_id"],  # always the administrator's own organization
        "username": data.username,
        "email": data.email,
        "password_hash": password_hash,
        "role": data.role.value,
        "full_name": data.full_name,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.users.insert_one(user_doc)
    log = AuditLog(action="user_registered", resource="/auth/register", outcome=AuditOutcome.allowed,
                   details=f"User '{data.username}' registered by '{admin['username']}'", user=admin["username"])
    await TenantDB(admin["org_id"]).audit_logs.insert_one(log.model_dump())
    return await _public_user(user_doc)


@router.get("/me")
@limiter.limit(READ_LIMIT)
async def get_me(request: Request, user: dict = Depends(get_current_user)):
    return await _public_user(user)


@router.post("/logout")
@limiter.limit("30/minute")
async def logout(request: Request, response: Response):
    """Clears the session cookie. Works even with an expired session."""
    token = request.cookies.get(config.SESSION_COOKIE_NAME)
    if token:
        try:
            payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
            username = payload.get("sub", "")
            log = AuditLog(action="user_logout", resource="/auth/logout", outcome=AuditOutcome.allowed,
                           details=f"User '{username}' logged out", user=username)
            owner = await db.users.find_one({"username": username}, {"_id": 0, "org_id": 1})
            await TenantDB((owner or {}).get("org_id") or UNASSIGNED_ORG).audit_logs.insert_one(log.model_dump())
        except jwt.PyJWTError:
            pass
    response.delete_cookie(config.SESSION_COOKIE_NAME, path="/",
                           secure=config.cookie_secure_for(request.url.scheme),
                           httponly=True, samesite="lax")
    return {"message": "Logged out successfully"}
