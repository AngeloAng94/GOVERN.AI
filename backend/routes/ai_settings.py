"""
AI provider mode (Sovereign / Performance), chosen by each organization's
administrator and stored with the organization. In Sovereign mode questions never reach the US
provider unless that administrator explicitly enables the fallback; who enabled
or disabled it, and when, is stored and written to the audit trail. API keys are never returned:
only whether each provider is configured on this instance.
"""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, StrictBool

from models import AuditLog
from organizations import ai_settings, update_ai_settings
from rate_limiter import limiter, READ_LIMIT, HEAVY_LIMIT
from routes.auth import require_role, tenant_db
from settings import settings
from tenancy import TenantDB

router = APIRouter(prefix="/api/settings", tags=["settings"])


class AIModeRequest(BaseModel):
    """Only the fields that are sent change."""
    model_config = ConfigDict(extra="forbid")
    sovereign_mode: Optional[StrictBool] = None
    us_fallback: Optional[StrictBool] = None


def providers(choice: dict) -> List[dict]:
    """Usable providers for an organization, in order: the chosen one, then the fallback if allowed."""
    chosen = settings.get_llm_model(choice["sovereign"])
    options = [chosen]
    if chosen["provider"] == "sovereign" and choice["us_fallback"]:
        options.append(settings.performance_model())
    return [o for o in options if o["api_key"]]


def unavailable_reason(choice: dict) -> Optional[str]:
    if providers(choice):
        return None
    sovereign_only = settings.wants_sovereign(choice["sovereign"]) and settings.performance_configured
    return "sovereign_not_configured" if sovereign_only else "ai_not_configured"


async def ai_state(org_id: str) -> dict:
    choice = await ai_settings(org_id)
    chosen, usable = settings.get_llm_model(choice["sovereign"]), providers(choice)
    first = usable[0] if usable else chosen
    return {
        "sovereign_mode": chosen["provider"] == "sovereign",
        "sovereign_configured": settings.sovereign_configured,
        "sovereign_model": settings.sovereign_model,
        "performance_configured": settings.performance_configured,
        "us_fallback": choice["us_fallback"],
        "us_fallback_changed_by": choice["us_fallback_changed_by"],
        "us_fallback_changed_at": choice["us_fallback_changed_at"],
        # False = ARIA cannot answer with the current choices, and the UI says why.
        "ai_available": bool(usable),
        "unavailable_reason": unavailable_reason(choice),
        "fallback_active": first["provider"] != chosen["provider"],
        "current_provider": first["provider"],
        "current_model": first["model"],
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
    """Change the AI choices of the caller's organization."""
    if req.sovereign_mode is None and req.us_fallback is None:
        raise HTTPException(status_code=422, detail="Nothing to change")

    async def audit(action: str, details: str):
        log = AuditLog(action=action, resource="/settings/ai-mode", user=user["username"], details=details)
        await tdb.audit_logs.insert_one(log.model_dump())

    if req.sovereign_mode is not None:
        await update_ai_settings(user["org_id"], {"ai_sovereign": req.sovereign_mode})
        await audit("ai_mode_changed", f"Sovereign mode {'enabled' if req.sovereign_mode else 'disabled'}")
    if req.us_fallback is not None:
        await update_ai_settings(user["org_id"], {
            "ai_us_fallback": req.us_fallback,
            "ai_us_fallback_changed_by": user["username"],
            "ai_us_fallback_changed_at": datetime.now(timezone.utc).isoformat(),
        })
        await audit("ai_us_fallback_changed",
                    f"Fallback from Sovereign to the US provider (OpenAI) {'enabled' if req.us_fallback else 'disabled'}")
    return await ai_state(user["org_id"])
