"""
GOVERN.AI Backend API Tests
Adapted for modular architecture with routes/
"""

import pytest
import httpx
import os
import time

# Set by conftest.py (throw-away server) or by the caller (external server).
API_URL = os.environ["API_BASE_URL"].rstrip("/")
BASE = f"{API_URL}/api"

# Demo accounts are seeded with SEED_DEMO_USERS=true; their password is the
# server's DEMO_PASSWORD (random per run when conftest starts the server).
TEST_USER = "demo-admin"
TEST_PASS = os.environ["TEST_PASSWORD"]

# Shared token cache to avoid rate limiting
_token_cache = {"token": None, "expires": 0}

def get_auth_token(client):
    """Get a valid auth token, using cache to avoid rate limits"""
    global _token_cache
    current_time = time.time()
    
    # Return cached token if still valid (cache for 5 minutes)
    if _token_cache["token"] and current_time < _token_cache["expires"]:
        return _token_cache["token"]
    
    # Get new token
    for attempt in range(3):
        resp = client.post(f"{BASE}/auth/login", json={"username": TEST_USER, "password": TEST_PASS})
        if resp.status_code == 200:
            token = resp.json()["token"]
            _token_cache["token"] = token
            _token_cache["expires"] = current_time + 300  # 5 minutes
            return token
        elif resp.status_code == 429:
            time.sleep(10)  # Wait for rate limit reset
        else:
            break
    
    raise Exception(f"Failed to get auth token: {resp.status_code} {resp.text}")


