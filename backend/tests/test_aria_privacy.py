"""
ARIA against a local fake LLM provider: what leaves the platform, what the user
is told, and what happens when the provider fails.
"""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest

from services.prompt_privacy import redact
from tests.server import Backend
from tests.tenants import Company, open_database

pytestmark = pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")


class FakeProvider(BaseHTTPRequestHandler):
    seen, broken = [], set()

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        side = self.path.split("/")[1]
        FakeProvider.seen.append((side, body))
        ok = side not in FakeProvider.broken
        out = json.dumps({"id": "1", "object": "chat.completion", "created": 1, "model": body["model"], "choices": [
            {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": f"answer from {side}"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}} if ok else
            {"error": {"message": "bad key sk-LEAKEDLEAKEDLEAKED", "type": "invalid_request_error"}}).encode()
        self.send_response(200 if ok else 400)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def aria():
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{fake.server_port}"
    with Backend(os.environ["TEST_DB_URL"], log_name=".test_server_aria.log", OPENAI_API_KEY="test-openai",
                 OPENAI_BASE_URL=f"{url}/openai/v1", OPENAI_API_BASE=f"{url}/openai/v1", PUBLICAI_API_KEY="test-publicai",
                 LLM_SOVEREIGN_BASE_URL=f"{url}/publicai/v1", LLM_SOVEREIGN_MODEL="openai/apertus", LITELLM_LOCAL_MODEL_COST_MAP="True",
                 NO_PROXY="127.0.0.1", no_proxy="127.0.0.1") as server:
        yield server
    fake.shutdown()


@pytest.fixture
def user(aria):
    FakeProvider.seen.clear()
    FakeProvider.broken.clear()
    c = Company(aria.db, "aria")
    r = httpx.post(f"{aria.base}/api/auth/login", json={"username": c.user("admin"), "password": "tenant-test-password"})
    c.api = httpx.Client(base_url=f"{aria.base}/api", headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60)
    return c


def ask(c, text, session="s1"):
    return c.api.post("/chat", json={"message": text, "session_id": session})


SENSITIVE = ["mario.rossi@example.com", "RSSMRA80A01H501U", "IT60X0542811101000000123456", "+39 333 123 4567",
             "4111 1111 1111 1111", "sk-abcdefghijklmnop1234"]


def test_personal_data_and_secrets_do_not_leave_the_platform(user):
    r = ask(user, "Is this GDPR compliant? " + " ; ".join(SENSITIVE))
    assert r.status_code == 200 and r.json()["redactions"] == len(SENSITIVE)
    sent = json.dumps(FakeProvider.seen[-1][1])
    for value in SENSITIVE:
        assert value not in sent
    stored = json.dumps(list(user.db.chat_messages.find({"org_id": user.org_id}, {"_id": 0})))
    assert SENSITIVE[0] not in stored


def test_only_the_conversation_is_sent_never_platform_data(user):
    for i in range(5):
        assert ask(user, f"Question number {i}").status_code == 200
    messages = FakeProvider.seen[-1][1]["messages"]
    assert [m["role"] for m in messages] == ["system"] + ["user", "assistant"] * 3 + ["user"]
    assert messages[-1]["content"] == "Question number 4" and messages[1]["content"] == "Question number 1"
    assert user.marker not in json.dumps(messages)


def test_question_is_not_copied_to_audit_or_logs(user, aria):
    assert ask(user, "Very specific question about zebra-project").status_code == 200
    logs = user.api.get("/audit?action=aria_chat_query").json()["logs"]
    assert logs and "zebra" not in json.dumps(logs)
    assert "zebra" not in aria.log_path.read_text()


def test_answer_declares_provider_and_fallback(user):
    assert ask(user, "What is DORA?").json() | {"response": ""} == {
        "response": "", "session_id": "s1", "provider": "performance", "model": "openai/gpt-4o", "fallback": False, "redactions": 0}
    user.api.post("/settings/ai-mode", json={"sovereign_mode": True})
    ok = ask(user, "What is DORA?").json()
    assert (ok["provider"], ok["fallback"], ok["response"]) == ("sovereign", False, "answer from publicai")
    FakeProvider.broken.add("publicai")
    switched = ask(user, "What is DORA?").json()
    assert (switched["provider"], switched["fallback"], switched["response"]) == ("performance", True, "answer from openai")


def test_provider_failure_is_explicit_audited_and_leaks_nothing(user, aria):
    FakeProvider.broken.add("openai")
    r = ask(user, "What is DORA?")
    assert r.status_code == 503 and r.json() == {"detail": "ai_unavailable"}
    assert user.api.get("/audit?action=aria_chat_failed").json()["total"] == 1
    assert "sk-LEAKED" not in aria.log_path.read_text()


def test_without_keys_the_state_says_so():
    """The main test server has no LLM keys."""
    if os.environ.get("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY is set in this environment")
    c = Company(open_database(), "aria-off").login()
    assert c.call("GET", "/settings/ai-mode", role="viewer").json()["ai_available"] is False
    r = c.call("POST", "/chat", json={"message": "What is DORA?"})
    assert r.status_code == 503 and r.json() == {"detail": "ai_not_configured"}


@pytest.mark.parametrize("text", ["Regolamento UE 2016/679, art. 13", "D.Lgs. 262/2005 e SOX Section 404", "EU AI Act 2024/1689",
                                  "ISO 27001 e ISO 42001", "scadenza 31/12/2026, 1.250.000 euro"])
def test_regulatory_references_are_untouched(text):
    assert redact(text) == (text, 0)
