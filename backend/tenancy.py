"""
Tenant isolation.

Every record belongs to one organization (``org_id``). Routes never touch the
raw database: they receive a ``TenantDB`` bound to the caller's organization,
which adds ``org_id`` to every filter and every insert. A query that forgets
the tenant is therefore not possible from a route, and unknown collections or
operations raise instead of silently reading everything.
"""
from typing import Optional

from database import db

DEFAULT_ORG_ID = "default"

# Collections with a tenant. The value tells whether records can be changed:
# the audit trail is append-only from the application's point of view.
TENANT_COLLECTIONS = {
    "agents": True,
    "policies": True,
    "audit_logs": False,
    "compliance_standards": True,
    "sox_controls": True,
    "chat_messages": False,
    "conflict_scans": False,
    "resolved_conflicts": True,
    "score_history": False,
    "agent_api_keys": True,
    "agent_events": False,
}


class TenantCollection:
    """The few operations the application needs, always scoped to one tenant."""

    def __init__(self, name: str, org_id: str):
        self._coll, self._org_id, self._mutable = db[name], org_id, TENANT_COLLECTIONS[name]

    def _scope(self, query: Optional[dict]) -> dict:
        # $and: a filter that already mentions org_id can only narrow, never widen.
        return {"$and": [{"org_id": self._org_id}, query or {}]}

    @staticmethod
    def _projection(projection: Optional[dict]) -> dict:
        fields = {"_id": 0, **(projection or {})}
        if not any(v for v in fields.values()):
            fields["org_id"] = 0
        return fields

    def _require_mutable(self):
        if not self._mutable:
            raise PermissionError("append-only collection")

    def find(self, query=None, projection=None):
        return self._coll.find(self._scope(query), self._projection(projection))

    async def find_one(self, query=None, projection=None):
        return await self._coll.find_one(self._scope(query), self._projection(projection))

    async def count_documents(self, query=None):
        return await self._coll.count_documents(self._scope(query))

    async def insert_one(self, doc: dict):
        return await self._coll.insert_one({**doc, "org_id": self._org_id})

    async def update_one(self, query: dict, values: dict, upsert: bool = False):
        self._require_mutable()
        return await self._coll.update_one(
            {**query, "org_id": self._org_id},
            {"$set": {k: v for k, v in values.items() if k != "org_id"}}, upsert=upsert)

    async def update_many(self, query: dict, values: dict):
        self._require_mutable()
        return await self._coll.update_many(
            {**query, "org_id": self._org_id}, {"$set": {k: v for k, v in values.items() if k != "org_id"}})

    async def delete_one(self, query: dict):
        self._require_mutable()
        return await self._coll.delete_one({**query, "org_id": self._org_id})


class TenantDB:
    def __init__(self, org_id: str):
        if not org_id or not isinstance(org_id, str):
            raise PermissionError("missing organization")
        self.org_id = org_id

    def __getattr__(self, name: str) -> TenantCollection:
        if name not in TENANT_COLLECTIONS:
            raise AttributeError(f"{name!r} is not a tenant collection")
        return TenantCollection(name, self.org_id)
