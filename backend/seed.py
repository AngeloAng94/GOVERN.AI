"""
Database seeding.

- Reference catalogue (always): the 8 regulatory standards tracked by the
  platform and the 20 SOX 404 control templates, with NO progress recorded
  (status "not_assessed" / "not_started", 0%).
- First administrator (when ADMIN_PASSWORD is set).
- Demo accounts (SEED_DEMO_USERS=true) and demo business data with
  illustrative percentages (SEED_DEMO_DATA=true). Both are off by default.
"""
import random
import uuid
import logging
from datetime import datetime, timezone, timedelta

import bcrypt

import config
from database import db
from tenancy import DEFAULT_ORG_ID, TenantDB
from models import (
    Agent, AgentCreate, Policy, PolicyCreate, AuditLog, ComplianceStandard,
    SoxControl, ControlStatus,
    RiskLevel, AgentStatus, DataClassification, RuleType,
    PolicySeverity, PolicyEnforcement, AuditOutcome,
)

logger = logging.getLogger(__name__)


DEMO_USERS = [
    # username, role, full name
    ("demo-admin", "admin", "Demo Administrator"),
    ("demo-dpo", "dpo", "Demo Data Protection Officer"),
    ("demo-auditor", "auditor", "Demo Auditor"),
    ("demo-viewer", "viewer", "Demo Viewer"),
]


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


