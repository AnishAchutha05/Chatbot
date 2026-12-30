"""Local-only admin provisioning CLI.

Usage:
    python -m app.admin.provision --username coordinator
    python -m app.admin.provision --username coordinator --update
    printf '%s' "$ADMIN_PASSWORD" | python -m app.admin.provision --username coordinator --password-stdin

Passwords are hashed with Argon2id before storage. This module is not exposed
through any API route.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import sys

from app.admin.auth import provision_admin
from app.db.session import AsyncSessionLocal, engine


def _read_password(use_stdin: bool) -> str:
    if use_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    first = getpass.getpass("Admin password: ")
    second = getpass.getpass("Confirm admin password: ")
    if first != second:
        raise ValueError("Passwords do not match.")
    return first


async def _run(args: argparse.Namespace) -> None:
    password = _read_password(args.password_stdin)
    async with AsyncSessionLocal() as db:
        admin = await provision_admin(
            db,
            username=args.username,
            password=password,
            update=args.update,
        )
    print(f"Provisioned admin '{admin.username}' (id={admin.id}).")
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision a local private Admin Portal account.")
    parser.add_argument("--username", required=True, help="Admin username (unique).")
    parser.add_argument(
        "--update",
        action="store_true",
        help="Replace the password of an existing admin username.",
    )
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read the password from stdin (one line) instead of prompting.",
    )
    args = parser.parse_args()
    try:
        asyncio.run(_run(args))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
