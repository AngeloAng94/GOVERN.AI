"""
Application configuration for GOVERN.AI, read once from environment variables.

Every secret comes from the environment: nothing sensitive has a default here.
See ``.env.example`` at the repository root for the full list with descriptions.

Legacy names are still accepted so that existing deployments keep working:
``JWT_SECRET_KEY`` (now ``SECRET_KEY``) and ``ALLOWED_ORIGINS`` (now ``CORS_ORIGINS``).
"""
import os
import logging
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

logger = logging.getLogger("govern_ai.config")


class ConfigError(RuntimeError):
    """Raised at startup when the configuration is unsafe or incomplete."""


def env_str(name: str, default: str = "", *aliases: str) -> str:
    for key in (name, *aliases):
        value = os.environ.get(key)
        if value is not None and value.strip() != "":
            return value.strip()
    return default


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    return default


def env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        raise ConfigError(f"{name} must be an integer, got {raw!r}")


def _parse_origins(raw: str) -> List[str]:
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    if "*" in origins:
        raise ConfigError(
            "CORS_ORIGINS must not contain '*': list the exact origins "
            "(e.g. https://governai-web.onrender.com). Wildcards are refused "
            "because the session cookie is sent with credentials."
        )
    return origins


# ── Runtime ─────────────────────────────────────────────────────────
ENVIRONMENT: str = env_str("ENVIRONMENT", "development").lower()
IS_PRODUCTION: bool = ENVIRONMENT == "production"
APP_VERSION: str = env_str("APP_VERSION", "3.1.0")

# ── Database ────────────────────────────────────────────────────────
MONGO_URL: str = env_str("MONGO_URL")
DB_NAME: str = env_str("DB_NAME", "governai")

# ── Auth ────────────────────────────────────────────────────────────
SECRET_KEY: str = env_str("SECRET_KEY", "", "JWT_SECRET_KEY")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS: int = env_int("JWT_EXPIRATION_HOURS", 8)
SESSION_COOKIE_NAME = "governai_session"
# "auto" = Secure flag when the request arrived over HTTPS (as seen through the proxy).
COOKIE_SECURE: str = env_str("COOKIE_SECURE", "auto").lower()

# ── CORS ────────────────────────────────────────────────────────────
CORS_ORIGINS: List[str] = _parse_origins(env_str("CORS_ORIGINS", "", "ALLOWED_ORIGINS"))

# ── Rate limiting ───────────────────────────────────────────────────
REDIS_URL: str = env_str("REDIS_URL")
LOGIN_RATE_LIMIT: str = env_str("LOGIN_RATE_LIMIT", "5/minute")
LOGIN_USER_RATE_LIMIT: str = env_str("LOGIN_USER_RATE_LIMIT", "10/15minutes")

# ── First admin (bootstrap) ─────────────────────────────────────────
ADMIN_USERNAME: str = env_str("ADMIN_USERNAME", "admin")
ADMIN_EMAIL: str = env_str("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD: str = env_str("ADMIN_PASSWORD")

# ── Organizations ───────────────────────────────────────────────────
# Name of the organization that owns the data of a single-company instance.
DEFAULT_ORG_NAME: str = env_str("DEFAULT_ORG_NAME")

# ── Agent event ingestion (groundwork, off by default) ──────────────
INGESTION_ENABLED: bool = env_bool("INGESTION_ENABLED", False)
# Signs the chain of the event ledger. Changing it makes existing events unverifiable.
AUDIT_CHAIN_KEY: str = env_str("AUDIT_CHAIN_KEY")
INGEST_RATE_LIMIT: str = env_str("INGEST_RATE_LIMIT", "60/minute")

# ── Demo seeding (off by default) ───────────────────────────────────
SEED_DEMO_USERS: bool = env_bool("SEED_DEMO_USERS", False)
SEED_DEMO_DATA: bool = env_bool("SEED_DEMO_DATA", False)
DEMO_PASSWORD: str = env_str("DEMO_PASSWORD")

MIN_PASSWORD_LENGTH = 10
MIN_SECRET_KEY_LENGTH = 32


def validate() -> None:
    """Fail fast on missing or unsafe configuration. Called at import of the app."""
    problems: List[str] = []
    if not MONGO_URL:
        problems.append("MONGO_URL is required")
    if not SECRET_KEY:
        problems.append("SECRET_KEY is required (random string, at least 32 characters)")
    elif len(SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
        problems.append(f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} characters")
    if COOKIE_SECURE not in ("auto", "true", "false"):
        problems.append("COOKIE_SECURE must be one of: auto, true, false")
    if SEED_DEMO_USERS and len(DEMO_PASSWORD) < MIN_PASSWORD_LENGTH:
        problems.append(
            f"SEED_DEMO_USERS=true requires DEMO_PASSWORD (at least {MIN_PASSWORD_LENGTH} characters)"
        )
    if ADMIN_PASSWORD and len(ADMIN_PASSWORD) < MIN_PASSWORD_LENGTH:
        problems.append(f"ADMIN_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters")
    if INGESTION_ENABLED and len(AUDIT_CHAIN_KEY) < MIN_SECRET_KEY_LENGTH:
        problems.append(f"INGESTION_ENABLED=true requires AUDIT_CHAIN_KEY (at least {MIN_SECRET_KEY_LENGTH} characters)")
    if IS_PRODUCTION and COOKIE_SECURE == "false":
        problems.append("COOKIE_SECURE=false is not allowed when ENVIRONMENT=production")
    if problems:
        raise ConfigError("Invalid configuration:\n  - " + "\n  - ".join(problems))

    if IS_PRODUCTION and (SEED_DEMO_USERS or SEED_DEMO_DATA):
        logger.warning(
            "ENVIRONMENT=production with demo seeding enabled (SEED_DEMO_USERS=%s, SEED_DEMO_DATA=%s). "
            "Demo accounts/data are meant for demo instances only.",
            SEED_DEMO_USERS, SEED_DEMO_DATA,
        )
    if not CORS_ORIGINS:
        logger.info("CORS_ORIGINS empty: only same-origin requests (e.g. via the /api rewrite) are allowed")


def cookie_secure_for(scheme: Optional[str]) -> bool:
    if COOKIE_SECURE == "true":
        return True
    if COOKIE_SECURE == "false":
        return False
    return scheme == "https"