async def _create_user(username: str, email: str, password: str, role: str, full_name: str, demo: bool) -> bool:
    if await db.users.find_one({"username": username}):
        return False
    await db.users.insert_one({
        "id": str(uuid.uuid4()),
        "org_id": DEFAULT_ORG_ID,
        "username": username,
        "email": email,
        "password_hash": _hash(password),
        "role": role,
        "full_name": full_name,
        "demo": demo,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return True


async def seed_admin():
    """Create the first administrator from ADMIN_* env vars, if not present.

    Nothing is generated or printed: without ADMIN_PASSWORD no admin is created
    and the README explains how to create one. The password is never logged.
    """
    if not config.ADMIN_PASSWORD:
        return
    created = await _create_user(
        config.ADMIN_USERNAME, config.ADMIN_EMAIL, config.ADMIN_PASSWORD,
        "admin", "Administrator", demo=False,
    )
    if created:
        logger.info("Administrator '%s' created from ADMIN_PASSWORD. You can now unset ADMIN_PASSWORD.",
                    config.ADMIN_USERNAME)


async def seed_demo_users():
    """One demo account per role, all with DEMO_PASSWORD. Only with SEED_DEMO_USERS=true."""
    created = []
    for username, role, full_name in DEMO_USERS:
        if await _create_user(username, f"{username}@demo.invalid", config.DEMO_PASSWORD,
                              role, full_name, demo=True):
            created.append(username)
    if created:
        logger.warning("Demo accounts created (SEED_DEMO_USERS=true): %s", ", ".join(created))


async def mark_demo_data():
    await db.app_meta.update_one(
        {"key": "demo_data"},
        {"$set": {"key": "demo_data", "value": True,
                  "seeded_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True,
    )
    await db.organizations.update_one({"id": DEFAULT_ORG_ID}, {"$set": {"demo_data": True}})


async def has_demo_data() -> bool:
    return bool(await db.app_meta.find_one({"key": "demo_data", "value": True}))


async def seed_compliance_standards(tdb: TenantDB, demo: bool):
    count = await tdb.compliance_standards.count_documents({})
    if count == 0:
        now = datetime.now(timezone.utc)
        standards = [
            ComplianceStandard(
                name="GDPR",
                code="GDPR",
                description="General Data Protection Regulation - Data protection and privacy regulation for EU citizens",
                status="in_progress",
                progress=78,
                requirements_total=36,
                requirements_met=28,
                category="regulation",
                last_assessment=(now - timedelta(days=15)).isoformat(),
                next_review=(now + timedelta(days=45)).isoformat()
            ),
            ComplianceStandard(
                name="EU AI Act",
                code="EU-AI-ACT",
                description="European Union Artificial Intelligence Act - Regulation on harmonised rules for AI systems",
                status="in_progress",
                progress=45,
                requirements_total=42,
                requirements_met=19,
                category="regulation",
                last_assessment=(now - timedelta(days=7)).isoformat(),
                next_review=(now + timedelta(days=23)).isoformat()
            ),
            ComplianceStandard(
                name="ISO 27001",
                code="ISO-27001",
                description="Information Security Management Systems - International standard for managing information security",
                status="compliant",
                progress=92,
                requirements_total=114,
                requirements_met=107,
                category="standard",
                last_assessment=(now - timedelta(days=30)).isoformat(),
                next_review=(now + timedelta(days=335)).isoformat()
            ),
            ComplianceStandard(
                name="ISO 42001",
                code="ISO-42001",
                description="AI Management System - International standard for responsible AI governance",
                status="in_progress",
                progress=34,
                requirements_total=35,
                requirements_met=12,
                category="standard",
                last_assessment=(now - timedelta(days=3)).isoformat(),
                next_review=(now + timedelta(days=87)).isoformat()
            ),
            ComplianceStandard(
                name="DORA",
                code="DORA",
                description="Digital Operational Resilience Act - Financial sector digital resilience regulation",
                status="in_progress",
                progress=61,
                requirements_total=51,
                requirements_met=31,
                category="regulation",
                last_assessment=(now - timedelta(days=10)).isoformat(),
                next_review=(now + timedelta(days=20)).isoformat()
            ),
            ComplianceStandard(
                name="NIS2",
                code="NIS2",
                description="Network and Information Security Directive 2 - Cybersecurity obligations for essential services",
                status="in_progress",
                progress=83,
                requirements_total=53,
                requirements_met=44,
                category="directive",
                last_assessment=(now - timedelta(days=20)).isoformat(),
                next_review=(now + timedelta(days=40)).isoformat()
            ),
            ComplianceStandard(
                name="SOX",
                code="SOX",
                description="Sarbanes-Oxley Act - Internal controls over financial reporting and corporate accountability",
                status="in_progress",
                progress=56,
                requirements_total=44,
                requirements_met=25,
                category="regulation",
                last_assessment=(now - timedelta(days=12)).isoformat(),
                next_review=(now + timedelta(days=58)).isoformat()
            ),
            ComplianceStandard(
                name="D.Lgs. 262/2005",
                code="DLgs262",
                description="Disposizioni per la tutela del risparmio - Controlli interni sui documenti contabili societari per societa quotate italiane (Euronext Milan)",
                status="in_progress",
                progress=48,
                requirements_total=28,
                requirements_met=13,
                category="regulation",
                last_assessment="2026-02-15T00:00:00+00:00",
                next_review="2026-06-30T00:00:00+00:00"
            ),
        ]
        for s in standards:
            doc = s.model_dump()
            if demo:
                doc["demo"] = True
            else:
                # Reference catalogue only: no assessment has been made yet.
                doc.update(status="not_assessed", progress=0, requirements_met=0,
                           last_assessment="", next_review="")
            await tdb.compliance_standards.insert_one(doc)
        logger.info("Seeded compliance standards catalogue (8 standards, demo values=%s)", demo)


async def seed_sample_data(tdb: TenantDB):
    agent_count = await tdb.agents.count_documents({})
    if agent_count == 0:
        # 12 Enterprise Banking Agents
        agents = [
            AgentCreate(
                name="Customer Due Diligence Bot",
                description="Automated KYC document analysis and identity verification for onboarding",
                model_type="GPT-5.2",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["analyze_documents", "verify_identity", "flag_suspicious_activity"],
                restricted_domains=["personal_data_export", "external_api_calls"],
                data_classification=DataClassification.confidential,
                owner="Compliance Dept"
            ),
            AgentCreate(
                name="AML Transaction Monitor",
                description="Real-time anti-money laundering surveillance for suspicious transaction patterns",
                model_type="GPT-5.2",
                risk_level=RiskLevel.critical,
                status=AgentStatus.active,
                allowed_actions=["monitor_transactions", "generate_sar", "freeze_account_request"],
                restricted_domains=["customer_communication", "account_modification"],
                data_classification=DataClassification.restricted,
                owner="AML Team"
            ),
            AgentCreate(
                name="Credit Risk Assessor",
                description="Evaluates creditworthiness using financial data and behavioral analytics",
                model_type="Claude-3.5",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["analyze_creditworthiness", "generate_report"],
                restricted_domains=["loan_approval", "external_data"],
                data_classification=DataClassification.confidential,
                owner="Credit Risk Dept"
            ),
            AgentCreate(
                name="Customer Service Assistant",
                description="Handles routine customer inquiries via digital banking channels",
                model_type="GPT-5.2",
                risk_level=RiskLevel.low,
                status=AgentStatus.active,
                allowed_actions=["answer_faq", "escalate_ticket", "check_balance_info"],
                restricted_domains=["account_modification", "personal_data_export"],
                data_classification=DataClassification.internal,
                owner="Digital Banking"
            ),
            AgentCreate(
                name="Regulatory Reporting Agent",
                description="Compiles and validates regulatory reports for Bank of Italy and ECB",
                model_type="GPT-4o",
                risk_level=RiskLevel.medium,
                status=AgentStatus.active,
                allowed_actions=["compile_reports", "validate_data", "submit_to_regulator"],
                restricted_domains=["external_communication"],
                data_classification=DataClassification.confidential,
                owner="Regulatory Affairs"
            ),
            AgentCreate(
                name="HR Policy Assistant",
                description="Assists employees with HR policies, leave requests and benefits queries",
                model_type="GPT-5.2",
                risk_level=RiskLevel.low,
                status=AgentStatus.active,
                allowed_actions=["answer_hr_queries", "process_leave_requests"],
                restricted_domains=["salary_data", "personal_records"],
                data_classification=DataClassification.internal,
                owner="Human Resources"
            ),
            AgentCreate(
                name="Fraud Detection Engine",
                description="ML-based real-time fraud detection for card and digital transactions",
                model_type="Custom-ML-v3",
                risk_level=RiskLevel.critical,
                status=AgentStatus.active,
                allowed_actions=["analyze_patterns", "block_transaction", "alert_human_reviewer"],
                restricted_domains=["customer_communication"],
                data_classification=DataClassification.restricted,
                owner="Fraud Team"
            ),
            AgentCreate(
                name="Investment Advisory Bot",
                description="Provides personalized investment recommendations for wealth management clients",
                model_type="GPT-5.2",
                risk_level=RiskLevel.high,
                status=AgentStatus.suspended,
                allowed_actions=["analyze_portfolio", "generate_recommendations"],
                restricted_domains=["execute_trades", "direct_customer_contact"],
                data_classification=DataClassification.confidential,
                owner="Wealth Management"
            ),
            AgentCreate(
                name="Document Classifier",
                description="Automatically classifies and routes incoming documents to appropriate departments",
                model_type="Claude-3.5",
                risk_level=RiskLevel.low,
                status=AgentStatus.active,
                allowed_actions=["classify_documents", "extract_data", "route_to_department"],
                restricted_domains=["external_storage"],
                data_classification=DataClassification.internal,
                owner="Operations"
            ),
            AgentCreate(
                name="DORA Incident Responder",
                description="Monitors ICT incidents and generates DORA-compliant incident reports",
                model_type="GPT-5.2",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["detect_incidents", "notify_stakeholders", "generate_incident_report"],
                restricted_domains=["system_modification"],
                data_classification=DataClassification.confidential,
                owner="IT Security"
            ),
            AgentCreate(
                name="KYC Verification Agent",
                description="Cross-references identity documents with sanctions and PEP lists",
                model_type="GPT-4o",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["verify_identity_documents", "cross_reference_sanctions_list"],
                restricted_domains=["personal_data_export", "external_api_calls"],
                data_classification=DataClassification.restricted,
                owner="Compliance Dept"
            ),
            AgentCreate(
                name="Executive Report Generator",
                description="Aggregates KPIs and generates board-ready executive dashboards",
                model_type="GPT-5.2",
                risk_level=RiskLevel.medium,
                status=AgentStatus.active,
                allowed_actions=["aggregate_kpis", "generate_board_report", "format_presentation"],
                restricted_domains=["external_communication", "raw_data_export"],
                data_classification=DataClassification.confidential,
                owner="C-Suite Office"
            ),
            AgentCreate(
                name="SOX Internal Control Auditor",
                description="Automated verification of internal controls over financial reporting per SOX Section 404",
                model_type="GPT-5.2",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["verify_controls", "test_effectiveness", "generate_sox_report", "flag_deficiency"],
                restricted_domains=["financial_data_modification", "external_disclosure"],
                data_classification=DataClassification.restricted,
                owner="Internal Audit"
            ),
            AgentCreate(
                name="Dirigente Preposto Assistant",
                description="Supporta il dirigente preposto nella raccolta delle evidenze e nella redazione dell'attestazione semestrale ex art. 154-bis D.Lgs. 262/2005",
                model_type="GPT-5.2",
                risk_level=RiskLevel.high,
                status=AgentStatus.active,
                allowed_actions=["collect_evidence", "draft_attestation", "verify_procedures", "generate_262_report"],
                restricted_domains=["financial_data_modification", "external_filing"],
                data_classification=DataClassification.confidential,
                owner="CFO Office"
            ),
        ]
        
        for a in agents:
            agent_obj = Agent(**a.model_dump())
            await tdb.agents.insert_one({**agent_obj.model_dump(), "demo": True})
        
        # 15 Enterprise Policies
        policies = [
            # GDPR Policies (3)
            PolicyCreate(
                name="PII Data Minimization",
                description="Enforce data minimization principle - collect only necessary personal data",
                rule_type=RuleType.restriction,
                conditions=["data_request_exceeds_scope", "unnecessary_pii_collection"],
                actions=["block_request", "log_violation", "notify_dpo"],
                severity=PolicySeverity.high,
                regulation="GDPR",
                enforcement=PolicyEnforcement.block,
                violations_count=3
            ),
            PolicyCreate(
                name="Consent Verification",
                description="Verify valid consent before processing personal data for secondary purposes",
                rule_type=RuleType.approval,
                conditions=["secondary_data_use", "marketing_purpose"],
                actions=["request_consent_verification", "pause_processing"],
                severity=PolicySeverity.critical,
                regulation="GDPR",
                enforcement=PolicyEnforcement.block,
                violations_count=1
            ),
            PolicyCreate(
                name="Data Breach Notification",
                description="Automatic notification workflow for personal data breaches within 72 hours",
                rule_type=RuleType.logging,
                conditions=["data_breach_detected", "pii_exposure"],
                actions=["alert_dpo", "initiate_breach_protocol", "log_incident"],
                severity=PolicySeverity.critical,
                regulation="GDPR",
                enforcement=PolicyEnforcement.auto,
                violations_count=0
            ),
            # EU AI Act Policies (3)
            PolicyCreate(
                name="High-Risk AI Oversight",
                description="Mandatory human oversight for AI systems classified as high-risk under EU AI Act",
                rule_type=RuleType.approval,
                conditions=["ai_classification_high_risk", "automated_decision"],
                actions=["require_human_approval", "log_decision_chain", "store_explainability"],
                severity=PolicySeverity.critical,
                regulation="EU-AI-ACT",
                enforcement=PolicyEnforcement.block,
                violations_count=7
            ),
            PolicyCreate(
                name="AI Transparency Disclosure",
                description="Ensure users are informed when interacting with AI systems",
                rule_type=RuleType.logging,
                conditions=["user_interaction_start", "chatbot_session"],
                actions=["display_ai_disclosure", "log_acknowledgment"],
                severity=PolicySeverity.medium,
                regulation="EU-AI-ACT",
                enforcement=PolicyEnforcement.log,
                violations_count=2
            ),
            PolicyCreate(
                name="Human-in-the-Loop Critical Decisions",
                description="Require human approval for financial decisions exceeding thresholds",
                rule_type=RuleType.approval,
                conditions=["financial_decision", "amount_exceeds_threshold", "credit_decision"],
                actions=["pause_execution", "request_supervisor_approval", "log_decision"],
                severity=PolicySeverity.critical,
                regulation="EU-AI-ACT",
                enforcement=PolicyEnforcement.block,
                violations_count=12
            ),
            # DORA Policies (2)
            PolicyCreate(
                name="ICT Incident Reporting",
                description="Automatic reporting of major ICT incidents to competent authorities",
                rule_type=RuleType.logging,
                conditions=["ict_incident_major", "service_disruption"],
                actions=["generate_incident_report", "notify_regulator", "escalate_to_ciso"],
                severity=PolicySeverity.high,
                regulation="DORA",
                enforcement=PolicyEnforcement.auto,
                violations_count=0
            ),
            PolicyCreate(
                name="Digital Resilience Testing",
                description="Enforce regular threat-led penetration testing for critical systems",
                rule_type=RuleType.retention,
                conditions=["critical_system_change", "quarterly_review"],
                actions=["schedule_tlpt", "document_results", "remediate_findings"],
                severity=PolicySeverity.medium,
                regulation="DORA",
                enforcement=PolicyEnforcement.log,
                violations_count=1
            ),
            # NIS2 Policies (2)
            PolicyCreate(
                name="Security Measures Implementation",
                description="Ensure baseline security measures for network and information systems",
                rule_type=RuleType.restriction,
                conditions=["system_deployment", "configuration_change"],
                actions=["validate_security_baseline", "block_if_non_compliant"],
                severity=PolicySeverity.high,
                regulation="NIS2",
                enforcement=PolicyEnforcement.block,
                violations_count=4
            ),
            PolicyCreate(
                name="Incident Notification 24h",
                description="Notify CSIRT within 24 hours of significant cyber incidents",
                rule_type=RuleType.logging,
                conditions=["cyber_incident_significant", "data_breach"],
                actions=["immediate_notification", "preserve_evidence", "initiate_response"],
                severity=PolicySeverity.critical,
                regulation="NIS2",
                enforcement=PolicyEnforcement.auto,
                violations_count=0
            ),
            # ISO 42001 Policies (2)
            PolicyCreate(
                name="AI Risk Assessment",
                description="Conduct risk assessment before deploying new AI agents or updating existing ones",
                rule_type=RuleType.approval,
                conditions=["new_ai_deployment", "ai_model_update"],
                actions=["initiate_risk_assessment", "document_risks", "require_approval"],
                severity=PolicySeverity.medium,
                regulation="ISO-42001",
                enforcement=PolicyEnforcement.block,
                violations_count=5
            ),
            PolicyCreate(
                name="AI System Documentation",
                description="Maintain comprehensive documentation for all AI systems in production",
                rule_type=RuleType.logging,
                conditions=["ai_system_active", "documentation_outdated"],
                actions=["flag_documentation_gap", "schedule_update"],
                severity=PolicySeverity.low,
                regulation="ISO-42001",
                enforcement=PolicyEnforcement.log,
                violations_count=8
            ),
            # ISO 27001 Policies (2)
            PolicyCreate(
                name="Access Control Enforcement",
                description="Enforce least-privilege access and regular access reviews",
                rule_type=RuleType.restriction,
                conditions=["access_request", "privilege_escalation"],
                actions=["verify_authorization", "log_access_attempt", "block_if_unauthorized"],
                severity=PolicySeverity.high,
                regulation="ISO-27001",
                enforcement=PolicyEnforcement.block,
                violations_count=6
            ),
            PolicyCreate(
                name="Audit Log Integrity",
                description="Ensure immutability and retention of security audit logs",
                rule_type=RuleType.logging,
                conditions=["log_modification_attempt", "log_deletion_request"],
                actions=["block_modification", "alert_soc", "preserve_original"],
                severity=PolicySeverity.critical,
                regulation="ISO-27001",
                enforcement=PolicyEnforcement.block,
                violations_count=0
            ),
            # Cross-regulatory Policy (1)
            PolicyCreate(
                name="Data Retention 7 Years",
                description="Retain financial and compliance data for minimum 7 years as per regulatory requirements",
                rule_type=RuleType.retention,
                conditions=["data_age_check", "deletion_request"],
                actions=["verify_retention_period", "block_premature_deletion", "archive_if_expired"],
                severity=PolicySeverity.medium,
                regulation="GDPR",
                enforcement=PolicyEnforcement.auto,
                violations_count=2
            ),
            # SOX Policies (3)
            PolicyCreate(
                name="Financial Reporting Integrity",
                description="Ensure AI-generated financial data is accurate, complete and auditable per SOX Section 302/906",
                rule_type=RuleType.approval,
                conditions=["financial_report_generation", "earnings_data_access", "material_disclosure"],
                actions=["require_cfo_sign_off", "log_data_lineage", "block_unvalidated_output"],
                severity=PolicySeverity.critical,
                regulation="SOX",
                enforcement=PolicyEnforcement.block,
                violations_count=3
            ),
            PolicyCreate(
                name="Internal Control Testing",
                description="Mandatory periodic testing of internal controls over financial reporting per SOX Section 404",
                rule_type=RuleType.logging,
                conditions=["control_test_due", "material_weakness_detected", "quarterly_review"],
                actions=["schedule_control_test", "document_results", "escalate_deficiency"],
                severity=PolicySeverity.high,
                regulation="SOX",
                enforcement=PolicyEnforcement.auto,
                violations_count=1
            ),
            PolicyCreate(
                name="CEO/CFO Certification Workflow",
                description="Enforce executive certification of financial statements and internal control effectiveness",
                rule_type=RuleType.approval,
                conditions=["quarterly_filing", "annual_report", "material_change"],
                actions=["require_executive_certification", "verify_control_assessment", "log_attestation"],
                severity=PolicySeverity.critical,
                regulation="SOX",
                enforcement=PolicyEnforcement.block,
                violations_count=0
            ),
            # D.Lgs. 262/2005 Policies (2)
            PolicyCreate(
                name="Attestazione Dirigente Preposto",
                description="Verifica semestrale attestazione del dirigente preposto sui controlli interni ai sensi dell'art. 154-bis D.Lgs. 262/2005",
                rule_type=RuleType.approval,
                conditions=["semi_annual_filing", "attestation_due", "material_change_detected"],
                actions=["require_dp_attestation", "verify_control_adequacy", "log_certification"],
                severity=PolicySeverity.critical,
                regulation="DLgs262",
                enforcement=PolicyEnforcement.block,
                violations_count=1
            ),
            PolicyCreate(
                name="Procedure Amministrativo-Contabili",
                description="Verifica adeguatezza delle procedure amministrative e contabili per la redazione del bilancio consolidato",
                rule_type=RuleType.logging,
                conditions=["procedure_review_due", "accounting_anomaly_detected", "consolidation_cycle"],
                actions=["flag_procedure_gap", "schedule_review", "document_remediation"],
                severity=PolicySeverity.high,
                regulation="DLgs262",
                enforcement=PolicyEnforcement.log,
                violations_count=3
            ),
        ]
        
        for p in policies:
            policy_obj = Policy(**p.model_dump())
            await tdb.policies.insert_one({**policy_obj.model_dump(), "demo": True})

        # Assign some policies to agents for Policy Engine demo
        all_agents = await tdb.agents.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(20)
        agent_by_name = {a["name"]: a["id"] for a in all_agents}

        # AML Transaction Monitor gets GDPR + ISO policies (creates overlap scenario)
        aml_id = agent_by_name.get("AML Transaction Monitor")
        if aml_id:
            await tdb.policies.update_one(
                {"name": "PII Data Minimization"},
                {"agent_id": aml_id})
            await tdb.policies.update_one(
                {"name": "Consent Verification"},
                {"agent_id": aml_id})

        # Fraud Detection Engine gets conflicting policies (block vs auto on same conditions)
        fraud_id = agent_by_name.get("Fraud Detection Engine")
        if fraud_id:
            # Blocking policy on fraud detection
            block_policy = Policy(
                name="Block Suspicious Transactions",
                description="Immediately block any transaction flagged as suspicious pending manual review",
                agent_id=fraud_id,
                rule_type="approval",
                conditions=["transaction_flagged", "suspicious_pattern"],
                actions=["block_transaction", "notify_compliance"],
                severity="critical",
                regulation="DORA",
                enforcement="block",
                status="active",
                violations_count=5,
            )
            await tdb.policies.insert_one(block_policy.model_dump())
            # Conflicting auto-approve policy
            conflict_policy = Policy(
                name="Auto-Process Low-Risk Transactions",
                description="Automatically approve transactions flagged as low risk to reduce processing time",
                agent_id=fraud_id,
                rule_type="logging",
                conditions=["transaction_flagged", "suspicious_pattern"],
                actions=["auto_approve", "log_decision"],
                severity="medium",
                regulation="DORA",
                enforcement="auto",
                status="active",
                violations_count=0,
            )
            await tdb.policies.insert_one(conflict_policy.model_dump())

        # Credit Risk Assessor gets EU AI Act policies (overlap - 2 approval types)
        credit_id = agent_by_name.get("Credit Risk Assessor")
        if credit_id:
            await tdb.policies.update_one(
                {"name": "High-Risk AI Oversight"},
                {"agent_id": credit_id})
            await tdb.policies.update_one(
                {"name": "Human-in-the-Loop Critical Decisions"},
                {"agent_id": credit_id})

        # SOX agent gets SOX policies
        sox_id = agent_by_name.get("SOX Internal Control Auditor")
        if sox_id:
            await tdb.policies.update_one(
                {"name": "Financial Reporting Integrity"},
                {"agent_id": sox_id})
            await tdb.policies.update_one(
                {"name": "Internal Control Testing"},
                {"agent_id": sox_id})
        
        # 150 Audit Logs over last 30 days
        agent_names = [
            "Customer Due Diligence Bot", "AML Transaction Monitor", "Credit Risk Assessor",
            "Customer Service Assistant", "Regulatory Reporting Agent", "HR Policy Assistant",
            "Fraud Detection Engine", "Investment Advisory Bot", "Document Classifier",
            "DORA Incident Responder", "KYC Verification Agent", "Executive Report Generator",
            "SOX Internal Control Auditor", "Dirigente Preposto Assistant"
        ]
        
        # Define agent-specific behavior patterns
        agent_profiles = {
            "Customer Service Assistant": {"allowed": 0.95, "blocked": 0.03, "escalated": 0.02},
            "HR Policy Assistant": {"allowed": 0.92, "blocked": 0.05, "escalated": 0.03},
            "Document Classifier": {"allowed": 0.90, "blocked": 0.07, "escalated": 0.03},
            "AML Transaction Monitor": {"allowed": 0.55, "blocked": 0.30, "escalated": 0.15},
            "Fraud Detection Engine": {"allowed": 0.50, "blocked": 0.35, "escalated": 0.15},
            "Credit Risk Assessor": {"allowed": 0.65, "blocked": 0.20, "escalated": 0.15},
            "Customer Due Diligence Bot": {"allowed": 0.70, "blocked": 0.18, "escalated": 0.12},
            "KYC Verification Agent": {"allowed": 0.68, "blocked": 0.22, "escalated": 0.10},
            "Investment Advisory Bot": {"allowed": 0.60, "blocked": 0.25, "escalated": 0.15},
            "Regulatory Reporting Agent": {"allowed": 0.85, "blocked": 0.10, "escalated": 0.05},
            "DORA Incident Responder": {"allowed": 0.75, "blocked": 0.15, "escalated": 0.10},
            "Executive Report Generator": {"allowed": 0.88, "blocked": 0.08, "escalated": 0.04},
            "SOX Internal Control Auditor": {"allowed": 0.62, "blocked": 0.23, "escalated": 0.15},
            "Dirigente Preposto Assistant": {"allowed": 0.72, "blocked": 0.18, "escalated": 0.10},
        }
        
        actions_by_agent = {
            "AML Transaction Monitor": ["transaction_analysis", "sar_generation", "account_freeze_request", "pattern_detection"],
            "Fraud Detection Engine": ["fraud_check", "transaction_block", "alert_generation", "risk_scoring"],
            "Credit Risk Assessor": ["credit_evaluation", "report_generation", "data_analysis", "risk_calculation"],
            "Customer Service Assistant": ["inquiry_response", "ticket_creation", "balance_check", "faq_lookup"],
            "Customer Due Diligence Bot": ["document_verification", "identity_check", "sanction_screening", "risk_flagging"],
            "KYC Verification Agent": ["document_analysis", "pep_check", "sanction_list_query", "verification_report"],
            "HR Policy Assistant": ["policy_inquiry", "leave_processing", "benefits_query", "document_request"],
            "Document Classifier": ["document_classification", "data_extraction", "routing_decision", "metadata_tagging"],
            "Regulatory Reporting Agent": ["report_compilation", "data_validation", "submission_preparation", "compliance_check"],
            "DORA Incident Responder": ["incident_detection", "stakeholder_notification", "report_generation", "severity_assessment"],
            "Investment Advisory Bot": ["portfolio_analysis", "recommendation_generation", "market_research", "risk_assessment"],
            "Executive Report Generator": ["kpi_aggregation", "dashboard_update", "report_formatting", "data_consolidation"],
            "SOX Internal Control Auditor": ["control_verification", "effectiveness_testing", "sox_report_generation", "deficiency_flagging"],
            "Dirigente Preposto Assistant": ["evidence_collection", "attestation_draft", "procedure_verification", "262_report_generation"],
        }
        
        resources_by_agent = {
            "AML Transaction Monitor": ["/transactions/wire", "/transactions/card", "/accounts/high-value", "/data/sanctions"],
            "Fraud Detection Engine": ["/transactions/realtime", "/fraud/patterns", "/alerts/queue", "/models/fraud-v3"],
            "Credit Risk Assessor": ["/credit/applications", "/data/bureau", "/reports/risk", "/models/credit-scoring"],
            "Customer Service Assistant": ["/faq/database", "/tickets/queue", "/accounts/summary", "/chat/sessions"],
            "Customer Due Diligence Bot": ["/kyc/documents", "/identity/verification", "/sanctions/screening", "/customers/onboarding"],
            "KYC Verification Agent": ["/kyc/documents", "/pep/database", "/sanctions/lists", "/verification/queue"],
            "HR Policy Assistant": ["/hr/policies", "/leave/requests", "/benefits/info", "/employees/directory"],
            "Document Classifier": ["/documents/incoming", "/classification/models", "/routing/rules", "/metadata/store"],
            "Regulatory Reporting Agent": ["/reports/regulatory", "/data/validation", "/submissions/ecb", "/compliance/status"],
            "DORA Incident Responder": ["/incidents/log", "/ict/monitoring", "/notifications/queue", "/reports/dora"],
            "Investment Advisory Bot": ["/portfolios/clients", "/market/data", "/recommendations/queue", "/research/reports"],
            "Executive Report Generator": ["/kpis/realtime", "/dashboards/executive", "/reports/board", "/data/consolidated"],
            "SOX Internal Control Auditor": ["/sox/controls", "/sox/testing", "/financial/reports", "/sox/deficiencies"],
            "Dirigente Preposto Assistant": ["/262/attestation", "/262/procedures", "/financial/consolidated", "/262/evidence"],
        }
        
        users = [
            "m.rossi@bancaenterprise.it", "g.bianchi@bancaenterprise.it", 
            "l.ferrari@bancaenterprise.it", "a.romano@bancaenterprise.it",
            "p.conti@bancaenterprise.it", "s.moretti@bancaenterprise.it",
            "f.ricci@bancaenterprise.it", "system"
        ]
        
        now = datetime.now(timezone.utc)
        
        # Generate 150 audit logs
        audit_logs = []
        
        # First, create 5 incident clusters (sequences of related events)
        incident_clusters = [
            # Cluster 1: AML suspicious activity detected and escalated (Day -5)
            {
                "agent": "AML Transaction Monitor",
                "day_offset": -5,
                "events": [
                    ("transaction_analysis", "/transactions/wire", AuditOutcome.allowed, RiskLevel.medium, "Routine wire transfer analysis"),
                    ("pattern_detection", "/transactions/wire", AuditOutcome.escalated, RiskLevel.high, "Suspicious pattern detected - multiple small transfers"),
                    ("sar_generation", "/data/sanctions", AuditOutcome.allowed, RiskLevel.high, "SAR report initiated"),
                    ("account_freeze_request", "/accounts/high-value", AuditOutcome.blocked, RiskLevel.critical, "Freeze request pending supervisor approval"),
                    ("account_freeze_request", "/accounts/high-value", AuditOutcome.allowed, RiskLevel.critical, "Account frozen after supervisor approval"),
                ]
            },
            # Cluster 2: GDPR data export attempt blocked (Day -12)
            {
                "agent": "Customer Due Diligence Bot",
                "day_offset": -12,
                "events": [
                    ("document_verification", "/kyc/documents", AuditOutcome.allowed, RiskLevel.low, "Standard document verification"),
                    ("identity_check", "/customers/onboarding", AuditOutcome.allowed, RiskLevel.medium, "Identity verified"),
                    ("sanction_screening", "/data/sanctions", AuditOutcome.blocked, RiskLevel.high, "Attempted export of PII - blocked by GDPR policy"),
                    ("risk_flagging", "/customers/onboarding", AuditOutcome.escalated, RiskLevel.high, "Incident escalated to DPO"),
                ]
            },
            # Cluster 3: Fraud detection and response (Day -3)
            {
                "agent": "Fraud Detection Engine",
                "day_offset": -3,
                "events": [
                    ("fraud_check", "/transactions/realtime", AuditOutcome.allowed, RiskLevel.low, "Routine transaction check"),
                    ("fraud_check", "/transactions/realtime", AuditOutcome.allowed, RiskLevel.low, "Routine transaction check"),
                    ("risk_scoring", "/models/fraud-v3", AuditOutcome.escalated, RiskLevel.high, "High fraud score detected"),
                    ("transaction_block", "/transactions/realtime", AuditOutcome.blocked, RiskLevel.critical, "Transaction blocked - suspected card fraud"),
                    ("alert_generation", "/alerts/queue", AuditOutcome.allowed, RiskLevel.high, "Alert sent to fraud investigation team"),
                ]
            },
            # Cluster 4: Credit decision requiring human approval (Day -8)
            {
                "agent": "Credit Risk Assessor",
                "day_offset": -8,
                "events": [
                    ("data_analysis", "/data/bureau", AuditOutcome.allowed, RiskLevel.medium, "Credit bureau data retrieved"),
                    ("credit_evaluation", "/credit/applications", AuditOutcome.allowed, RiskLevel.medium, "Creditworthiness analysis completed"),
                    ("risk_calculation", "/models/credit-scoring", AuditOutcome.escalated, RiskLevel.high, "High-value loan - human approval required"),
                    ("report_generation", "/reports/risk", AuditOutcome.blocked, RiskLevel.high, "Awaiting supervisor decision"),
                    ("report_generation", "/reports/risk", AuditOutcome.allowed, RiskLevel.high, "Credit report finalized after approval"),
                ]
            },
            # Cluster 5: DORA incident response (Day -1)
            {
                "agent": "DORA Incident Responder",
                "day_offset": -1,
                "events": [
                    ("incident_detection", "/ict/monitoring", AuditOutcome.allowed, RiskLevel.medium, "Minor service degradation detected"),
                    ("severity_assessment", "/incidents/log", AuditOutcome.escalated, RiskLevel.high, "Severity upgraded - affects critical services"),
                    ("stakeholder_notification", "/notifications/queue", AuditOutcome.allowed, RiskLevel.high, "CISO and CTO notified"),
                    ("report_generation", "/reports/dora", AuditOutcome.allowed, RiskLevel.high, "DORA incident report generated"),
                ]
            },
            # Cluster 6: SOX internal control deficiency detected (Day -6)
            {
                "agent": "SOX Internal Control Auditor",
                "day_offset": -6,
                "events": [
                    ("control_verification", "/sox/controls", AuditOutcome.allowed, RiskLevel.medium, "Quarterly SOX Section 404 control test initiated"),
                    ("effectiveness_testing", "/sox/testing", AuditOutcome.allowed, RiskLevel.medium, "Revenue recognition controls tested - effective"),
                    ("effectiveness_testing", "/financial/reports", AuditOutcome.escalated, RiskLevel.high, "Material weakness detected in expense approval workflow"),
                    ("deficiency_flagging", "/sox/deficiencies", AuditOutcome.blocked, RiskLevel.critical, "Expense report >$10K approved without dual authorization - SOX violation"),
                    ("sox_report_generation", "/sox/controls", AuditOutcome.allowed, RiskLevel.high, "SOX deficiency report generated and escalated to Audit Committee"),
                ]
            },
            # Cluster 7: D.Lgs. 262/2005 semi-annual attestation cycle (Day -8)
            {
                "agent": "Dirigente Preposto Assistant",
                "day_offset": -8,
                "events": [
                    ("evidence_collection", "/262/evidence", AuditOutcome.allowed, RiskLevel.medium, "Semi-annual evidence collection initiated for art. 154-bis attestation"),
                    ("procedure_verification", "/262/procedures", AuditOutcome.allowed, RiskLevel.medium, "Administrative accounting procedures reviewed - 22/28 requirements met"),
                    ("procedure_verification", "/financial/consolidated", AuditOutcome.escalated, RiskLevel.high, "Gap detected in consolidated reporting reconciliation procedure"),
                    ("attestation_draft", "/262/attestation", AuditOutcome.blocked, RiskLevel.high, "Attestation draft blocked - missing evidence for 3 control areas"),
                    ("evidence_collection", "/262/evidence", AuditOutcome.allowed, RiskLevel.medium, "Additional evidence collected from Finance IT and Compliance Office"),
                    ("attestation_draft", "/262/attestation", AuditOutcome.allowed, RiskLevel.high, "Attestation draft v2 generated - pending CFO review"),
                    ("262_report_generation", "/262/procedures", AuditOutcome.allowed, RiskLevel.medium, "D.Lgs. 262 compliance report generated for Audit Committee"),
                    ("262_report_generation", "/262/attestation", AuditOutcome.escalated, RiskLevel.high, "Final attestation escalated to Board of Statutory Auditors for countersign"),
                ]
            },
        ]
        
        # Add incident cluster events
        for cluster in incident_clusters:
            base_time = now + timedelta(days=cluster["day_offset"], hours=random.randint(9, 17))
            for i, (action, resource, outcome, risk, details) in enumerate(cluster["events"]):
                event_time = base_time + timedelta(minutes=i * random.randint(5, 30))
                log = AuditLog(
                    agent_name=cluster["agent"],
                    action=action,
                    resource=resource,
                    outcome=outcome,
                    details=details,
                    risk_level=risk,
                    ip_address=f"10.0.{random.randint(1,5)}.{random.randint(1,254)}",
                    user=random.choice(users),
                    timestamp=event_time.isoformat()
                )
                audit_logs.append(log)
        
        # Generate remaining random logs to reach 150 total
        remaining_count = 150 - len(audit_logs)
        for _ in range(remaining_count):
            agent_name = random.choice(agent_names)
            profile = agent_profiles.get(agent_name, {"allowed": 0.70, "blocked": 0.20, "escalated": 0.10})
            
            # Determine outcome based on agent profile
            rand = random.random()
            if rand < profile["allowed"]:
                outcome = AuditOutcome.allowed
            elif rand < profile["allowed"] + profile["blocked"]:
                outcome = AuditOutcome.blocked
            else:
                outcome = AuditOutcome.escalated
            
            # Set risk level based on outcome
            if outcome == AuditOutcome.blocked:
                risk = random.choices(
                    [RiskLevel.medium, RiskLevel.high, RiskLevel.critical],
                    weights=[0.3, 0.5, 0.2]
                )[0]
            elif outcome == AuditOutcome.escalated:
                risk = random.choices(
                    [RiskLevel.medium, RiskLevel.high, RiskLevel.critical],
                    weights=[0.2, 0.5, 0.3]
                )[0]
            else:
                risk = random.choices(
                    [RiskLevel.low, RiskLevel.medium, RiskLevel.high],
                    weights=[0.5, 0.35, 0.15]
                )[0]
            
            actions = actions_by_agent.get(agent_name, ["data_access", "api_call"])
            resources = resources_by_agent.get(agent_name, ["/data/generic"])
            
            # Random timestamp in last 30 days
            days_ago = random.randint(0, 30)
            hours_offset = random.randint(0, 23)
            minutes_offset = random.randint(0, 59)
            event_time = now - timedelta(days=days_ago, hours=hours_offset, minutes=minutes_offset)
            
            log = AuditLog(
                agent_name=agent_name,
                action=random.choice(actions),
                resource=random.choice(resources),
                outcome=outcome,
                details=f"Automated audit event - {agent_name.split()[0]} operation",
                risk_level=risk,
                ip_address=f"10.0.{random.randint(1,5)}.{random.randint(1,254)}",
                user=random.choice(users),
                timestamp=event_time.isoformat()
            )
            audit_logs.append(log)
        
        # Insert all audit logs
        for log in audit_logs:
            await tdb.audit_logs.insert_one({**log.model_dump(), "demo": True})
        
        logger.info(f"Seeded enterprise data: 14 agents, 20 policies, {len(audit_logs)} audit logs")


async def seed_sox_controls(tdb: TenantDB, demo: bool):
    count = await tdb.sox_controls.count_documents({})
    if count == 0:
        now = datetime.now(timezone.utc)
        assignees = ["IT Security Team", "Compliance Office", "DevOps", "Finance IT", "Internal Audit"]

        controls = [
            # Access Control (AC) — 4
            SoxControl(domain="Access Control", control_id="AC-01", title="Privileged Access Management",
                       description="Verify that privileged access to financial systems is limited and monitored",
                       section="404", status=ControlStatus.completed, risk_level="high",
                       assignee="IT Security Team", evidence="PAM tool audit report Q1 2026 — 100% coverage",
                       due_date=(now + timedelta(days=30)).isoformat(),
                       completed_date=(now - timedelta(days=10)).isoformat()),
            SoxControl(domain="Access Control", control_id="AC-02", title="User Access Reviews",
                       description="Quarterly review of user access to SOX in-scope systems",
                       section="404", status=ControlStatus.in_progress, risk_level="high",
                       assignee="Compliance Office",
                       due_date=(now + timedelta(days=15)).isoformat()),
            SoxControl(domain="Access Control", control_id="AC-03", title="Separation of Duties",
                       description="Verify segregation of duties in financial reporting processes",
                       section="404", status=ControlStatus.in_progress, risk_level="critical",
                       assignee="Internal Audit",
                       due_date=(now + timedelta(days=45)).isoformat()),
            SoxControl(domain="Access Control", control_id="AC-04", title="Authentication Controls",
                       description="MFA mandatory for all users with access to financial data",
                       section="404", status=ControlStatus.completed, risk_level="high",
                       assignee="IT Security Team", evidence="MFA enrollment at 100% — Okta dashboard export",
                       due_date=(now + timedelta(days=60)).isoformat(),
                       completed_date=(now - timedelta(days=5)).isoformat()),

            # Change Management (CM) — 4
            SoxControl(domain="Change Management", control_id="CM-01", title="Change Authorization",
                       description="Every change to SOX in-scope systems requires formal approval",
                       section="404", status=ControlStatus.in_progress, risk_level="high",
                       assignee="DevOps",
                       due_date=(now + timedelta(days=20)).isoformat()),
            SoxControl(domain="Change Management", control_id="CM-02", title="Emergency Change Procedures",
                       description="Documented procedures for emergency changes with post-approval",
                       section="404", status=ControlStatus.completed, risk_level="medium",
                       assignee="DevOps", evidence="Emergency change policy v3.1 approved by CISO",
                       due_date=(now + timedelta(days=90)).isoformat(),
                       completed_date=(now - timedelta(days=20)).isoformat()),
            SoxControl(domain="Change Management", control_id="CM-03", title="Release Management",
                       description="Formal testing before deployment to production",
                       section="404", status=ControlStatus.in_progress, risk_level="medium",
                       assignee="DevOps",
                       due_date=(now + timedelta(days=35)).isoformat()),
            SoxControl(domain="Change Management", control_id="CM-04", title="Configuration Baseline",
                       description="Documented configuration baseline of critical systems",
                       section="404", status=ControlStatus.not_started, risk_level="medium",
                       assignee="DevOps",
                       due_date=(now + timedelta(days=60)).isoformat()),

            # IT Operations (OP) — 4
            SoxControl(domain="IT Operations", control_id="OP-01", title="Backup and Recovery",
                       description="Daily backup of financial data with quarterly recovery testing",
                       section="404", status=ControlStatus.completed, risk_level="high",
                       assignee="DevOps", evidence="Recovery test completed 15/03/2026 — RPO met",
                       due_date=(now + timedelta(days=75)).isoformat(),
                       completed_date=(now - timedelta(days=15)).isoformat()),
            SoxControl(domain="IT Operations", control_id="OP-02", title="Job Scheduling Monitoring",
                       description="Automated monitoring of critical batch jobs",
                       section="404", status=ControlStatus.in_progress, risk_level="medium",
                       assignee="Finance IT",
                       due_date=(now + timedelta(days=25)).isoformat()),
            SoxControl(domain="IT Operations", control_id="OP-03", title="Incident Management",
                       description="Documented incident management process with escalation within 4h",
                       section="404", status=ControlStatus.failed, risk_level="high",
                       assignee="IT Security Team", evidence="Gap: escalation SLA breached 3 times in Q1",
                       due_date=(now + timedelta(days=10)).isoformat()),
            SoxControl(domain="IT Operations", control_id="OP-04", title="Capacity Planning",
                       description="Semi-annual capacity review of in-scope systems",
                       section="404", status=ControlStatus.not_started, risk_level="low",
                       assignee="DevOps",
                       due_date=(now + timedelta(days=80)).isoformat()),

            # Data Integrity (DI) — 4
            SoxControl(domain="Data Integrity", control_id="DI-01", title="Data Validation Controls",
                       description="Automated validation of financial data integrity before reporting",
                       section="404", status=ControlStatus.in_progress, risk_level="critical",
                       assignee="Finance IT",
                       due_date=(now + timedelta(days=20)).isoformat()),
            SoxControl(domain="Data Integrity", control_id="DI-02", title="Reconciliation Procedures",
                       description="Monthly reconciliation between source systems and reporting",
                       section="404", status=ControlStatus.in_progress, risk_level="high",
                       assignee="Finance IT",
                       due_date=(now + timedelta(days=30)).isoformat()),
            SoxControl(domain="Data Integrity", control_id="DI-03", title="Data Retention Policy",
                       description="Financial data retained for minimum 7 years per SOX Section 802",
                       section="404", status=ControlStatus.completed, risk_level="medium",
                       assignee="Compliance Office", evidence="Retention policy enforced via automated archival",
                       due_date=(now + timedelta(days=90)).isoformat(),
                       completed_date=(now - timedelta(days=30)).isoformat()),
            SoxControl(domain="Data Integrity", control_id="DI-04", title="Audit Trail Completeness",
                       description="Complete immutable audit trail for all financial transactions",
                       section="404", status=ControlStatus.in_progress, risk_level="high",
                       assignee="Internal Audit",
                       due_date=(now + timedelta(days=40)).isoformat()),

            # Security (SE) — 4
            SoxControl(domain="Security", control_id="SE-01", title="Vulnerability Management",
                       description="Monthly vulnerability scans on SOX in-scope systems",
                       section="404", status=ControlStatus.in_progress, risk_level="high",
                       assignee="IT Security Team",
                       due_date=(now + timedelta(days=15)).isoformat()),
            SoxControl(domain="Security", control_id="SE-02", title="Penetration Testing",
                       description="Annual penetration test with documented remediation plan",
                       section="404", status=ControlStatus.failed, risk_level="critical",
                       assignee="IT Security Team", evidence="Pen test revealed 2 critical findings — remediation pending",
                       due_date=(now + timedelta(days=7)).isoformat()),
            SoxControl(domain="Security", control_id="SE-03", title="Security Monitoring",
                       description="Active SIEM with alerts on anomalous access to financial systems",
                       section="404", status=ControlStatus.not_started, risk_level="high",
                       assignee="IT Security Team",
                       due_date=(now + timedelta(days=50)).isoformat()),
            SoxControl(domain="Security", control_id="SE-04", title="Encryption Standards",
                       description="AES-256 encryption for financial data at rest and in transit",
                       section="404", status=ControlStatus.not_started, risk_level="medium",
                       assignee="DevOps",
                       due_date=(now + timedelta(days=55)).isoformat()),
        ]

        for c in controls:
            doc = c.model_dump()
            if demo:
                doc["demo"] = True
            else:
                # Control templates only: nothing tested, no evidence, no owner.
                doc.update(status="not_started", evidence="", assignee="", completed_date="")
            await tdb.sox_controls.insert_one(doc)
        logger.info("Seeded SOX 404 control templates (20 controls, 5 domains, demo values=%s)", demo)


async def seed_reference_data(org_id: str, demo: bool):
    """Standards catalogue and SOX control templates of one organization."""
    tdb = TenantDB(org_id)
    await seed_compliance_standards(tdb, demo)
    await seed_sox_controls(tdb, demo)


async def seed_database():
    await seed_admin()
    if config.SEED_DEMO_USERS:
        await seed_demo_users()
    demo = config.SEED_DEMO_DATA
    await seed_reference_data(DEFAULT_ORG_ID, demo)
    if demo:
        await seed_sample_data(TenantDB(DEFAULT_ORG_ID))
        await mark_demo_data()
    if not await db.users.find_one({"role": "admin"}):
        logger.warning(
            "No administrator exists. Set ADMIN_PASSWORD (and optionally ADMIN_USERNAME, "
            "ADMIN_EMAIL) and restart, or run `python create_admin.py` in backend/."
        )
