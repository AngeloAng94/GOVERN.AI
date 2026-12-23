"""
Append-only ledger of agent events: who, when, what.

Each event of an organization gets a consecutive number and an HMAC computed
over its content and the HMAC of the previous event. Changing, removing or
reordering a stored event breaks the chain, and verify() reports where; the
stored head detects a truncated tail.

This is tamper evidence, not magic: somebody holding BOTH write access to the
database and AUDIT_CHAIN_KEY could rebuild the chain. The key lives only in the
backend environment. No code path updates or deletes ledger records.
"""
import hashlib
import hmac
import json
from typing import List

import pymongo
from pymongo.errors import BulkWriteError

import config
from database import db

GENESIS = "0" * 64
_SIGNED = ("org_id", "seq", "prev_hash", "event_id", "agent_id", "agent_name", "key_id", "received_at",
           "occurred_at", "actor", "action", "resource", "outcome", "risk_level", "details", "metadata")


def _digest(doc: dict) -> str:
    payload = json.dumps({k: doc[k] for k in _SIGNED}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hmac.new(config.AUDIT_CHAIN_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


async def append(org_id: str, agent_id: str, events: List[dict]) -> dict:
    """Append events in order. Events already stored (same agent + event_id) are skipped."""
    accepted, duplicates, pending = 0, 0, events
    for _ in range(50):  # each round is lost only if another writer made progress
        known = {d["event_id"] async for d in db.agent_events.find(
            {"org_id": org_id, "agent_id": agent_id, "event_id": {"$in": [e["event_id"] for e in pending]}},
            {"event_id": 1})}
        duplicates += len(known)
        pending = [e for e in pending if e["event_id"] not in known]
        if not pending:
            return {"accepted": accepted, "duplicates": duplicates}
        last = await db.agent_events.find_one({"org_id": org_id}, sort=[("seq", pymongo.DESCENDING)])
        seq, prev = (last["seq"], last["hash"]) if last else (0, GENESIS)
        docs = []
        for e in pending:
            seq += 1
            doc = {**e, "org_id": org_id, "agent_id": agent_id, "seq": seq, "prev_hash": prev}
            prev = doc["hash"] = _digest(doc)
            docs.append(doc)
        try:
            await db.agent_events.insert_many(docs, ordered=True)
            stored = len(docs)
        except BulkWriteError as exc:
            if any(err.get("code") != 11000 for err in exc.details.get("writeErrors", [])):
                raise
            stored = exc.details.get("nInserted", 0)  # another writer took the next number: retry the rest
        if stored:
            accepted += stored
            await db.ledger_heads.update_one(
                {"org_id": org_id}, {"$max": {"seq": docs[stored - 1]["seq"]}}, upsert=True)
        pending = pending[stored:]
        if not pending:
            return {"accepted": accepted, "duplicates": duplicates}
    raise RuntimeError("ledger busy")


async def verify(org_id: str) -> dict:
    """Recompute the whole chain of one organization."""
    expected, prev = 1, GENESIS
    async for doc in db.agent_events.find({"org_id": org_id}).sort("seq", 1):
        if doc["seq"] != expected or doc["prev_hash"] != prev or not hmac.compare_digest(doc["hash"], _digest(doc)):
            return {"valid": False, "checked": expected - 1, "broken_at": expected}
        expected, prev = expected + 1, doc["hash"]
    head = await db.ledger_heads.find_one({"org_id": org_id}) or {"seq": 0}
    if head["seq"] > expected - 1:
        return {"valid": False, "checked": expected - 1, "broken_at": expected}
    return {"valid": True, "checked": expected - 1, "broken_at": None}
