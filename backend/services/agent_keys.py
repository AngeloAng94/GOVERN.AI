"""
API keys of the agents.

Format: gai_<12 hex id>_<43 random characters>. The id is not secret and is what
UI, logs and audit show. Only the SHA-256 of the whole key is stored: the secret
part has 256 bits of entropy, so a plain hash cannot be reversed or guessed.
Keys are looked up on every request, without caches: revocation is immediate.
"""
import hashlib
import hmac
import re
import secrets
from typing import Optional

from database import db

KEY_PATTERN = re.compile(r"gai_([0-9a-f]{12})_[A-Za-z0-9_-]{43}")


def generate() -> tuple:
    """(key_id, plaintext key, hash)."""
    key_id = secrets.token_hex(6)
    key = f"gai_{key_id}_{secrets.token_urlsafe(32)}"
    return key_id, key, _hash(key)


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


async def authenticate(authorization: str) -> Optional[dict]:
    """The active key record for an ``Authorization: Bearer gai_...`` header."""
    if not authorization.startswith("Bearer "):
        return None
    match = KEY_PATTERN.fullmatch(authorization[7:])
    if not match:
        return None
    record = await db.agent_api_keys.find_one({"id": match.group(1)}, {"_id": 0})
    if not record or not hmac.compare_digest(record["key_hash"], _hash(authorization[7:])):
        return None
    return record if record.get("revoked_at") is None and record.get("org_id") else None
