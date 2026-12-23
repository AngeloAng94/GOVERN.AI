"""Upgrading an instance that already holds data from before organizations existed."""
import os
import secrets
import uuid

import httpx
import pymongo
import pytest

from tests.server import Backend
from tests.tenants import Company, open_database

pytestmark = pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")
PASSWORD = "platform-password-1"


def test_existing_data_is_kept_and_a_second_company_can_be_added():
    url, name = os.environ["TEST_DB_URL"], f"governai_test_{secrets.token_hex(4)}"
    old = pymongo.MongoClient(url)[name]
    legacy = Company(old, "legacy")
    for coll in old.list_collection_names():  # exactly what the previous version stored
        old[coll].update_many({}, {"$unset": {"org_id": ""}})
    old.organizations.drop()
    old.compliance_standards.create_index("code", unique=True)

    server = Backend(url, db_name=name, log_name=".test_server_migration.log", ADMIN_USERNAME="root-admin", ADMIN_PASSWORD=PASSWORD)
    with server:
        def login(user, pw):
            r = httpx.post(f"{server.base}/api/auth/login", json={"username": user, "password": pw})
            assert r.status_code == 200, r.text
            return httpx.Client(base_url=f"{server.base}/api", headers={"Authorization": f"Bearer {r.json()['token']}"}), r.json()["user"]

        api, me = login(legacy.user("admin"), "tenant-test-password")
        assert me["organization"]["id"] == "default" and me["platform_admin"] is False
        assert [a["id"] for a in api.get("/agents").json()] == [legacy.ids["agent"]]
        assert legacy.marker in api.get("/audit").text
        assert api.get("/organizations").status_code == 403

        root, me = login("root-admin", PASSWORD)
        assert me["platform_admin"] is True
        new = {"name": "Second Company", "admin_username": "second-admin", "admin_email": "a@second.example", "admin_password": "second-password-1"}
        created = root.post("/organizations", json=new)
        assert created.status_code == 201, created.text
        assert root.post("/organizations", json=new).status_code == 409
        assert len(root.get("/organizations").json()) == 2

        second, me = login("second-admin", "second-password-1")
        assert me["organization"]["name"] == "Second Company" and me["platform_admin"] is False
        assert second.get("/agents").json() == []
        assert {s["status"] for s in second.get("/compliance").json()} == {"not_assessed"} and len(second.get("/compliance").json()) == 8
        assert second.get("/sox/controls").json()["total"] == 20
        assert legacy.marker not in second.get("/audit").text
        second.post("/agents", json={"name": f"n-{uuid.uuid4().hex}", "description": "x"})
        assert len(api.get("/agents").json()) == 1

        # Restarting must change nothing.
        before = {c: server.db[c].count_documents({}) for c in ("users", "organizations", "compliance_standards", "sox_controls")}
        server.proc.terminate(); server.proc.wait(10); server.start()
        assert before == {c: server.db[c].count_documents({}) for c in before}
