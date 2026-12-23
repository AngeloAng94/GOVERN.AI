"""
Two companies written straight into the test database.

Seeding through MongoDB (not through the API) keeps these tests independent of
how organizations are created: the same test runs against any version of the
backend and fails if one company can see or change the other's data.
"""
import io
import os
import uuid
from datetime import datetime, timezone

import bcrypt
import httpx
import pymongo
from pypdf import PdfReader

BASE = os.environ["API_BASE_URL"].rstrip("/") + "/api"
ROLES = ("admin", "dpo", "auditor", "viewer")
PASSWORD = "tenant-test-password"
NOW = "2099-01-01T00:00:00+00:00"  # newest record: always on the first page


def open_database():
    if not os.environ.get("TEST_DB_URL"):
        return None  # external server: no direct database access
    return pymongo.MongoClient(os.environ["TEST_DB_URL"])[os.environ["TEST_DB_NAME"]]


class Company:
    """One tenant: a user per role and one record in every collection."""

    def __init__(self, db, name):
        self.db, self.name = db, name
        self.org_id = f"org-{name}-{uuid.uuid4().hex[:6]}"
        self.marker = f"CONFIDENTIAL-{name.upper()}"
        self.ids = {k: str(uuid.uuid4()) for k in
                    ("agent", "policy", "audit", "standard", "control", "conflict", "session")}
        self.headers, self._pw = {}, bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(4)).decode()
        m, org, i = self.marker, {"org_id": self.org_id}, self.ids
        db.organizations.insert_one({"id": self.org_id, "name": m, "created_at": NOW})
        for role in ROLES:
            db.users.insert_one({**org, "id": str(uuid.uuid4()), "username": self.user(role), "role": role,
                                 "email": f"{self.user(role)}@example.com", "password_hash": self._pw,
                                 "full_name": m, "created_at": NOW})
        db.agents.insert_one({**org, "id": i["agent"], "name": f"{m} agent", "description": m, "status": "active",
                              "risk_level": "critical", "model_type": "x", "allowed_actions": [], "owner": m,
                              "restricted_domains": [], "data_classification": "internal",
                              "created_at": NOW, "updated_at": NOW})
        db.policies.insert_one({**org, "id": i["policy"], "name": f"{m} policy", "description": m, "status": "active",
                                "agent_id": None, "rule_type": "restriction", "conditions": [], "actions": [],
                                "severity": "low", "regulation": "GDPR", "enforcement": "block",
                                "created_at": NOW, "updated_at": NOW})
        db.audit_logs.insert_one({**org, "id": i["audit"], "timestamp": NOW, "agent_name": f"{m} agent",
                                  "action": "seeded", "resource": m, "outcome": "blocked", "risk_level": "high",
                                  "details": m, "user": self.user("admin")})
        db.compliance_standards.insert_one({**org, "id": i["standard"], "code": f"STD-{m}", "name": m,
                                            "description": m, "status": "in_progress", "progress": 50,
                                            "requirements_total": 10, "requirements_met": 5,
                                            "category": "regulation", "last_assessment": NOW, "next_review": NOW})
        db.sox_controls.insert_one({**org, "id": i["control"], "control_id": "XX-01", "domain": m, "title": m,
                                    "description": m, "section": "404", "status": "in_progress", "evidence": m,
                                    "assignee": m, "risk_level": "high", "due_date": NOW, "completed_date": ""})
        db.conflict_scans.insert_one({**org, "timestamp": NOW, "total_conflicts": 1, "by_type": {m: 1}, "by_severity": {}})
        db.score_history.insert_one({**org, "timestamp": NOW, "overall_score": 1, "overall_band": m,
                                     "agent_snapshots": [], "standard_snapshots": []})
        db.chat_messages.insert_one({**org, "id": str(uuid.uuid4()), "session_id": i["session"], "role": "user",
                                     "user": self.user("admin"), "content": m, "timestamp": NOW})

    def user(self, role):
        return f"{self.org_id}-{role}"

    def login(self):
        for role in ROLES:
            r = httpx.post(f"{BASE}/auth/login", json={"username": self.user(role), "password": PASSWORD}, timeout=30)
            assert r.status_code == 200, r.text
            self.headers[role] = {"Authorization": f"Bearer {r.json()['token']}"}
        return self

    def call(self, method, path, role="admin", **kw):
        return httpx.request(method, f"{BASE}{path}", headers=self.headers[role], timeout=30, **kw)

    def conflict_id(self):
        """Id of the coverage gap raised by this company's critical agent."""
        found = [c["id"] for c in self.call("GET", "/policy-engine/conflicts").json()["conflicts"]
                 if self.ids["agent"] in c["agent_ids"]]
        return found[0]


def body_text(resp):
    if "pdf" in resp.headers.get("content-type", ""):
        return "".join(p.extract_text() for p in PdfReader(io.BytesIO(resp.content)).pages).replace("\n", "")
    return resp.text


def utcnow():
    return datetime.now(timezone.utc).isoformat()
