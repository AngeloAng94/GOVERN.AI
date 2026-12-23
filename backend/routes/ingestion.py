"""
Agent event ingestion — groundwork, off by default (INGESTION_ENABLED).

It is an open HTTP contract that a customer's agent can call. There are no
ready-made connectors, and ingested events do not feed the scores.
"""
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Annotated, Dict, List, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, ValidationError

import config
from models import AuditLog
from rate_limiter import limiter, allowed, consume, parse, get_remote_address, READ_LIMIT, HEAVY_LIMIT
from routes.auth import require_role, tenant_db
from services import agent_keys, event_ledger
from tenancy import TenantDB

router = APIRouter(prefix="/api", tags=["agent-events"])

MAX_BODY_BYTES = 256 * 1024
MAX_EVENTS = 100
MAX_ACTIVE_KEYS_PER_AGENT = 5
_KEY_LIMIT = parse(config.INGEST_RATE_LIMIT)
_BAD_KEY_LIMIT = parse("20/minute")


# ── Contract ─────────────────────────────────────────────────────────
def _clean(value: str) -> str:
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError("control characters are not allowed")
    if agent_keys.KEY_PATTERN.search(value):
        raise ValueError("must not contain an API key")
    return value


def _text(max_length: int, min_length: int = 0):
    return Annotated[str, StringConstraints(max_length=max_length, min_length=min_length), AfterValidator(_clean)]


class Outcome(str, Enum):
    allowed = "allowed"
    blocked = "blocked"
    logged = "logged"
    escalated = "escalated"


class Risk(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


_Number = Annotated[int, Field(ge=-2**53, le=2**53)]


def _not_int(value):
    if isinstance(value, int):  # an integer too large for _Number must not be silently rounded
        raise ValueError("integer out of range")
    return value


_Float = Annotated[float, BeforeValidator(_not_int), Field(allow_inf_nan=False)]


class AgentEvent(BaseModel):
    # strict + forbid: no type coercion, no unknown fields. The agent and the
    # organization come from the API key and cannot be declared by the client.
    model_config = ConfigDict(extra="forbid", strict=True)
    event_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._:-]{8,64}$"), AfterValidator(_clean)]
    occurred_at: AwareDatetime
    action: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_.]{1,63}$")]
    outcome: Outcome
    actor: _text(120) = ""
    resource: _text(200) = ""
    risk_level: Risk = Risk.low
    details: _text(1000) = ""
    metadata: Dict[_text(64, 1), Union[_text(500), bool, _Number, _Float]] = Field(default_factory=dict, max_length=20)


class EventBatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    events: List[AgentEvent] = Field(..., min_length=1, max_length=MAX_EVENTS)


class KeyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(..., min_length=1, max_length=64)
    name: _text(80, 1)


def require_enabled():
    if not config.INGESTION_ENABLED:
        raise HTTPException(status_code=503, detail="ingestion_disabled")


# ── Ingestion (authenticated by the agent's key, never by a user session) ──
async def _agent_key(request: Request) -> dict:
    require_enabled()
    ip = get_remote_address(request)
    if not allowed(_BAD_KEY_LIMIT, "ingest-bad-key", ip):
        raise HTTPException(status_code=429, detail="Too many invalid keys", headers={"Retry-After": "60"})
    key = await agent_keys.authenticate(request.headers.get("authorization", ""))
    if not key:
        consume(_BAD_KEY_LIMIT, "ingest-bad-key", ip)
        raise HTTPException(status_code=401, detail="Invalid or revoked API key", headers={"WWW-Authenticate": "Bearer"})
    if not consume(_KEY_LIMIT, "ingest-key", key["id"]):
        raise HTTPException(status_code=429, detail="Rate limit exceeded", headers={"Retry-After": "60"})
    return key


async def _limited_body(request: Request) -> bytes:
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail=f"Body larger than {MAX_BODY_BYTES} bytes")
    return body


@router.post("/ingest/v1/events", status_code=202, openapi_extra={
    "requestBody": {"required": True, "content": {"application/json": {"schema": EventBatch.model_json_schema(
        ref_template="#/components/schemas/{model}")}}}})
