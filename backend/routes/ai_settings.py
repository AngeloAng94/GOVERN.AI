"""
AI provider mode (Sovereign / Performance), chosen by each organization's
administrator and stored with the organization. API keys are never returned:
only whether each provider is configured on this instance.
"""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from models import AuditLog
from organizations import ai_sovereign, set_ai_sovereign
from rate_limiter import limiter, READ_LIMIT, HEAVY_LIMIT
from routes.auth import require_role, tenant_db
from settings import settings
from tenancy import TenantDB

router = APIRouter(prefix="/api/settings", tags=["settings"])


class AIModeRequest(BaseModel):
    sovereign_mode: bool


async def ai_state(org_id: str) -> dict:
    choice = await ai_sovereign(org_id)
    wanted = settings.wants_sovereign(choice)
    cfg = settings.get_llm_model(choice)
    return {
        "sovereign_mode": wanted,
        "sovereign_configured": settings.sovereign_configured,
        "sovereign_model": settings.sovereign_model,
        "performance_configured": settings.performance_configured,
        # False = no usable key: ARIA cannot answer, and the UI says so.
        "ai_available": bool(cfg["api_key"]),
        "fallback_active": wanted and cfg["provider"] != "sovereign",
        "current_provider": cfg["provider"],
        "current_model": cfg["model"],
    }


@router.get("/ai-mode")
@limiter.limit(READ_LIMIT)
async def get_ai_mode(request: Request, user: dict = Depends(require_role("viewer"))):
    return await ai_state(user["org_id"])


@router.post("/ai-mode")
@limiter.limit(HEAVY_LIMIT)
async def set_ai_mode(
    request: Request,
    req: AIModeRequest,
    user: dict = Depends(require_role("admin")), tdb: TenantDB = Depends(tenant_db),
):
    """Choose the AI provider mode of the caller's organization."""
    await set_ai_sovereign(user["org_id"], req.sovereign_mode)
    log = AuditLog(action="ai_mode_changed", resource="/settings/ai-mode", user=user["username"],
                   details=f"Sovereign mode {'enabled' if req.sovereign_mode else 'disabled'}")
    await tdb.audit_logs.insert_one(log.model_dump())
    return await ai_state(user["org_id"])
