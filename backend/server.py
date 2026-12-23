from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from contextlib import asynccontextmanager
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
import logging

import config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Fail fast on missing/unsafe configuration (no secret has a default).
config.validate()

from database import create_indexes, close_connection, client
from seed import seed_database, has_demo_data
from migrations import migrate, grant_platform_admin
from settings import settings
from routes.auth import router as auth_router
from routes.agents import router as agents_router
from routes.policies import router as policies_router
from routes.audit import router as audit_router
from routes.compliance import router as compliance_router
from routes.dashboard import router as dashboard_router
from routes.chat import router as chat_router
from routes.sox_wizard import router as sox_router
from routes.policy_engine import router as policy_engine_router
from routes.score import router as score_router
from routes.ai_settings import router as ai_settings_router
from routes.ingestion import router as ingestion_router
from routes.organizations import router as organizations_router
from rate_limiter import limiter


# Security headers middleware (B3)
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    await migrate()
    await create_indexes()
    await seed_database()
    await grant_platform_admin()
    logger.info("GOVERN.AI startup complete")
    yield
    await close_connection()
    logger.info("GOVERN.AI shutdown complete")


app = FastAPI(
    title="GOVERN.AI API",
    version=config.APP_VERSION,
    lifespan=lifespan,
    # Interactive docs only outside production (set ENABLE_API_DOCS=true to force).
    docs_url="/api/docs" if (not config.IS_PRODUCTION or config.env_bool("ENABLE_API_DOCS")) else None,
    redoc_url=None,
    openapi_url="/api/openapi.json" if (not config.IS_PRODUCTION or config.env_bool("ENABLE_API_DOCS")) else None,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security headers
app.add_middleware(SecurityHeadersMiddleware)

# Routers
app.include_router(auth_router)
app.include_router(agents_router)
app.include_router(policies_router)
app.include_router(audit_router)
app.include_router(compliance_router)
app.include_router(dashboard_router)
app.include_router(chat_router)
app.include_router(sox_router)
app.include_router(policy_engine_router, prefix="/api")
app.include_router(score_router)
app.include_router(ai_settings_router)
app.include_router(ingestion_router)
app.include_router(organizations_router)


@app.get("/api/")
async def root():
    return {"message": "GOVERN.AI API - Sovereign AI Control Plane"}


async def _health_payload():
    db_ok = True
    try:
        await client.admin.command("ping")
    except Exception:
        db_ok = False
    body = {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "llm_provider": settings.get_llm_model()["provider"],
        "version": config.APP_VERSION,
    }
    return JSONResponse(status_code=200 if db_ok else 503, content=body)


# /api/health: used by Render's health check and reachable through the
# frontend /api rewrite. /health: container-level check. No sensitive data.
@app.get("/health")
async def health():
    return await _health_payload()


@app.get("/api/health")
async def api_health():
    return await _health_payload()


@app.get("/api/meta")
async def meta():
    """Public, non-sensitive instance facts used by the UI (demo banner)."""
    try:
        demo = await has_demo_data()
    except Exception:
        demo = False
    return {"version": config.APP_VERSION, "demo_data": demo}


# CORS: explicit origins only (CORS_ORIGINS, comma separated). "*" is refused in
# config.validate(). Empty list = same-origin only (production via /api rewrite).
if config.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_credentials=True,
        allow_origins=config.CORS_ORIGINS,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