async def ingest_events(request: Request, key: dict = Depends(_agent_key)):
    """Store up to 100 events. All or nothing on validation; repeated event_id values are ignored."""
    try:
        batch = EventBatch.model_validate_json(await _limited_body(request))
    except ValidationError as exc:
        # Position and reason only: the submitted values are not echoed back.
        raise HTTPException(status_code=422, detail=[
            {"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors(include_input=False, include_url=False)[:20]])
    now = datetime.now(timezone.utc)
    seen, events = set(), []
    for i, e in enumerate(batch.events):
        if not now - timedelta(days=30) <= e.occurred_at <= now + timedelta(minutes=5):
            raise HTTPException(status_code=422, detail=[
                {"loc": ["events", i, "occurred_at"], "msg": "must be within the last 30 days and not in the future"}])
        if e.event_id in seen:
            raise HTTPException(status_code=422, detail=[
                {"loc": ["events", i, "event_id"], "msg": "repeated in the same request"}])
        seen.add(e.event_id)
        events.append({**e.model_dump(mode="json"), "occurred_at": e.occurred_at.astimezone(timezone.utc).isoformat(),
                       "received_at": now.isoformat(), "key_id": key["id"], "agent_name": key["agent_name"]})
    result = await event_ledger.append(key["org_id"], key["agent_id"], events)
    await TenantDB(key["org_id"]).agent_api_keys.update_one({"id": key["id"]}, {"last_used_at": now.isoformat()})
    return result


# ── Key management (organization administrators) ─────────────────────
@router.get("/ingest/status")
@limiter.limit(READ_LIMIT)
async def ingestion_status(request: Request, user: dict = Depends(require_role("viewer"))):
    return {"enabled": config.INGESTION_ENABLED}


@router.get("/ingest/keys")
@limiter.limit(READ_LIMIT)
async def list_keys(request: Request, user: dict = Depends(require_role("admin")), tdb: TenantDB = Depends(tenant_db)):
    return await tdb.agent_api_keys.find({}, {"key_hash": 0}).sort("created_at", -1).to_list(500)


@router.post("/ingest/keys", status_code=201)
@limiter.limit("10/minute")
async def create_key(request: Request, response: Response, data: KeyCreate,
                     user: dict = Depends(require_role("admin")), tdb: TenantDB = Depends(tenant_db)):
    """Create a key for one agent. The key is in this response only and cannot be read again."""
    require_enabled()
    agent = await tdb.agents.find_one({"id": data.agent_id})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    if await tdb.agent_api_keys.count_documents({"agent_id": agent["id"], "revoked_at": None}) >= MAX_ACTIVE_KEYS_PER_AGENT:
        raise HTTPException(status_code=409, detail=f"An agent can have at most {MAX_ACTIVE_KEYS_PER_AGENT} active keys")
    key_id, key, key_hash = agent_keys.generate()
    record = {
        "id": key_id, "agent_id": agent["id"], "agent_name": agent["name"], "name": data.name,
        "created_at": datetime.now(timezone.utc).isoformat(), "created_by": user["username"],
        "revoked_at": None, "revoked_by": None, "last_used_at": None,
    }
    await tdb.agent_api_keys.insert_one({**record, "key_hash": key_hash})
    log = AuditLog(action="agent_key_created", resource=f"/ingest/keys/{key_id}", agent_id=agent["id"],
                   agent_name=agent["name"], details=f"API key {key_id} created", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    response.headers["Cache-Control"] = "no-store"
    return {**record, "key": key}


@router.delete("/ingest/keys/{key_id}")
@limiter.limit("30/minute")
async def revoke_key(request: Request, key_id: str, user: dict = Depends(require_role("admin")),
                     tdb: TenantDB = Depends(tenant_db)):
    """Revoke a key, effective from the next request. Works also while ingestion is disabled."""
    record = await tdb.agent_api_keys.find_one({"id": key_id}, {"key_hash": 0})
    if not record:
        raise HTTPException(status_code=404, detail="Key not found")
    if record["revoked_at"] is None:
        record.update(revoked_at=datetime.now(timezone.utc).isoformat(), revoked_by=user["username"])
        await tdb.agent_api_keys.update_one(
            {"id": key_id}, {"revoked_at": record["revoked_at"], "revoked_by": record["revoked_by"]})
        log = AuditLog(action="agent_key_revoked", resource=f"/ingest/keys/{key_id}", agent_id=record["agent_id"],
                       agent_name=record["agent_name"], details=f"API key {key_id} revoked", user=user["username"])
        await tdb.audit_logs.insert_one(log.model_dump())
    return record


# ── Ledger (read only: there is no route that changes or deletes events) ───
@router.get("/agent-events")
@limiter.limit(READ_LIMIT)
async def list_events(request: Request, agent_id: Optional[str] = None,
                      before_seq: Optional[int] = Query(None, ge=1), limit: int = Query(50, ge=1, le=200),
                      user: dict = Depends(require_role("viewer")), tdb: TenantDB = Depends(tenant_db)):
    query = {}
    if agent_id:
        query["agent_id"] = agent_id
    if before_seq:
        query["seq"] = {"$lt": before_seq}
    events = await tdb.agent_events.find(query).sort("seq", -1).to_list(limit)
    return {"events": events}


@router.get("/agent-events/verify")
@limiter.limit("5/minute")
async def verify_events(request: Request, user: dict = Depends(require_role("auditor"))):
    require_enabled()
    return await event_ledger.verify(user["org_id"])
