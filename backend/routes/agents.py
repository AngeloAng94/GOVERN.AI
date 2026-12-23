from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Optional
from datetime import datetime, timezone

from tenancy import TenantDB
from models import Agent, AgentCreate, AuditLog, AuditOutcome
from routes.auth import require_role, tenant_db
from rate_limiter import limiter, READ_LIMIT, WRITE_LIMIT

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("", response_model=List[Agent])
@limiter.limit(READ_LIMIT)
async def list_agents(request: Request, status: Optional[str] = None, risk_level: Optional[str] = None, user: dict = Depends(require_role("viewer")), tdb: TenantDB = Depends(tenant_db)):
    query = {}
    if status: query["status"] = status
    if risk_level: query["risk_level"] = risk_level
    return await tdb.agents.find(query).to_list(100)


@router.get("/{agent_id}")
@limiter.limit(READ_LIMIT)
async def get_agent(request: Request, agent_id: str, user: dict = Depends(require_role("viewer")), tdb: TenantDB = Depends(tenant_db)):
    agent = await tdb.agents.find_one({"id": agent_id})
    if not agent: raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.post("", response_model=Agent, status_code=201)
@limiter.limit("30/minute")
async def create_agent(request: Request, data: AgentCreate, user: dict = Depends(require_role("dpo")), tdb: TenantDB = Depends(tenant_db)):
    agent = Agent(**data.model_dump())
    await tdb.agents.insert_one(agent.model_dump())
    log = AuditLog(agent_name=agent.name, action="agent_created", resource=f"/agents/{agent.id}", outcome=AuditOutcome.allowed, details=f"Agent '{agent.name}' created", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return await tdb.agents.find_one({"id": agent.id})


@router.put("/{agent_id}", response_model=Agent)
@limiter.limit(WRITE_LIMIT)
async def update_agent(request: Request, agent_id: str, data: AgentCreate, user: dict = Depends(require_role("dpo")), tdb: TenantDB = Depends(tenant_db)):
    existing = await tdb.agents.find_one({"id": agent_id})
    if not existing: raise HTTPException(status_code=404, detail="Agent not found")
    update_data = data.model_dump()
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await tdb.agents.update_one({"id": agent_id}, update_data)
    log = AuditLog(agent_name=data.name, action="agent_updated", resource=f"/agents/{agent_id}", outcome=AuditOutcome.allowed, details=f"Agent '{data.name}' updated", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return await tdb.agents.find_one({"id": agent_id})


@router.delete("/{agent_id}")
@limiter.limit("10/minute")
async def delete_agent(request: Request, agent_id: str, user: dict = Depends(require_role("admin")), tdb: TenantDB = Depends(tenant_db)):
    existing = await tdb.agents.find_one({"id": agent_id})
    if not existing: raise HTTPException(status_code=404, detail="Agent not found")
    await tdb.agents.delete_one({"id": agent_id})
    # An agent that no longer exists must not be able to send events.
    await tdb.agent_api_keys.update_many({"agent_id": agent_id, "revoked_at": None},
                                         {"revoked_at": datetime.now(timezone.utc).isoformat(), "revoked_by": user["username"]})
    log = AuditLog(agent_name=existing.get("name", ""), action="agent_deleted", resource=f"/agents/{agent_id}", outcome=AuditOutcome.allowed, details=f"Agent '{existing.get('name', '')}' deleted", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return {"status": "deleted", "id": agent_id}