class TestAuth:
    """Authentication tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        yield
        self.client.close()
    
    def test_login_success(self):
        """Test successful login"""
        resp = self.client.post(f"{BASE}/auth/login", json={"username": TEST_USER, "password": TEST_PASS})
        assert resp.status_code == 200
        data = resp.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["username"] == TEST_USER
        assert data["user"]["role"] == "admin"
    
    def test_login_invalid_credentials(self):
        """Test login with wrong password"""
        resp = self.client.post(f"{BASE}/auth/login", json={"username": TEST_USER, "password": "wrongpassword"})
        assert resp.status_code == 401
    
    def test_login_nonexistent_user(self):
        """Test login with nonexistent user"""
        resp = self.client.post(f"{BASE}/auth/login", json={"username": "nonexistent", "password": "password"})
        assert resp.status_code == 401
    
    def test_me_without_token(self):
        """Test /me endpoint without authentication"""
        resp = self.client.get(f"{BASE}/auth/me")
        assert resp.status_code == 401
    
    def test_me_with_valid_token(self):
        """Test /me endpoint with valid token"""
        # Login first
        login_resp = self.client.post(f"{BASE}/auth/login", json={"username": TEST_USER, "password": TEST_PASS})
        token = login_resp.json()["token"]
        
        # Get user info
        resp = self.client.get(f"{BASE}/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == TEST_USER


class TestAgents:
    """Agents CRUD tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    def test_list_agents(self):
        """Test listing agents"""
        resp = self.client.get(f"{BASE}/agents", headers=self.headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
    
    def test_create_agent(self):
        """Test creating an agent"""
        agent_data = {
            "name": "Test Agent API",
            "description": "Created by automated test",
            "model_type": "GPT-5.2",
            "risk_level": "low",
            "status": "active"
        }
        resp = self.client.post(f"{BASE}/agents", json=agent_data, headers=self.headers)
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == agent_data["name"]
        assert "id" in data
        # Cleanup
        self.client.delete(f"{BASE}/agents/{data['id']}", headers=self.headers)
    
    def test_get_agent(self):
        """Test getting a single agent"""
        # Create agent first
        agent_data = {"name": "Test Get Agent", "description": "Test"}
        create_resp = self.client.post(f"{BASE}/agents", json=agent_data, headers=self.headers)
        agent_id = create_resp.json()["id"]
        
        # Get agent
        resp = self.client.get(f"{BASE}/agents/{agent_id}", headers=self.headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == agent_id
        
        # Cleanup
        self.client.delete(f"{BASE}/agents/{agent_id}", headers=self.headers)
    
    def test_update_agent(self):
        """Test updating an agent"""
        # Create agent first
        agent_data = {"name": "Test Update Agent", "description": "Original"}
        create_resp = self.client.post(f"{BASE}/agents", json=agent_data, headers=self.headers)
        agent_id = create_resp.json()["id"]
        
        # Update agent
        update_data = {"name": "Updated Agent", "description": "Updated description"}
        resp = self.client.put(f"{BASE}/agents/{agent_id}", json=update_data, headers=self.headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Agent"
        
        # Cleanup
        self.client.delete(f"{BASE}/agents/{agent_id}", headers=self.headers)
    
    def test_delete_agent(self):
        """Test deleting an agent"""
        # Create agent first
        agent_data = {"name": "Test Delete Agent", "description": "To be deleted"}
        create_resp = self.client.post(f"{BASE}/agents", json=agent_data, headers=self.headers)
        agent_id = create_resp.json()["id"]
        
        # Delete agent
        resp = self.client.delete(f"{BASE}/agents/{agent_id}", headers=self.headers)
        assert resp.status_code == 200
        assert resp.json()["status"] == "deleted"
        
        # Verify deletion
        get_resp = self.client.get(f"{BASE}/agents/{agent_id}", headers=self.headers)
        assert get_resp.status_code == 404
    
    def test_get_nonexistent_agent(self):
        """Test getting a nonexistent agent"""
        resp = self.client.get(f"{BASE}/agents/nonexistent-id-12345", headers=self.headers)
        assert resp.status_code == 404


class TestPolicies:
    """Policies CRUD tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    def test_list_policies(self):
        """Test listing policies"""
        resp = self.client.get(f"{BASE}/policies", headers=self.headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
    
    def test_create_policy(self):
        """Test creating a policy"""
        policy_data = {
            "name": "Test Policy API",
            "description": "Created by automated test",
            "regulation": "GDPR",
            "severity": "medium",
            "enforcement": "log"
        }
        resp = self.client.post(f"{BASE}/policies", json=policy_data, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == policy_data["name"]
        assert "id" in data
        # Cleanup
        self.client.delete(f"{BASE}/policies/{data['id']}", headers=self.headers)
    
    def test_update_policy(self):
        """Test updating a policy"""
        # Create policy first
        policy_data = {"name": "Test Update Policy", "description": "Original"}
        create_resp = self.client.post(f"{BASE}/policies", json=policy_data, headers=self.headers)
        policy_id = create_resp.json()["id"]
        
        # Update policy
        update_data = {"name": "Updated Policy", "description": "Updated"}
        resp = self.client.put(f"{BASE}/policies/{policy_id}", json=update_data, headers=self.headers)
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Policy"
        
        # Cleanup
        self.client.delete(f"{BASE}/policies/{policy_id}", headers=self.headers)
    
    def test_delete_policy(self):
        """Test deleting a policy"""
        # Create policy first
        policy_data = {"name": "Test Delete Policy", "description": "To be deleted"}
        create_resp = self.client.post(f"{BASE}/policies", json=policy_data, headers=self.headers)
        policy_id = create_resp.json()["id"]
        
        # Delete policy
        resp = self.client.delete(f"{BASE}/policies/{policy_id}", headers=self.headers)
        assert resp.status_code == 200
        
        # Verify deletion
        list_resp = self.client.get(f"{BASE}/policies", headers=self.headers)
        policy_ids = [p["id"] for p in list_resp.json()]
        assert policy_id not in policy_ids


class TestAudit:
    """Audit logs tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    def test_list_audit_logs(self):
        """Test listing audit logs"""
        resp = self.client.get(f"{BASE}/audit", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        # API returns {logs: [], total: N}
        assert "logs" in data
        assert isinstance(data["logs"], list)
    
    def test_audit_logs_contain_login(self):
        """Test that audit logs contain login entries"""
        resp = self.client.get(f"{BASE}/audit", headers=self.headers)
        data = resp.json()
        logs = data.get("logs", [])
        login_logs = [l for l in logs if l.get("action") == "user_login"]
        assert len(login_logs) > 0


class TestCompliance:
    """Compliance standards tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    def test_list_compliance_standards(self):
        """Test listing compliance standards"""
        resp = self.client.get(f"{BASE}/compliance", headers=self.headers)
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_sox_standard_present(self):
        """Test that SOX standard is present in compliance standards"""
        resp = self.client.get(f"{BASE}/compliance", headers=self.headers)
        assert resp.status_code == 200
        standards = resp.json()
        codes = [s["code"] for s in standards]
        assert "SOX" in codes, f"SOX not found in compliance standards: {codes}"
        sox = next(s for s in standards if s["code"] == "SOX")
        assert sox["name"] == "SOX"
        assert sox["category"] == "regulation"
        assert sox["requirements_total"] == 44
        assert sox["requirements_met"] == 25
        assert sox["progress"] == 56

    def test_seven_compliance_standards(self):
        """Test that all 8 compliance standards are present"""
        resp = self.client.get(f"{BASE}/compliance", headers=self.headers)
        assert resp.status_code == 200
        standards = resp.json()
        expected_codes = {"GDPR", "EU-AI-ACT", "ISO-27001", "ISO-42001", "DORA", "NIS2", "SOX", "DLgs262"}
        actual_codes = {s["code"] for s in standards}
        assert expected_codes == actual_codes, f"Expected {expected_codes}, got {actual_codes}"


class TestDashboard:
    """Dashboard stats tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    def test_get_dashboard_stats(self):
        """Test getting dashboard stats"""
        resp = self.client.get(f"{BASE}/dashboard/stats", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        # API returns {agents: {total, active}, policies: {...}, ...}
        assert "agents" in data
        assert "policies" in data


class TestChat:
    """Chat (ARIA) tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=60)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()
    
    @pytest.mark.llm
    def test_chat_message(self):
        """Test sending a chat message to ARIA (Performance / GPT-4o path).

        Requires OPENAI_API_KEY (in the environment of both pytest and the server).
        Without it the skip is VISIBLE in the final report.
        """
        if not os.environ.get("OPENAI_API_KEY"):
            pytest.skip("OPENAI_API_KEY not set: Performance/GPT-4o path NOT exercised")
        resp = self.client.post(f"{BASE}/chat", json={"message": "Hello ARIA", "session_id": "test-session"}, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "response" in data
        assert len(data["response"]) > 0


class TestSovereignMode:
    """Sovereign Mode (Apertus) tests — esercitano il provider svizzero reale."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=60)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        # Ripristina sempre Performance Mode per non alterare lo stato runtime
        try:
            self.client.post(f"{BASE}/settings/ai-mode", json={"sovereign_mode": False}, headers=self.headers)
        except Exception:
            pass
        self.client.close()

    @pytest.mark.sovereign
    def test_sovereign_apertus_chat(self):
        """ARIA risponde realmente con Apertus quando la Sovereign Mode e' attiva.

        SKIPPED in modo visibile se PUBLICAI_API_KEY e' assente: in tal caso il
        path Apertus NON e' testato e il gap resta esplicito nel report.
        """
        if not os.environ.get("PUBLICAI_API_KEY"):
            pytest.skip("PUBLICAI_API_KEY absent: Sovereign Mode (Apertus) path NOT exercised")

        toggle = self.client.post(f"{BASE}/settings/ai-mode", json={"sovereign_mode": True}, headers=self.headers)
        assert toggle.status_code == 200
        state = toggle.json()
        assert state["sovereign_configured"] is True
        assert state["current_provider"] == "sovereign"

        resp = self.client.post(f"{BASE}/chat", json={"message": "Cos'e' l'EU AI Act?", "session_id": "sovereign-test"}, headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["response"]) > 0


class TestSecurityHeaders:
    """Security headers tests (FIX B3)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        yield
        self.client.close()
    
    def test_security_headers_present(self):
        """Test that security headers are present"""
        resp = self.client.get(f"{BASE}/")
        
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "DENY"
        assert resp.headers.get("X-XSS-Protection") == "1; mode=block"
        assert "strict-origin" in resp.headers.get("Referrer-Policy", "")
        assert "camera=()" in resp.headers.get("Permissions-Policy", "")


def _login(client, username):
    resp = client.post(f"{BASE}/auth/login", json={"username": username, "password": TEST_PASS})
    assert resp.status_code == 200, f"login {username}: {resp.status_code} {resp.text}"
    return {"Authorization": f"Bearer {resp.json()['token']}"}


class TestRoleBasedAccess:
    """RBAC end-to-end with one seeded demo account per role."""

    _headers = {}

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        if not TestRoleBasedAccess._headers:
            for role in ("admin", "dpo", "auditor", "viewer"):
                TestRoleBasedAccess._headers[role] = _login(self.client, f"demo-{role}")
        # Logins set the session cookie on this client: drop it so each test
        # authenticates only through the explicit Bearer header it passes.
        self.client.cookies.clear()
        self.h = TestRoleBasedAccess._headers
        yield
        self.client.close()

    def _agent(self, name):
        return {"name": name, "description": "RBAC test", "model_type": "test", "risk_level": "low", "status": "active"}

    def test_unauthenticated_is_rejected(self):
        resp = self.client.post(f"{BASE}/agents", json=self._agent("x"))
        assert resp.status_code == 401
        assert self.client.get(f"{BASE}/agents").status_code == 401

    def test_every_role_can_read(self):
        for role, headers in self.h.items():
            assert self.client.get(f"{BASE}/agents", headers=headers).status_code == 200, role
            me = self.client.get(f"{BASE}/auth/me", headers=headers).json()
            assert me["role"] == role

    def test_viewer_and_auditor_cannot_write(self):
        for role in ("viewer", "auditor"):
            resp = self.client.post(f"{BASE}/agents", json=self._agent(f"RBAC {role}"), headers=self.h[role])
            assert resp.status_code == 403, role

    def test_dpo_can_create_but_not_delete(self):
        resp = self.client.post(f"{BASE}/agents", json=self._agent("RBAC dpo"), headers=self.h["dpo"])
        assert resp.status_code == 201
        agent_id = resp.json()["id"]
        assert self.client.delete(f"{BASE}/agents/{agent_id}", headers=self.h["dpo"]).status_code == 403
        assert self.client.delete(f"{BASE}/agents/{agent_id}", headers=self.h["admin"]).status_code == 200

    def test_export_requires_auditor(self):
        assert self.client.get(f"{BASE}/audit/export/csv", headers=self.h["viewer"]).status_code == 403
        resp = self.client.get(f"{BASE}/audit/export/csv", headers=self.h["auditor"])
        assert resp.status_code == 200
        assert "text/csv" in resp.headers.get("content-type", "")

    def test_only_admin_registers_users(self):
        new_user = {"username": "rbac-new-user", "email": "rbac-new@example.com",
                    "password": "a-long-enough-password", "role": "viewer"}
        assert self.client.post(f"{BASE}/auth/register", json=new_user, headers=self.h["dpo"]).status_code == 403
        resp = self.client.post(f"{BASE}/auth/register", json=new_user, headers=self.h["admin"])
        assert resp.status_code in (200, 409)

    def test_register_rejects_short_password(self):
        weak = {"username": "rbac-weak", "email": "weak@example.com", "password": "short", "role": "viewer"}
        assert self.client.post(f"{BASE}/auth/register", json=weak, headers=self.h["admin"]).status_code == 422

    def test_only_admin_toggles_ai_mode(self):
        resp = self.client.post(f"{BASE}/settings/ai-mode", json={"sovereign_mode": False}, headers=self.h["dpo"])
        assert resp.status_code == 403


class TestSoxWizard:
    """SOX Section 404 Wizard endpoint tests"""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        self.token = get_auth_token(self.client)
        self.headers = {"Authorization": f"Bearer {self.token}"}
        yield
        self.client.close()

    def test_get_sox_controls(self):
        """Test listing SOX controls grouped by domain"""
        resp = self.client.get(f"{BASE}/sox/controls", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 20
        assert len(data["domains"]) == 5
        domain_names = {d["name"] for d in data["domains"]}
        assert domain_names == {"Access Control", "Change Management", "IT Operations", "Data Integrity", "Security"}

    def test_patch_sox_control(self):
        """Test updating a SOX control status"""
        resp = self.client.get(f"{BASE}/sox/controls", headers=self.headers)
        controls = resp.json()
        first_control = controls["domains"][0]["controls"][0]
        control_id = first_control["id"]

        patch_resp = self.client.patch(
            f"{BASE}/sox/controls/{control_id}",
            headers=self.headers,
            json={"status": "in_progress", "evidence": "Test evidence note"}
        )
        assert patch_resp.status_code == 200
        updated = patch_resp.json()
        assert updated["status"] == "in_progress"
        assert updated["evidence"] == "Test evidence note"

    def test_sox_report_json(self):
        """Test generating SOX report as JSON"""
        resp = self.client.get(f"{BASE}/sox/report", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "overall_status" in data
        assert "controls_summary" in data
        assert data["controls_summary"]["total"] == 20
        assert "fiscal_year" in data

    def test_sox_report_pdf(self):
        """Test generating SOX report as PDF"""
        resp = self.client.get(f"{BASE}/sox/report/pdf", headers=self.headers)
        assert resp.status_code == 200
        assert "application/pdf" in resp.headers.get("content-type", "")

    def test_sox_readiness_score(self):
        """Test SOX readiness score calculation"""
        resp = self.client.get(f"{BASE}/sox/readiness-score", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "overall_score" in data
        assert "label" in data
        assert "label_color" in data
        assert "gap_to_ready" in data
        assert "priority_controls" in data
        assert "domain_scores" in data
        assert "estimated_completion_days" in data
        assert len(data["priority_controls"]) <= 5
        assert data["label"] in ["READY FOR AUDIT", "IN PROGRESS", "NOT READY"]
        assert data["label_color"] in ["green", "yellow", "red"]
        assert 0 <= data["overall_score"] <= 100

    def test_eight_compliance_standards(self):
        """Test that all 8 compliance standards including DLgs262 are present"""
        resp = self.client.get(f"{BASE}/compliance", headers=self.headers)
        assert resp.status_code == 200
        standards = resp.json()
        assert len(standards) == 8
        dlgs = next((s for s in standards if s["code"] == "DLgs262"), None)
        assert dlgs is not None, "DLgs262 standard not found"
        assert dlgs["requirements_total"] == 28
        assert dlgs["requirements_met"] == 13


class TestPolicyEngine:
    """Policy Conflict Engine endpoint tests"""

    _token = None
    _headers = None

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        if TestPolicyEngine._token is None:
            token = get_auth_token(self.client)
            TestPolicyEngine._token = token
            TestPolicyEngine._headers = {"Authorization": f"Bearer {token}"}
        self.headers = TestPolicyEngine._headers
        yield
        self.client.close()

    def test_get_conflicts(self):
        """Test conflict detection endpoint returns proper structure"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "conflicts" in data
        assert "summary" in data
        summary = data["summary"]
        assert "total" in summary
        assert "by_type" in summary
        assert "by_severity" in summary
        assert "agents_impacted" in summary
        assert "policies_impacted" in summary

    def test_conflict_has_guidance(self):
        """Test that conflicts have guidance and impact_description fields"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        assert resp.status_code == 200
        conflicts = resp.json()["conflicts"]
        assert len(conflicts) >= 1, "No conflicts detected to test guidance"
        for c in conflicts:
            assert c.get("guidance") is not None, f"Conflict {c['id']} missing guidance"
            assert c.get("impact_description") is not None, f"Conflict {c['id']} missing impact_description"
            assert len(c["guidance"]) > 10, f"Guidance too short for {c['id']}"
            assert len(c["impact_description"]) > 10, f"Impact too short for {c['id']}"

    def test_conflicts_find_gaps(self):
        """Test that conflict detection finds at least 1 gap (high/critical agent without policy)"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        gaps = [c for c in data["conflicts"] if c["conflict_type"] == "gap"]
        assert len(gaps) >= 1, f"Expected at least 1 gap conflict, found {len(gaps)}"

    def test_resolve_conflict_with_notes(self):
        """Test resolving a conflict with valid resolution_notes"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        conflicts = resp.json()["conflicts"]
        assert len(conflicts) >= 1, "No conflicts to resolve"
        conflict_id = conflicts[0]["id"]
        resolve_resp = self.client.post(
            f"{BASE}/policy-engine/conflicts/{conflict_id}/resolve",
            headers=self.headers,
            json={
                "resolved_by": "admin",
                "resolution_notes": "Reviewed both policies and decided to keep the blocking policy as primary enforcement. The auto-approve policy has been scoped down to non-flagged transactions only."
            }
        )
        assert resolve_resp.status_code == 200
        data = resolve_resp.json()
        assert data["status"] == "resolved"
        assert data["conflict_id"] == conflict_id

    def test_resolve_conflict_notes_too_short(self):
        """Test that resolution with notes < 10 chars returns 422"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        conflicts = resp.json()["conflicts"]
        assert len(conflicts) >= 1, "No conflicts to test"
        conflict_id = conflicts[0]["id"]
        resolve_resp = self.client.post(
            f"{BASE}/policy-engine/conflicts/{conflict_id}/resolve",
            headers=self.headers,
            json={
                "resolved_by": "admin",
                "resolution_notes": "short"
            }
        )
        assert resolve_resp.status_code == 422, f"Expected 422 but got {resolve_resp.status_code}"

    def test_guidance_endpoint(self):
        """Test GET /api/policy-engine/conflicts/{id}/guidance returns full guidance"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        conflicts = resp.json()["conflicts"]
        assert len(conflicts) >= 1, "No conflicts to get guidance for"
        conflict_id = conflicts[0]["id"]
        guidance_resp = self.client.get(
            f"{BASE}/policy-engine/conflicts/{conflict_id}/guidance",
            headers=self.headers,
        )
        assert guidance_resp.status_code == 200
        data = guidance_resp.json()
        assert data["id"] == conflict_id
        assert "guidance" in data
        assert "impact_description" in data
        assert "conflict_type" in data
        assert "severity" in data
        assert "policy_names" in data

    def test_resolve_creates_audit_log(self):
        """Test that resolving a conflict creates an audit log entry"""
        # Get a conflict
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        conflicts = resp.json()["conflicts"]
        assert len(conflicts) >= 1
        conflict_id = conflicts[-1]["id"]  # Use last conflict to avoid overlap with previous resolve tests
        notes = "Audit log test: consolidated overlapping policies into single comprehensive policy per compliance review."
        
        # Resolve it
        self.client.post(
            f"{BASE}/policy-engine/conflicts/{conflict_id}/resolve",
            headers=self.headers,
            json={"resolved_by": "admin", "resolution_notes": notes}
        )
        
        # Check audit log
        audit_resp = self.client.get(f"{BASE}/audit", headers=self.headers)
        assert audit_resp.status_code == 200
        audit_data = audit_resp.json()
        logs = audit_data.get("logs", [])
        resolved_logs = [l for l in logs if l.get("action") == "POLICY_CONFLICT_RESOLVED"]
        assert len(resolved_logs) >= 1, "No POLICY_CONFLICT_RESOLVED audit log found"

    def test_resolve_conflict(self):
        """Test resolving a detected conflict (legacy compat)"""
        resp = self.client.get(f"{BASE}/policy-engine/conflicts", headers=self.headers)
        conflicts = resp.json()["conflicts"]
        if not conflicts:
            return
        conflict_id = conflicts[0]["id"]
        resolve_resp = self.client.post(
            f"{BASE}/policy-engine/conflicts/{conflict_id}/resolve",
            headers=self.headers,
            json={"resolved_by": "admin", "resolution_notes": "Test resolution for legacy compatibility check"}
        )
        assert resolve_resp.status_code == 200
        assert resolve_resp.json()["status"] == "resolved"

    def test_scan_history(self):
        """Test scan history endpoint"""
        resp = self.client.get(f"{BASE}/policy-engine/scan-history", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 1  # at least one scan from previous tests


# ─── COMPLIANCE INTELLIGENCE ENGINE TESTS ────────────────────────────────────

class TestScoreEngine:
    """Compliance Intelligence Engine endpoint tests"""

    _token = None
    _headers = None

    @pytest.fixture(autouse=True)
    def setup(self):
        self.client = httpx.Client(timeout=30)
        if TestScoreEngine._token is None:
            token = get_auth_token(self.client)
            TestScoreEngine._token = token
            TestScoreEngine._headers = {"Authorization": f"Bearer {token}"}
        self.headers = TestScoreEngine._headers
        yield
        self.client.close()

    def test_score_overview(self):
        """Test overall governance score endpoint"""
        resp = self.client.get(f"{BASE}/score/overview", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "final_score" in data
        assert 0 <= data["final_score"] <= 100
        assert data["score_band"] in ("excellent", "strong", "warning", "critical")
        assert "explanation" in data
        assert "top_risks" in data
        assert "priority_remediations" in data
        assert "last_calculated_at" in data

    def test_score_overview_explainability(self):
        """Test that overview includes full explainability payload"""
        resp = self.client.get(f"{BASE}/score/overview", headers=self.headers)
        data = resp.json()
        explanation = data["explanation"]
        assert "explanation_summary" in explanation
        assert "why_this_score" in explanation
        assert "strongest_positive_factor" in explanation
        assert "strongest_negative_factor" in explanation
        assert "methodology_note" in explanation
        assert "score_factors" in explanation
        assert len(explanation["explanation_summary"]) > 20

    def test_score_agents(self):
        """Test agent scores endpoint returns all agents with scores"""
        resp = self.client.get(f"{BASE}/score/agents", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "agents" in data
        assert data["count"] >= 10  # we have 14 agents in seed
        for agent in data["agents"]:
            assert "agent_id" in agent
            assert "final_score" in agent
            assert 0 <= agent["final_score"] <= 100
            assert "score_band" in agent
            assert "score_breakdown" in agent
            assert "positive_drivers" in agent
            assert "negative_drivers" in agent
            assert "recommended_actions" in agent

    def test_score_agent_single(self):
        """Test single agent score endpoint"""
        # First get an agent id
        agents_resp = self.client.get(f"{BASE}/score/agents", headers=self.headers)
        agents = agents_resp.json()["agents"]
        assert len(agents) > 0
        agent_id = agents[0]["agent_id"]
        resp = self.client.get(f"{BASE}/score/agents/{agent_id}", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["agent_id"] == agent_id
        assert "score_breakdown" in data

    def test_score_agent_not_found(self):
        """Test 404 for non-existent agent"""
        resp = self.client.get(f"{BASE}/score/agents/nonexistent", headers=self.headers)
        assert resp.status_code == 404

    def test_score_standards(self):
        """Test standard scores endpoint returns all 8 standards"""
        resp = self.client.get(f"{BASE}/score/standards", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 8
        for std in data["standards"]:
            assert "code" in std
            assert "final_score" in std
            assert 0 <= std["final_score"] <= 100
            assert "score_breakdown" in std

    def test_score_history(self):
        """Test score history endpoint"""
        resp = self.client.get(f"{BASE}/score/history", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "snapshots" in data
        assert data["count"] >= 1  # at least one from overview call

    def test_score_insights(self):
        """Test insights endpoint returns structured insights"""
        resp = self.client.get(f"{BASE}/score/insights", headers=self.headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "overall_score" in data
        assert "overall_band" in data
        assert "insights" in data
        assert "top_remediations" in data
        assert "top_risks" in data
        assert "explanation" in data
        for insight in data["insights"]:
            assert "type" in insight
            assert "title" in insight
            assert "action" in insight

    def test_score_conflict_integration(self):
        """Test that policy conflicts impact agent scores"""
        resp = self.client.get(f"{BASE}/score/agents", headers=self.headers)
        agents = resp.json()["agents"]
        # Find agents with conflict penalty
        agents_with_penalty = [a for a in agents if a["score_breakdown"]["conflict_penalty"] < 0]
        assert len(agents_with_penalty) >= 1, "Expected at least 1 agent with conflict penalty"

    def test_score_bands_distribution(self):
        """Test that scoring produces a realistic distribution"""
        resp = self.client.get(f"{BASE}/score/agents", headers=self.headers)
        agents = resp.json()["agents"]
        bands = {}
        for a in agents:
            bands[a["score_band"]] = bands.get(a["score_band"], 0) + 1
        # Should have at least 2 different bands for a realistic distribution
        assert len(bands) >= 2, f"Expected diverse scores, got only: {bands}"

    def test_score_remediations_have_impact(self):
        """Test that remediations are ranked with impact"""
        resp = self.client.get(f"{BASE}/score/overview", headers=self.headers)
        data = resp.json()
        remediations = data.get("priority_remediations", [])
        assert len(remediations) >= 1, "Expected at least 1 remediation"
        for r in remediations:
            assert "action" in r
            assert "impact" in r
            assert r["impact"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])


class TestComplianceSelfAssessment:
    """DPO/admin update the self-declared status of a standard; others cannot."""

    def test_update_rules(self):
        with httpx.Client(timeout=30) as client:
            dpo = _login(client, "demo-dpo")
            viewer = _login(client, "demo-viewer")
            client.cookies.clear()
            std = client.get(f"{BASE}/compliance", headers=dpo).json()[0]
            url = f"{BASE}/compliance/{std['id']}"
            assert client.put(url, json={"progress": 10}, headers=viewer).status_code == 403
            too_many = {"requirements_met": std["requirements_total"] + 1}
            assert client.put(url, json=too_many, headers=dpo).status_code == 422
            assert client.put(url, json={"status": "certified"}, headers=dpo).status_code == 422
            resp = client.put(url, json={"status": "not_assessed", "progress": 0, "requirements_met": 0}, headers=dpo)
            assert resp.status_code == 200
            assert resp.json()["status"] == "not_assessed"
            assert resp.json()["progress"] == 0
