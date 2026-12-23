"""Agent event ingestion: keys, contract, immutability, limits."""
import json
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from tests.server import Backend
from tests.tenants import BASE, Company, open_database, utcnow

pytestmark = pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")
URL = f"{BASE}/ingest/v1/events"


@pytest.fixture(scope="module")
def company():
    return Company(open_database(), "ingest").login()


@pytest.fixture
def key(company):
    """A fresh key on a fresh agent (each key has its own rate limit)."""
    agent = company.call("POST", "/agents", role="dpo", json={"name": f"agent-{uuid.uuid4().hex[:6]}", "description": "x"}).json()
    r = httpx.post(f"{BASE}/ingest/keys", headers=_admin(company), json={"agent_id": agent["id"], "name": "ci"})
    assert r.status_code == 201, r.text
    return r.json()


def _admin(company):
    """A different administrator each time, so key creation limits do not interfere between tests."""
    c = company.__class__.__new__(company.__class__)
    c.db, c.org_id, name = company.db, company.org_id, f"adm-{uuid.uuid4().hex[:8]}"
    src = company.db.users.find_one({"username": company.user("admin")}, {"_id": 0})
    company.db.users.insert_one({**src, "id": name, "username": name, "email": f"{name}@example.com"})
    r = httpx.post(f"{BASE}/auth/login", json={"username": name, "password": "tenant-test-password"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def event(**kw):
    return {"event_id": uuid.uuid4().hex, "occurred_at": utcnow(), "action": "document.read", "outcome": "allowed", **kw}


def send(key, *events, **kw):
    return httpx.post(URL, headers={"Authorization": f"Bearer {key['key']}"}, json={"events": list(events)}, timeout=30, **kw)


# ── Contract ─────────────────────────────────────────────────────────
def test_event_is_recorded_with_who_when_what(company, key):
    e = event(actor="mario.rossi", resource="contracts/42", risk_level="high", details="read", metadata={"pages": 3, "ok": True})
    r = send(key, e)
    assert r.status_code == 202 and r.json() == {"accepted": 1, "duplicates": 0}
    got = company.call("GET", f"/agent-events?agent_id={key['agent_id']}", role="viewer").json()["events"][0]
    assert (got["agent_id"], got["key_id"], got["actor"]) == (key["agent_id"], key["id"], "mario.rossi")
    assert got["action"] == "document.read" and got["metadata"] == {"pages": 3, "ok": True}
    assert got["received_at"] and got["occurred_at"].endswith("+00:00")
    assert "org_id" not in got


def test_documented_example_works(key):
    doc = (Path(__file__).resolve().parents[2] / "docs" / "agent-events-api.md").read_text()
    example = json.loads(doc[doc.index('{\n  "events"'):].split("\n```")[0])
    example["events"][0]["occurred_at"] = utcnow()
    assert send(key, *example["events"]).json() == {"accepted": 1, "duplicates": 0}


def test_repeated_event_id_is_stored_once(key):
    e = event()
    assert send(key, e).json() == {"accepted": 1, "duplicates": 0}
    assert send(key, e, event()).json() == {"accepted": 1, "duplicates": 1}


BAD = {
    "unknown field": {"foo": 1},
    "agent chosen by client": {"agent_id": "someone-else"},
    "organization chosen by client": {"org_id": "someone-else"},
    "coerced type": {"details": 5},
    "naive date": {"occurred_at": "2026-12-23T10:00:00"},
    "future date": {"occurred_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()},
    "old date": {"occurred_at": (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()},
    "bad outcome": {"outcome": "maybe"},
    "bad action": {"action": "Delete Everything!"},
    "short id": {"event_id": "x"},
    "nested metadata": {"metadata": {"a": {"b": 1}}},
    "too much metadata": {"metadata": {f"k{i}": 1 for i in range(21)}},
    "huge number": {"metadata": {"n": 2**70}},
    "long details": {"details": "x" * 1001},
    "control characters": {"details": "a\x00b"},
    "api key in text": {"details": "gai_0123456789ab_" + "A" * 43},
}


@pytest.mark.parametrize("change", BAD.values(), ids=BAD.keys())
def test_invalid_events_are_rejected_as_a_whole(company, key, change):
    r = send(key, event(), event(**change))
    assert r.status_code == 422, r.text
    assert company.db.agent_events.count_documents({"key_id": key["id"]}) == 0
    assert "A" * 43 not in r.text


def test_batch_and_body_limits(key):
    assert send(key).status_code == 422
    assert send(key, *[event() for _ in range(101)]).status_code == 422
    assert send(key, *[event() for _ in range(100)]).json()["accepted"] == 100
    big = httpx.post(URL, headers={"Authorization": f"Bearer {key['key']}"}, content=b"x" * (256 * 1024 + 1))
    assert big.status_code == 413
    assert httpx.post(URL, headers={"Authorization": f"Bearer {key['key']}"}, content=b"{not json").status_code == 422


# ── Keys ─────────────────────────────────────────────────────────────
def test_key_is_stored_as_hash_and_shown_once(company, key):
    secret = key["key"].rsplit("_", 1)[1] if key["key"].count("_") == 2 else key["key"][17:]
    send(key, event())
    listed = company.call("GET", "/ingest/keys").text
    assert key["id"] in listed and secret not in listed and "key_hash" not in listed
    stored = "".join(json.dumps(d, default=str) for name in company.db.list_collection_names() for d in company.db[name].find())
    assert secret not in stored
    assert secret not in Path(os.environ["TEST_SERVER_LOG"]).read_text()


def test_revocation_is_immediate_and_audited(company, key):
    assert send(key, event()).status_code == 202
    assert company.call("DELETE", f"/ingest/keys/{key['id']}").json()["revoked_by"] == company.user("admin")
    assert send(key, event()).status_code == 401
    actions = [x["action"] for x in company.call("GET", f"/audit?search={key['id']}").json()["logs"]]
    assert actions == ["agent_key_revoked", "agent_key_created"]


def test_deleting_the_agent_revokes_its_keys(company, key):
    assert company.call("DELETE", f"/agents/{key['agent_id']}").status_code == 200
    assert send(key, event()).status_code == 401


def test_sessions_and_agent_keys_are_not_interchangeable(company, key):
    assert httpx.post(URL, headers=company.headers["admin"], json={"events": [event()]}).status_code == 401
    for path in ("/agents", "/ingest/keys", "/agent-events"):
        assert httpx.get(BASE + path, headers={"Authorization": f"Bearer {key['key']}"}).status_code == 401
    wrong = key["key"][:-1] + ("A" if key["key"][-1] != "A" else "B")
    assert send({"key": wrong}, event()).status_code == 401


# ── Tenants ──────────────────────────────────────────────────────────
def test_events_and_keys_are_isolated_between_companies(company, key):
    other = Company(company.db, "ingest-other").login()
    send(key, event(details=company.marker))
    assert other.call("GET", "/agent-events").json() == {"events": []}
    assert other.call("GET", f"/agent-events?agent_id={key['agent_id']}").json() == {"events": []}
    assert other.call("GET", "/ingest/keys").json() == []
    assert other.call("DELETE", f"/ingest/keys/{key['id']}").status_code == 404
    assert other.call("POST", "/ingest/keys", json={"agent_id": key["agent_id"], "name": "x"}).status_code == 404
    assert send(key, event()).status_code == 202  # still active


# ── Ledger ───────────────────────────────────────────────────────────
def _ledger(name):
    c = Company(open_database(), name).login()
    k = httpx.post(f"{BASE}/ingest/keys", headers=c.headers["admin"], json={"agent_id": c.ids["agent"], "name": "k"}).json()
    return c, k


def test_concurrent_writers_keep_one_valid_chain():
    c, k = _ledger("concurrent")
    with ThreadPoolExecutor(8) as pool:
        codes = [r.status_code for r in pool.map(lambda _: send(k, *[event() for _ in range(7)]), range(24))]
    assert codes == [202] * 24
    assert c.call("GET", "/agent-events/verify").json() == {"valid": True, "checked": 168, "broken_at": None}


@pytest.mark.parametrize("tamper,broken_at", [
    (lambda db, q: db.update_one({**q, "seq": 3}, {"$set": {"outcome": "blocked"}}), 3),
    (lambda db, q: db.update_one({**q, "seq": 2}, {"$set": {"received_at": "2020-01-01T00:00:00+00:00"}}), 2),
    (lambda db, q: db.delete_one({**q, "seq": 4}), 4),
    (lambda db, q: db.delete_one({**q, "seq": 5}), 5),
], ids=["what", "when", "middle removed", "tail removed"])
def test_tampering_in_the_database_is_detected(tamper, broken_at):
    c, k = _ledger("tamper")
    send(k, *[event() for _ in range(5)])
    assert c.call("GET", "/agent-events/verify").json()["valid"] is True
    tamper(c.db.agent_events, {"org_id": c.org_id})
    assert c.call("GET", "/agent-events/verify", role="auditor").json() == {
        "valid": False, "checked": broken_at - 1, "broken_at": broken_at}


def test_no_route_can_change_or_delete_events():
    spec = httpx.get(f"{BASE}/openapi.json").json()["paths"]
    assert {p: sorted(ops) for p, ops in spec.items() if "agent-events" in p} == {
        "/api/agent-events": ["get"], "/api/agent-events/verify": ["get"]}


def test_events_do_not_move_the_score():
    c, k = _ledger("score")
    before = c.call("GET", f"/score/agents/{c.ids['agent']}").json()["final_score"]
    send(k, *[event(outcome="allowed") for _ in range(50)])
    assert c.call("GET", f"/score/agents/{c.ids['agent']}").json()["final_score"] == before


# ── Limits ───────────────────────────────────────────────────────────
def test_rate_limit_is_per_key(company, key):
    codes = [send(key, event()).status_code for _ in range(61)]
    assert codes == [202] * 60 + [429]
    other = httpx.post(f"{BASE}/ingest/keys", headers=_admin(company), json={"agent_id": key["agent_id"], "name": "b"}).json()
    assert send(other, event()).status_code == 202


def test_guessing_keys_is_limited_by_address(key):
    ip = {"X-Forwarded-For": "203.0.113.7"}
    bad = {"Authorization": "Bearer gai_0123456789ab_" + "x" * 43, **ip}
    codes = [httpx.post(URL, headers=bad, json={}).status_code for _ in range(21)]
    assert codes == [401] * 20 + [429]
    assert send(key, event()).status_code == 202  # other addresses unaffected


def test_disabled_by_default():
    with Backend(os.environ["TEST_DB_URL"], log_name=".test_server_off.log") as off:
        c = Company(off.db, "off")
        r = httpx.post(f"{off.base}/api/auth/login", json={"username": c.user("admin"), "password": "tenant-test-password"})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        assert httpx.get(f"{off.base}/api/ingest/status", headers=h).json() == {"enabled": False}
        assert httpx.post(f"{off.base}/api/ingest/v1/events", json={}).status_code == 503
        assert httpx.post(f"{off.base}/api/ingest/keys", headers=h, json={"agent_id": c.ids["agent"], "name": "x"}).status_code == 503
