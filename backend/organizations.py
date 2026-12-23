"""Organizations (tenants): creation, lookup, per-organization settings."""
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from database import db
from tenancy import DEFAULT_ORG_ID


async def get_org(org_id: str) -> Optional[dict]:
    return await db.organizations.find_one({"id": org_id}, {"_id": 0})


async def public_org(org_id: str) -> dict:
    org = await get_org(org_id) or {}
    return {"id": org_id, "name": org.get("name", ""), "demo_data": bool(org.get("demo_data"))}


async def insert_org(name: str, created_by: str) -> dict:
    org = {
        "id": f"{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40] or 'org'}-{uuid.uuid4().hex[:8]}",
        "name": name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": created_by,
    }
    await db.organizations.insert_one({**org})
    return org


async def update_ai_settings(org_id: str, values: dict) -> None:
    await db.organizations.update_one({"id": org_id}, {"$set": values}, upsert=False)


async def ai_settings(org_id: str) -> dict:
    """
    The organization's AI choices.
    sovereign: None = follow the instance default (env).
    us_fallback: False unless an administrator of the organization enabled it.
    """
    org = await get_org(org_id) or {}
    return {
        "sovereign": org.get("ai_sovereign"),
        "us_fallback": org.get("ai_us_fallback") is True,
        "us_fallback_changed_by": org.get("ai_us_fallback_changed_by"),
        "us_fallback_changed_at": org.get("ai_us_fallback_changed_at"),
    }


__all__ = ["DEFAULT_ORG_ID", "get_org", "public_org", "insert_org", "update_ai_settings", "ai_settings"]
