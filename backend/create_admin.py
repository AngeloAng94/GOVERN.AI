"""
Create (or reset the password of) an administrator account.

Usage, from backend/ with MONGO_URL / DB_NAME / SECRET_KEY in the environment
or in backend/.env:

    python create_admin.py --username admin --email admin@example.com

The password is read interactively (never from the command line, so it does
not end up in shell history). For non-interactive use set ADMIN_PASSWORD in the
environment instead. Use --reset to change the password of an existing user.
"""
import argparse
import asyncio
import getpass
import os
import sys
import uuid
from datetime import datetime, timezone

import bcrypt

import config


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--username", default=config.ADMIN_USERNAME)
    parser.add_argument("--email", default=config.ADMIN_EMAIL)
    parser.add_argument("--full-name", default="Administrator")
    parser.add_argument("--org", default="default", help="organization id (default: the instance's first organization)")
    parser.add_argument("--reset", action="store_true", help="reset the password if the user exists")
    args = parser.parse_args()

    password = os.environ.get("ADMIN_PASSWORD", "")
    if not password:
        password = getpass.getpass("New admin password: ")
        if password != getpass.getpass("Repeat password: "):
            print("Passwords do not match", file=sys.stderr)
            return 1
    if len(password) < config.MIN_PASSWORD_LENGTH or len(password.encode()) > 72:
        print(f"Password must be {config.MIN_PASSWORD_LENGTH}-72 characters", file=sys.stderr)
        return 1

    from database import db, client  # imported late: needs MONGO_URL
    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    try:
        existing = await db.users.find_one({"username": args.username})
        if existing:
            if not args.reset:
                print(f"User '{args.username}' already exists (use --reset to change its password)", file=sys.stderr)
                return 1
            await db.users.update_one({"username": args.username},
                                      {"$set": {"password_hash": password_hash, "role": "admin"}})
            print(f"Password reset for '{args.username}' (role: admin)")
            return 0
        if args.org != "default" and not await db.organizations.find_one({"id": args.org}):
            print(f"Organization '{args.org}' does not exist", file=sys.stderr)
            return 1
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "org_id": args.org,
            "username": args.username,
            "email": args.email,
            "password_hash": password_hash,
            "role": "admin",
            "full_name": args.full_name,
            "demo": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        print(f"Administrator '{args.username}' created")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
