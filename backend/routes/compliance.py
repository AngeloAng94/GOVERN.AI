from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse
from datetime import datetime, timezone
import io

from tenancy import TenantDB
from models import ComplianceUpdate, AuditLog, AuditOutcome
from routes.auth import require_role, tenant_db
from rate_limiter import limiter, READ_LIMIT, WRITE_LIMIT
from exporters import generate_compliance_pdf

router = APIRouter(prefix="/api/compliance", tags=["compliance"])


@router.get("")
@limiter.limit(READ_LIMIT)
async def list_compliance(request: Request, user: dict = Depends(require_role("viewer")), tdb: TenantDB = Depends(tenant_db)):
    return await tdb.compliance_standards.find({}).to_list(100)


@router.get("/export/pdf")
@limiter.limit("5/minute")
async def export_compliance_pdf(
    request: Request,
    user: dict = Depends(require_role("auditor")), tdb: TenantDB = Depends(tenant_db)
):
    """Export compliance status as PDF report"""
    standards = await tdb.compliance_standards.find({}).to_list(100)
    pdf_bytes = generate_compliance_pdf(standards)
    
    filename = f"compliance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.put("/{standard_id}")
@limiter.limit(WRITE_LIMIT)
async def update_compliance(request: Request, standard_id: str, data: ComplianceUpdate, user: dict = Depends(require_role("dpo")), tdb: TenantDB = Depends(tenant_db)):
    existing = await tdb.compliance_standards.find_one({"id": standard_id})
    if not existing: raise HTTPException(status_code=404, detail="Standard not found")
    update = data.model_dump(exclude_none=True)
    if "requirements_met" in update and update["requirements_met"] > existing.get("requirements_total", 0):
        raise HTTPException(status_code=422, detail="requirements_met cannot exceed requirements_total")
    update.pop("demo", None)
    update["last_assessment"] = datetime.now(timezone.utc).isoformat()
    await tdb.compliance_standards.update_one({"id": standard_id}, update)
    log = AuditLog(action="compliance_updated", resource=f"/compliance/{standard_id}", outcome=AuditOutcome.allowed,
                   details=f"Self-assessment of '{existing.get('code', '')}' updated: {update}", user=user["username"])
    await tdb.audit_logs.insert_one(log.model_dump())
    return await tdb.compliance_standards.find_one({"id": standard_id})
