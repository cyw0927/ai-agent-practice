"""Personal-schema backend (psycopg) for the legacy RAG path.

Shared-project students must not use the shared service_role key or the `public` schema. With
`RAG_DB_BACKEND=personal` the ingest script and /api/query use the personal DB account and `DB_SCHEMA`
(the same connection settings as /api/crud) instead of the Supabase REST client.

PersonalDb mimics the two calls the Starter Kit makes on the Supabase client:
  db.table("poc_chunks").upsert(batch).execute()
  db.rpc("poc_match_chunks", {"query_embedding": [...], "match_count": 4}).execute().data
Only legacy Top-K retrieval over `<DB_SCHEMA>.poc_chunks` is supported; anything else fails closed.

Setup (additive, never deletes): python -m scripts.personal_db --init     status (read-only): --check
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from contextlib import closing
from pathlib import Path

import psycopg
from psycopg import sql

EMBEDDING_DIM = 1536
BACKEND_ENV = "RAG_DB_BACKEND"
REQUIRED = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_SCHEMA", "DB_SSLMODE")
MAX_MATCH = 10  # same cap as the public poc_match_chunks SQL function


def personal_backend() -> bool:
    return (os.getenv(BACKEND_ENV) or "").strip().lower() == "personal"


def _table() -> sql.Identifier:
    return sql.Identifier(os.environ["DB_SCHEMA"], "poc_chunks")


def connect():
    """Connect with the personal account; refuse any other account or schema (isolation check)."""
    missing = [k for k in REQUIRED if not os.getenv(k)]
    if missing:
        raise RuntimeError("missing DB settings: " + ", ".join(missing))
    conn = psycopg.connect(
        host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]), dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"], sslmode=os.environ["DB_SSLMODE"],
        connect_timeout=10,
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT current_user, current_schema()")
            user, schema = cur.fetchone()
        if user != os.environ["DB_USER"].split(".")[0] or schema != os.environ["DB_SCHEMA"]:
            raise PermissionError("DB account or schema mismatch")
        return conn
    except Exception:
        conn.close()
        raise


def vector_literal(vec) -> str:
    if not isinstance(vec, (list, tuple)) or len(vec) != EMBEDDING_DIM:
        raise ValueError(f"embedding must have {EMBEDDING_DIM} dimensions")
    for x in vec:
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError("embedding has a non-finite or non-numeric value")
    return "[" + ",".join(repr(float(x)) for x in vec) + "]"


def init_table(conn) -> None:
    """Create the table if missing and add the vector column (additive; existing rows are kept)."""
    with conn.cursor() as cur:
        cur.execute(sql.SQL(
            "CREATE TABLE IF NOT EXISTS {} (id TEXT PRIMARY KEY, source TEXT NOT NULL, page INTEGER NOT NULL, "
            "content TEXT NOT NULL, sha256 TEXT, parser TEXT, created_at TIMESTAMPTZ DEFAULT NOW())").format(_table()))
        cur.execute(sql.SQL("ALTER TABLE {} ADD COLUMN IF NOT EXISTS embedding extensions.vector(%s)" % EMBEDDING_DIM)
                    .format(_table()))
    conn.commit()


class _Result:
    def __init__(self, data):
        self.data = data


class _Upsert:
    def __init__(self, batch):
        self.batch = batch

    def execute(self):
        if not isinstance(self.batch, list) or not self.batch:
            raise ValueError("empty batch")
        with closing(connect()) as conn:
            with conn.cursor() as cur:
                for r in self.batch:
                    cur.execute(sql.SQL(
                        "INSERT INTO {} (id, source, page, content, sha256, embedding) "
                        "VALUES (%s, %s, %s, %s, %s, %s::extensions.vector) "
                        "ON CONFLICT (id) DO UPDATE SET source = EXCLUDED.source, page = EXCLUDED.page, "
                        "content = EXCLUDED.content, embedding = EXCLUDED.embedding").format(_table()),
                        (r["id"], r["source"], r["page"], r["content"], str(r["id"]).split(":")[0],
                         vector_literal(r["embedding"])))
            conn.commit()
        return _Result(self.batch)


class _Table:
    def upsert(self, batch):
        return _Upsert(batch)


class _Match:
    def __init__(self, args):
        self.args = args

    def execute(self):
        literal = vector_literal(self.args["query_embedding"])
        k = min(max(int(self.args.get("match_count", 4)), 1), MAX_MATCH)
        with closing(connect()) as conn:
            with conn.cursor() as cur:
                cur.execute(sql.SQL(
                    "SELECT id, source, page, content, "
                    "1 - (embedding OPERATOR(extensions.<=>) %s::extensions.vector) AS similarity FROM {} "
                    "WHERE embedding IS NOT NULL "
                    "ORDER BY embedding OPERATOR(extensions.<=>) %s::extensions.vector, id LIMIT %s").format(_table()),
                    (literal, literal, k))
                rows = cur.fetchall()
        return _Result([{"id": r[0], "source": r[1], "page": r[2], "content": r[3], "similarity": float(r[4])}
                        for r in rows])


class PersonalDb:
    """Drop-in for the Supabase client calls used by ingest.py and api/index.py (legacy mode only)."""

    def __init__(self):
        with closing(connect()) as conn, conn.cursor() as cur:  # fail fast, before any embedding cost
            cur.execute(sql.SQL("SELECT embedding FROM {} LIMIT 0").format(_table()))

    def table(self, name):
        if name != "poc_chunks":
            raise ValueError("personal backend supports only the poc_chunks table")
        return _Table()

    def rpc(self, name, args):
        if name != "poc_match_chunks":
            raise ValueError("personal backend supports only poc_match_chunks (legacy Top-K)")
        return _Match(args)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--init", action="store_true", help="create/extend <DB_SCHEMA>.poc_chunks (additive)")
    g.add_argument("--check", action="store_true", help="read-only status")
    a = p.parse_args(argv)
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    with closing(connect()) as conn:
        if a.init:
            init_table(conn)
        with conn.cursor() as cur:
            cur.execute("SELECT has_schema_privilege('extensions', 'USAGE')")
            usage = cur.fetchone()[0]
            cur.execute(sql.SQL("SELECT count(*), count(embedding) FROM {}").format(_table()))
            total, embedded = cur.fetchone()
    print(f"schema={os.environ['DB_SCHEMA']} extensions_usage={usage} rows={total} with_embedding={embedded}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
