from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Optional
from datetime import datetime, timezone

from tenancy import TenantDB
from models import Policy, PolicyCreate, AuditLog, AuditOutcome
from routes.auth import require_role, tenant_db
from rate_limiter import limiter, READ_LIMIT, WRITE_LIMIT

router = APIRouter(prefix="/api/policies", tags=["policies"])


async def _check_agent(tdb: TenantDB, agent_id: Optional[str]) -> None:
    """A policy can only point to an agent of the same organization."""
    if agent_id and not await tdb.agents.find_one({"id": agent_id}):
        raise HTTPException(status_code=422, detail="agent_id does not match any registered agent")


@router.get("", response_model=List[Policy])
@limiter.limit(READ_LIMIT)
async def list_policies(request: Request, regulation: Optional[str] = None, severity: Optional[str] = None, user: dict = Depends(require_role("viewer")), tdb: TenantDB = Depends(tenant_db)):
    query = {}
    if regulation: query["regulation"] = regulation
    if severity: query["severity"] = severity
    return await tdb.policies.find(query).to_list(100)


@router.post("", response_model=Policy)
@limiter.limit("30/minute")
async def create_policy(request: Request, data: PolicyCreate, user: dict = Depends(require_role("dpo")), tdb: TenantDB = Depends(tenant_db)):
    await _check_agent(tdb, data.agent_id)
    policy = Policy(**data.model_dump())
    await tdb.policies.insert_one(policy.model_dump())
    log = AuditLog(policy_name=policy.name, action="policy_created", resource=f"/policies/{policy.id}", outcome=AuditOutcome.allowed, details=f"Policy '{policy.name}' created", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return await tdb.policies.find_one({"id": policy.id})


@router.put("/{policy_id}", response_model=Policy)
@limiter.limit(WRITE_LIMIT)
async def update_policy(request: Request, policy_id: str, data: PolicyCreate, user: dict = Depends(require_role("dpo")), tdb: TenantDB = Depends(tenant_db)):
    existing = await tdb.policies.find_one({"id": policy_id})
    if not existing: raise HTTPException(status_code=404, detail="Policy not found")
    await _check_agent(tdb, data.agent_id)
    update_data = data.model_dump()
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    await tdb.policies.update_one({"id": policy_id}, update_data)
    log = AuditLog(policy_name=data.name, action="policy_updated", resource=f"/policies/{policy_id}", outcome=AuditOutcome.allowed, details=f"Policy '{data.name}' updated", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return await tdb.policies.find_one({"id": policy_id})


@router.delete("/{policy_id}")
@limiter.limit("10/minute")
async def delete_policy(request: Request, policy_id: str, user: dict = Depends(require_role("admin")), tdb: TenantDB = Depends(tenant_db)):
    existing = await tdb.policies.find_one({"id": policy_id})
    if not existing: raise HTTPException(status_code=404, detail="Policy not found")
    await tdb.policies.delete_one({"id": policy_id})
    log = AuditLog(policy_name=existing.get("name", ""), action="policy_deleted", resource=f"/policies/{policy_id}", outcome=AuditOutcome.allowed, details=f"Policy '{existing.get('name', '')}' deleted", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return {"status": "deleted", "id": policy_id}
