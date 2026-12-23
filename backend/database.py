from motor.motor_asyncio import AsyncIOMotorClient
import logging
import pymongo

import config

logger = logging.getLogger(__name__)

if not config.MONGO_URL:
    raise config.ConfigError("MONGO_URL environment variable is required")
# Small pool + bounded server selection: the backend must fit in 512 MB and
# fail fast (health check -> 503) when the database is unreachable.
client = AsyncIOMotorClient(
    config.MONGO_URL,
    maxPoolSize=config.env_int("MONGO_MAX_POOL_SIZE", 10),
    serverSelectionTimeoutMS=config.env_int("MONGO_TIMEOUT_MS", 5000),
)
db = client[config.DB_NAME]


async def create_indexes():
    await db.agents.create_index("id", unique=True, background=True)
    await db.agents.create_index("status", background=True)
    await db.agents.create_index("risk_level", background=True)
    await db.policies.create_index("id", unique=True, background=True)
    await db.policies.create_index("regulation", background=True)
    await db.policies.create_index("agent_id", background=True)
    await db.audit_logs.create_index("id", unique=True, background=True)
    await db.audit_logs.create_index([("timestamp", -1)], background=True)
    await db.audit_logs.create_index("outcome", background=True)
    await db.audit_logs.create_index("risk_level", background=True)
    await db.audit_logs.create_index("agent_name", background=True)
    await db.compliance_standards.create_index("id", unique=True, background=True)
    await db.compliance_standards.create_index([("org_id", 1), ("code", 1)], unique=True, background=True)
    await db.organizations.create_index("id", unique=True, background=True)
    for name in ("agents", "policies", "sox_controls", "resolved_conflicts", "users"):
        await db[name].create_index("org_id", background=True)
    for name in ("audit_logs", "score_history", "conflict_scans"):
        await db[name].create_index([("org_id", 1), ("timestamp", -1)], background=True)
    await db.agent_api_keys.create_index("id", unique=True, background=True)
    await db.agent_api_keys.create_index([("org_id", 1), ("agent_id", 1)], background=True)
    # The two unique indexes below are what keeps the ledger consistent under concurrency.
    await db.agent_events.create_index([("org_id", 1), ("seq", 1)], unique=True, background=True)
    await db.agent_events.create_index([("org_id", 1), ("agent_id", 1), ("event_id", 1)], unique=True, background=True)
    await db.ledger_heads.create_index("org_id", unique=True, background=True)
    await db.chat_messages.create_index([("session_id", 1), ("timestamp", 1)], background=True)
    await db.users.create_index("username", unique=True, background=True)
    await db.users.create_index("email", unique=True, background=True)
    await db.sox_controls.create_index("id", unique=True, background=True)
    await db.sox_controls.create_index("domain", background=True)
    await db.conflict_scans.create_index([("timestamp", pymongo.DESCENDING)], background=True)
    await db.resolved_conflicts.create_index("conflict_id", background=True)
    await db.resolved_conflicts.create_index([("resolved_at", pymongo.DESCENDING)], background=True)
    await db.score_history.create_index([("timestamp", pymongo.DESCENDING)], background=True)
    await db.score_history.create_index("entity_type", background=True)
    await db.app_meta.create_index("key", unique=True, background=True)
    logger.info("All indexes created")


async def close_connection():
    client.close()
    logger.info("MongoDB connection closed")
