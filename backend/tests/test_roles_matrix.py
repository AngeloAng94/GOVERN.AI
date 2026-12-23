"""
Role matrix for EVERY route of the API, taken from the OpenAPI schema: adding an
endpoint without declaring its minimum role here fails the suite.
"""
import httpx
import pytest

from tests.tenants import BASE, ROLES, Company, open_database

pytestmark = pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")

LEVEL = {"viewer": 1, "auditor": 2, "dpo": 3, "admin": 4}
PUBLIC, KEY, PLATFORM = "public", "agent-key", "platform"
MATRIX = {
    ("GET", "/api/"): PUBLIC, ("GET", "/health"): PUBLIC, ("GET", "/api/health"): PUBLIC, ("GET", "/api/meta"): PUBLIC,
    ("POST", "/api/auth/login"): PUBLIC, ("POST", "/api/auth/logout"): PUBLIC,
    ("GET", "/api/auth/me"): "viewer", ("POST", "/api/auth/register"): "admin",
    ("GET", "/api/agents"): "viewer", ("GET", "/api/agents/{agent_id}"): "viewer",
    ("POST", "/api/agents"): "dpo", ("PUT", "/api/agents/{agent_id}"): "dpo", ("DELETE", "/api/agents/{agent_id}"): "admin",
    ("GET", "/api/policies"): "viewer", ("POST", "/api/policies"): "dpo",
    ("PUT", "/api/policies/{policy_id}"): "dpo", ("DELETE", "/api/policies/{policy_id}"): "admin",
    ("GET", "/api/audit"): "viewer", ("GET", "/api/audit/export/csv"): "auditor", ("GET", "/api/audit/export/pdf"): "auditor",
    ("GET", "/api/compliance"): "viewer", ("GET", "/api/compliance/export/pdf"): "auditor",
    ("PUT", "/api/compliance/{standard_id}"): "dpo", ("GET", "/api/dashboard/stats"): "viewer",
    ("POST", "/api/chat"): "viewer", ("GET", "/api/chat/history/{session_id}"): "viewer",
    ("GET", "/api/sox/controls"): "viewer", ("PATCH", "/api/sox/controls/{control_id}"): "auditor",
    ("GET", "/api/sox/readiness-score"): "viewer", ("GET", "/api/sox/report"): "viewer", ("GET", "/api/sox/report/pdf"): "dpo",
    ("GET", "/api/policy-engine/conflicts"): "auditor", ("GET", "/api/policy-engine/scan-history"): "viewer",
    ("GET", "/api/policy-engine/conflicts/{conflict_id}/guidance"): "viewer",
    ("POST", "/api/policy-engine/conflicts/{conflict_id}/resolve"): "dpo",
    ("GET", "/api/score/overview"): "viewer", ("GET", "/api/score/agents"): "viewer",
    ("GET", "/api/score/agents/{agent_id}"): "viewer", ("GET", "/api/score/standards"): "viewer",
    ("GET", "/api/score/history"): "viewer", ("GET", "/api/score/insights"): "viewer",
    ("GET", "/api/settings/ai-mode"): "viewer", ("POST", "/api/settings/ai-mode"): "admin",
    ("GET", "/api/organizations"): PLATFORM, ("POST", "/api/organizations"): PLATFORM,
    ("GET", "/api/ingest/status"): "viewer", ("POST", "/api/ingest/v1/events"): KEY,
    ("GET", "/api/ingest/keys"): "admin", ("POST", "/api/ingest/keys"): "admin", ("DELETE", "/api/ingest/keys/{key_id}"): "admin",
    ("GET", "/api/agent-events"): "viewer", ("GET", "/api/agent-events/verify"): "auditor",
}


@pytest.fixture(scope="module")
def company():
    return Company(open_database(), "roles").login()


def _routes():
    spec = httpx.get(f"{BASE}/openapi.json").json()
    return {(m.upper(), p) for p, ops in spec["paths"].items() for m in ops}


def test_every_route_declares_its_minimum_role():
    assert _routes() == set(MATRIX)


def _url(path):
    return path.removeprefix("/api").replace("{", "").replace("}", "")


GUARDED = [(m, p, r) for (m, p), r in MATRIX.items() if r != PUBLIC]


@pytest.mark.parametrize("method,path,role", GUARDED, ids=[f"{m} {p}" for m, p, _ in GUARDED])
def test_roles_below_the_minimum_are_refused(company, method, path, role):
    url = _url(path)
    assert httpx.request(method, BASE + url).status_code == 401
    for r in ROLES:
        if role in LEVEL and LEVEL[r] >= LEVEL[role]:
            continue
        expected = 401 if role == KEY else 403  # user sessions are not agent keys
        assert company.call(method, url, role=r).status_code == expected, r


def test_actor_in_the_audit_trail_is_the_session_user_not_the_request_body(company):
    cid = company.conflict_id()
    resp = company.call("POST", f"/policy-engine/conflicts/{cid}/resolve", role="dpo",
                        json={"resolution_notes": "documented decision", "resolved_by": "someone-else"})
    assert resp.status_code == 200
    logs = company.call("GET", "/audit?action=POLICY_CONFLICT_RESOLVED").json()["logs"]
    mine = [x for x in logs if x["details"] == "documented decision"]
    assert mine and all(x["user"] == company.user("dpo") for x in mine)


def test_role_change_takes_effect_on_the_existing_session(company):
    c = Company(company.db, "demoted").login()
    c.db.users.update_one({"username": c.user("admin")}, {"$set": {"role": "viewer"}})
    assert c.call("DELETE", f"/agents/{c.ids['agent']}").status_code == 403
