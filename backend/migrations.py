"""
Startup migration from the single-company data model (idempotent).

Everything created before organizations existed belongs to the one company that
was using the instance: it is assigned to the "default" organization. Nothing
is deleted. Records without an organization are never served by the API.
"""
import logging
from datetime import datetime, timezone

import config
from database import db
from tenancy import DEFAULT_ORG_ID, TENANT_COLLECTIONS

logger = logging.getLogger(__name__)


async def migrate() -> None:
    demo = bool(await db.app_meta.find_one({"key": "demo_data", "value": True}))
    await db.organizations.update_one(
        {"id": DEFAULT_ORG_ID},
        {"$setOnInsert": {"id": DEFAULT_ORG_ID, "demo_data": demo,
                          "name": "Organization",
                          "created_by": "system", "created_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    if config.DEFAULT_ORG_NAME:
        await db.organizations.update_one({"id": DEFAULT_ORG_ID}, {"$set": {"name": config.DEFAULT_ORG_NAME}})
    for name in ("users", *TENANT_COLLECTIONS):
        result = await db[name].update_many({"org_id": {"$exists": False}}, {"$set": {"org_id": DEFAULT_ORG_ID}})
        if result.modified_count:
            logger.info("Migration: %d records of '%s' assigned to the default organization", result.modified_count, name)
    # Standard codes used to be unique across the instance: now they are per organization.
    if "code_1" in await db.compliance_standards.index_information():
        await db.compliance_standards.drop_index("code_1")


async def grant_platform_admin() -> None:
    """The bootstrap administrator (ADMIN_USERNAME) manages the list of organizations."""
    if await db.users.find_one({"platform_admin": True}):
        return
    result = await db.users.update_one(
        {"username": config.ADMIN_USERNAME, "role": "admin", "org_id": DEFAULT_ORG_ID, "demo": {"$ne": True}},
        {"$set": {"platform_admin": True}})
    if result.modified_count:
        logger.info("'%s' is the platform administrator", config.ADMIN_USERNAME)
