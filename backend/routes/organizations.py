"""
Organizations: reserved to the platform administrator (the account created from
ADMIN_USERNAME / ADMIN_PASSWORD). That role manages the list of companies only:
it has no access to their data, because every data route is bound to the
caller's own organization.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from pymongo.errors import DuplicateKeyError
import uuid

from database import db
from models import AuditLog, OrganizationCreate
from organizations import insert_org
from rate_limiter import limiter, READ_LIMIT
from routes.auth import hash_password, require_platform_admin
from seed import seed_reference_data
from tenancy import TENANT_COLLECTIONS, TenantDB

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


@router.get("")
@limiter.limit(READ_LIMIT)
async def list_organizations(request: Request, user: dict = Depends(require_platform_admin)):
    return await db.organizations.find({}, {"_id": 0, "id": 1, "name": 1, "created_at": 1}).to_list(500)


@router.post("", status_code=201)
@limiter.limit("10/minute")
async def create_organization(request: Request, data: OrganizationCreate, user: dict = Depends(require_platform_admin)):
    """Create a company with its reference catalogue and its first administrator."""
    if await db.users.find_one({"$or": [{"username": data.admin_username}, {"email": data.admin_email}]}):
        raise HTTPException(status_code=409, detail="Username or email already exists")
    try:
        password_hash = hash_password(data.admin_password)
    except ValueError:
        raise HTTPException(status_code=422, detail="Password too long")
    org = await insert_org(data.name, user["username"])
    try:
        await seed_reference_data(org["id"], demo=False)
        await db.users.insert_one({
            "id": str(uuid.uuid4()), "org_id": org["id"], "username": data.admin_username,
            "email": data.admin_email, "password_hash": password_hash, "role": "admin",
            "full_name": "", "created_at": org["created_at"],
        })
    except Exception as exc:
        # Do not leave a half-created company behind.
        for name in TENANT_COLLECTIONS:
            await db[name].delete_many({"org_id": org["id"]})
        await db.organizations.delete_one({"id": org["id"]})
        if isinstance(exc, DuplicateKeyError):
            raise HTTPException(status_code=409, detail="Username or email already exists")
        raise
    log = AuditLog(action="organization_created", resource=f"/organizations/{org['id']}",
                   details=f"Organization '{org['name']}' created", user=user["username"])
    await TenantDB(org["id"]).audit_logs.insert_one(log.model_dump())
    return {"id": org["id"], "name": org["name"], "created_at": org["created_at"], "admin_username": data.admin_username}
