"""Tenant isolation: two companies on the same instance, every endpoint."""
import httpx
import pytest

from tests.tenants import BASE, Company, body_text, open_database

pytestmark = pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")


@pytest.fixture(scope="module")
def companies():
    db = open_database()
    return Company(db, "alfa").login(), Company(db, "beta").login()


@pytest.fixture(params=["alfa->beta", "beta->alfa"])
def pair(request, companies):
    a, b = companies
    return (a, b) if request.param == "alfa->beta" else (b, a)


# Every endpoint that returns tenant data. {placeholders} get the OTHER company's ids.
READS = [
    "/agents", "/agents/{agent}", "/policies", "/audit?limit=200", "/audit/export/csv", "/audit/export/pdf",
    "/audit?search=CONFIDENTIAL", "/audit/export/csv?search=CONFIDENTIAL",
    "/compliance", "/compliance/export/pdf", "/dashboard/stats",
    "/policy-engine/conflicts", "/policy-engine/scan-history",
    "/score/overview", "/score/agents", "/score/agents/{agent}", "/score/standards", "/score/history",
    "/score/insights", "/sox/controls", "/sox/report", "/sox/report/pdf", "/sox/readiness-score",
    "/chat/history/{session}", "/auth/me",
]


@pytest.mark.parametrize("path", READS)
def test_reads_never_return_the_other_company(pair, path):
    me, other = pair
    resp = me.call("GET", path.format(**other.ids))
    assert resp.status_code in (200, 404), resp.text
    assert other.marker not in body_text(resp)


@pytest.mark.parametrize("path", ["/agents", "/policies", "/audit", "/audit/export/csv", "/audit/export/pdf",
                                  "/compliance", "/compliance/export/pdf", "/sox/controls", "/score/agents",
                                  "/score/history", "/policy-engine/scan-history"])
def test_own_data_is_still_visible(pair, path):
    me, _ = pair
    assert me.marker in body_text(me.call("GET", path)).replace("- ", "-")


def test_dashboard_counts_only_own_records(pair):
    me, _ = pair
    stats = me.call("GET", "/dashboard/stats").json()
    assert stats["agents"]["total"] == 1
    assert stats["policies"]["total"] == 1
    assert stats["audit"]["blocked"] == 1


def _doc(c, coll, key):
    return c.db[coll].find_one({"id": c.ids[key]}, {"_id": 0})


AGENT = {"name": "hijacked", "description": "x"}
WRITES = [
    ("PUT", "/agents/{agent}", AGENT, "agents", "agent"),
    ("DELETE", "/agents/{agent}", None, "agents", "agent"),
    ("PUT", "/policies/{policy}", AGENT, "policies", "policy"),
    ("DELETE", "/policies/{policy}", None, "policies", "policy"),
    ("PUT", "/compliance/{standard}", {"progress": 1}, "compliance_standards", "standard"),
    ("PATCH", "/sox/controls/{control}", {"evidence": "hijacked"}, "sox_controls", "control"),
]


@pytest.mark.parametrize("method,path,body,coll,key", WRITES, ids=[f"{w[0]} {w[1]}" for w in WRITES])
def test_writes_cannot_touch_the_other_company(companies, method, path, body, coll, key):
    for name in ("victim-one", "victim-two"):  # fresh victim: a successful attack must not affect other tests
        victim = Company(companies[0].db, name)
        before = _doc(victim, coll, key)
        resp = companies[0].call(method, path.format(**victim.ids), json=body)
        assert _doc(victim, coll, key) == before, "record of another company was changed"
        assert resp.status_code == 404


def test_conflicts_cannot_be_read_or_resolved_across_companies(pair):
    me, other = pair
    cid = other.conflict_id()
    assert me.call("GET", f"/policy-engine/conflicts/{cid}/guidance").status_code == 404
    resp = me.call("POST", f"/policy-engine/conflicts/{cid}/resolve",
                   json={"resolution_notes": "resolved from another company", "resolved_by": "x"})
    assert resp.status_code == 404
    assert other.call("GET", f"/policy-engine/conflicts/{cid}/guidance").json()["resolved"] is False


def test_policy_cannot_reference_an_agent_of_another_company(pair):
    me, other = pair
    resp = me.call("POST", "/policies", json={**AGENT, "agent_id": other.ids["agent"]})
    if resp.status_code == 200:
        me.db.policies.delete_one({"id": resp.json()["id"]})
    assert resp.status_code == 422


def test_ai_mode_is_per_company(pair):
    me, other = pair
    before = other.call("GET", "/settings/ai-mode").json()["sovereign_mode"]
    try:
        assert me.call("POST", "/settings/ai-mode", json={"sovereign_mode": not before}).status_code == 200
        assert other.call("GET", "/settings/ai-mode").json()["sovereign_mode"] == before
    finally:
        me.call("POST", "/settings/ai-mode", json={"sovereign_mode": before})


def test_new_users_always_join_the_admins_company(pair):
    me, other = pair
    name = f"{me.org_id}-newcomer"
    resp = me.call("POST", "/auth/register", json={
        "username": name, "email": f"{name}@example.com", "password": "a-long-enough-password",
        "role": "admin", "org_id": other.org_id, "platform_admin": True})
    assert resp.status_code == 200
    doc = me.db.users.find_one({"username": name})
    assert doc.get("org_id") == me.org_id
    assert not doc.get("platform_admin")


def test_user_without_company_is_locked_out(companies):
    a = companies[0]
    lonely = Company(a.db, "lonely")
    lonely.login()
    a.db.users.update_many({"org_id": lonely.org_id}, {"$unset": {"org_id": ""}})
    assert lonely.call("GET", "/agents").status_code == 403


def test_company_admin_cannot_manage_organizations(companies):
    a = companies[0]
    assert a.call("GET", "/organizations").status_code == 403
    assert a.call("POST", "/organizations", json={
        "name": "Rogue", "admin_username": "rogue-admin", "admin_email": "r@example.com",
        "admin_password": "a-long-enough-password"}).status_code == 403


def test_unauthenticated_reads_are_rejected():
    for path in READS:
        assert httpx.get(BASE + path.format(agent="x", session="x")).status_code == 401, path
