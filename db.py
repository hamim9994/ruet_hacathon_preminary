import json
import os
import time
from datetime import datetime

from psycopg_pool import AsyncConnectionPool

DATABASE_URL = os.getenv("DATABASE_URL", "")

_pool = None
_memory = {
    "sessions": {},  # session_id -> dict
    "processed": {},  # session_id -> {seq: dict}
    "pending": {},  # session_id -> {seq: dict}
}


async def init_db():
    global _pool
    if not DATABASE_URL:
        return
    _pool = AsyncConnectionPool(DATABASE_URL, min_size=1, max_size=5, open=False)
    await _pool.open()
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    config JSONB NOT NULL,
                    accounts JSONB NOT NULL,
                    next_seq BIGINT NOT NULL DEFAULT 1,
                    abandoned JSONB NOT NULL DEFAULT '[]'::jsonb,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                );
                """
            )
            await cur.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_events (
                    session_id TEXT NOT NULL,
                    seq BIGINT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload JSONB NOT NULL,
                    response JSONB NOT NULL,
                    ts TIMESTAMPTZ NOT NULL,
                    PRIMARY KEY (session_id, seq)
                );
                """
            )
            await cur.execute(
                """
                CREATE TABLE IF NOT EXISTS pending_events (
                    session_id TEXT NOT NULL,
                    seq BIGINT NOT NULL,
                    payload JSONB NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    PRIMARY KEY (session_id, seq)
                );
                """
            )
        await conn.commit()


async def close_db():
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def _use_memory():
    return _pool is None


async def save_session(session_id, config, accounts, next_seq, abandoned):
    if _use_memory():
        _memory["sessions"][session_id] = {
            "session_id": session_id,
            "config": config,
            "accounts": accounts,
            "next_seq": next_seq,
            "abandoned": list(abandoned),
            "updated_at": datetime.utcnow().isoformat(),
        }
        _memory["processed"].setdefault(session_id, {})
        _memory["pending"].setdefault(session_id, {})
        return
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO sessions (session_id, config, accounts, next_seq, abandoned, updated_at)
                VALUES (%s, %s::jsonb, %s::jsonb, %s, %s::jsonb, now())
                ON CONFLICT (session_id) DO UPDATE SET
                    config = EXCLUDED.config,
                    accounts = EXCLUDED.accounts,
                    next_seq = EXCLUDED.next_seq,
                    abandoned = EXCLUDED.abandoned,
                    updated_at = now();
                """,
                (session_id, json.dumps(config), json.dumps(accounts), next_seq, json.dumps(list(abandoned))),
            )
        await conn.commit()


async def load_sessions():
    if _use_memory():
        return list(_memory["sessions"].values())
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT session_id, config, accounts, next_seq, abandoned FROM sessions;")
            rows = await cur.fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "session_id": r[0],
                "config": r[1],
                "accounts": r[2],
                "next_seq": r[3],
                "abandoned": r[4] if r[4] is not None else [],
            }
        )
    return out


async def save_processed_event(session_id, seq, event_type, payload, response, ts):
    if _use_memory():
        _memory["processed"].setdefault(session_id, {})
        _memory["processed"][session_id][seq] = {
            "session_id": session_id,
            "seq": seq,
            "event_type": event_type,
            "payload": payload,
            "response": response,
            "ts": ts,
        }
        return
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO processed_events (session_id, seq, event_type, payload, response, ts)
                VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s::timestamptz)
                ON CONFLICT (session_id, seq) DO NOTHING;
                """,
                (session_id, seq, event_type, json.dumps(payload), json.dumps(response), ts),
            )
        await conn.commit()


async def load_processed_events(session_id):
    if _use_memory():
        d = _memory["processed"].get(session_id, {})
        return sorted(d.values(), key=lambda x: x["seq"])
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT session_id, seq, event_type, payload, response, ts FROM processed_events WHERE session_id=%s ORDER BY seq;",
                (session_id,),
            )
            rows = await cur.fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "session_id": r[0],
                "seq": r[1],
                "event_type": r[2],
                "payload": r[3],
                "response": r[4],
                "ts": r[5].isoformat() if hasattr(r[5], "isoformat") else r[5],
            }
        )
    return out


async def save_pending_event(session_id, seq, payload):
    if _use_memory():
        _memory["pending"].setdefault(session_id, {})
        _memory["pending"][session_id][seq] = {
            "session_id": session_id,
            "seq": seq,
            "payload": payload,
            "created_at": datetime.utcnow().isoformat(),
        }
        return
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """
                INSERT INTO pending_events (session_id, seq, payload)
                VALUES (%s, %s, %s::jsonb)
                ON CONFLICT (session_id, seq) DO NOTHING;
                """,
                (session_id, seq, json.dumps(payload)),
            )
        await conn.commit()


async def delete_pending_event(session_id, seq):
    if _use_memory():
        _memory["pending"].get(session_id, {}).pop(seq, None)
        return
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "DELETE FROM pending_events WHERE session_id=%s AND seq=%s;",
                (session_id, seq),
            )
        await conn.commit()


async def load_pending_events(session_id):
    if _use_memory():
        return list(_memory["pending"].get(session_id, {}).values())
    async with _pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT session_id, seq, payload, created_at FROM pending_events WHERE session_id=%s;",
                (session_id,),
            )
            rows = await cur.fetchall()
    out = []
    for r in rows:
        out.append(
            {
                "session_id": r[0],
                "seq": r[1],
                "payload": r[2],
                "created_at": r[3].isoformat() if hasattr(r[3], "isoformat") else r[3],
            }
        )
    return out
