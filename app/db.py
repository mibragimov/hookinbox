from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import aiosqlite

DEFAULT_DB_PATH = os.getenv("HOOKINBOX_DB", "./data.db")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Inbox:
    id: str
    created_at: str


async def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS inboxes (
              id TEXT PRIMARY KEY,
              created_at TEXT NOT NULL
            );
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
              id TEXT PRIMARY KEY,
              inbox_id TEXT NOT NULL,
              method TEXT NOT NULL,
              path TEXT NOT NULL,
              query TEXT NOT NULL,
              headers_json TEXT NOT NULL,
              body BLOB,
              body_text TEXT,
              created_at TEXT NOT NULL,
              FOREIGN KEY(inbox_id) REFERENCES inboxes(id)
            );
            """
        )
        await db.execute("CREATE INDEX IF NOT EXISTS idx_requests_inbox_id_created_at ON requests(inbox_id, created_at DESC);")
        await db.commit()


async def create_inbox(db_path: str = DEFAULT_DB_PATH) -> Inbox:
    inbox_id = uuid.uuid4().hex
    created_at = now_iso()
    async with aiosqlite.connect(db_path) as db:
        await db.execute("INSERT INTO inboxes(id, created_at) VALUES(?, ?)", (inbox_id, created_at))
        await db.commit()
    return Inbox(id=inbox_id, created_at=created_at)


async def inbox_exists(inbox_id: str, db_path: str = DEFAULT_DB_PATH) -> bool:
    async with aiosqlite.connect(db_path) as db:
        async with db.execute("SELECT 1 FROM inboxes WHERE id = ?", (inbox_id,)) as cur:
            row = await cur.fetchone()
            return row is not None


async def insert_request(
    *,
    inbox_id: str,
    method: str,
    path: str,
    query: str,
    headers_json: str,
    body: bytes | None,
    body_text: str | None,
    db_path: str = DEFAULT_DB_PATH,
) -> str:
    req_id = uuid.uuid4().hex
    created_at = now_iso()
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            """
            INSERT INTO requests(id, inbox_id, method, path, query, headers_json, body, body_text, created_at)
            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (req_id, inbox_id, method, path, query, headers_json, body, body_text, created_at),
        )
        await db.commit()
    return req_id
