"""Personal-schema RAG backend (scripts/personal_db.py): offline tests with a fake psycopg connection."""
import pytest

from scripts import personal_db
from scripts.personal_db import EMBEDDING_DIM, PersonalDb

ENV = {"DB_HOST": "h", "DB_PORT": "5432", "DB_NAME": "postgres", "DB_USER": "ax2_me_user.projref",
       "DB_PASSWORD": "pw", "DB_SCHEMA": "ax2_me", "DB_SSLMODE": "require", "RAG_DB_BACKEND": "personal"}
VEC = [0.0] * EMBEDDING_DIM


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self.rows = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, query, params=None):
        text = query if isinstance(query, str) else query.as_string(None)
        self.conn.executed.append((text, params))
        if text.startswith("SELECT current_user"):
            self.rows = [self.conn.identity]
        elif "OPERATOR(extensions.<=>)" in text:
            self.rows = self.conn.match_rows
        else:
            self.rows = []

    def fetchone(self):
        return self.rows[0]

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, identity=("ax2_me_user", "ax2_me"), match_rows=()):
        self.identity, self.match_rows = identity, list(match_rows)
        self.executed, self.commits, self.closed = [], 0, False

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


@pytest.fixture()
def fake(monkeypatch):
    for k, v in ENV.items():
        monkeypatch.setenv(k, v)
    state = {"conn": FakeConn()}
    monkeypatch.setattr(personal_db.psycopg, "connect", lambda **kw: state["conn"])
    return state


def test_backend_flag(monkeypatch):
    monkeypatch.delenv("RAG_DB_BACKEND", raising=False)
    assert personal_db.personal_backend() is False
    monkeypatch.setenv("RAG_DB_BACKEND", "Personal")
    assert personal_db.personal_backend() is True


def test_refuses_other_account_or_schema(fake):
    fake["conn"] = FakeConn(identity=("someone_else", "ax2_me"))
    with pytest.raises(PermissionError):
        personal_db.connect()
    assert fake["conn"].closed
    fake["conn"] = FakeConn(identity=("ax2_me_user", "public"))
    with pytest.raises(PermissionError):
        personal_db.connect()


def test_missing_settings_fail_before_connecting(monkeypatch):
    for k in ENV:
        monkeypatch.delenv(k, raising=False)
    with pytest.raises(RuntimeError, match="DB_HOST"):
        personal_db.connect()


def test_upsert_is_parametrized_and_schema_qualified(fake):
    row = {"id": "abc123:2:800", "source": "a.pdf", "page": 2, "content": "text", "embedding": VEC}
    PersonalDb().table("poc_chunks").upsert([row]).execute()
    text, params = [e for e in fake["conn"].executed if e[0].startswith("INSERT")][0]
    assert '"ax2_me"."poc_chunks"' in text and "public" not in text
    assert "ON CONFLICT (id) DO UPDATE" in text and "text" not in params[:2]
    assert params[:5] == ("abc123:2:800", "a.pdf", 2, "text", "abc123")  # sha256 derived from the chunk id
    assert params[5].startswith("[0.0,") and params[5].count(",") == EMBEDDING_DIM - 1
    assert fake["conn"].commits == 1


def test_match_returns_contract_rows_and_clamps_k(fake):
    fake["conn"].match_rows = [("i1", "a.pdf", 1, "c1", 0.9), ("i2", "a.pdf", 2, "c2", 0.1)]
    data = PersonalDb().rpc("poc_match_chunks", {"query_embedding": VEC, "match_count": 99}).execute().data
    assert data == [{"id": "i1", "source": "a.pdf", "page": 1, "content": "c1", "similarity": 0.9},
                    {"id": "i2", "source": "a.pdf", "page": 2, "content": "c2", "similarity": 0.1}]
    text, params = [e for e in fake["conn"].executed if "OPERATOR" in e[0]][0]
    assert "embedding IS NOT NULL" in text and '"ax2_me"."poc_chunks"' in text and "public" not in text
    assert params[2] == personal_db.MAX_MATCH


def test_only_legacy_poc_chunks_supported(fake):
    db = PersonalDb()
    with pytest.raises(ValueError):
        db.table("poc_documents")
    for name in ("poc_match_active_chunks", "poc_match_active_chunks_multi"):
        with pytest.raises(ValueError):
            db.rpc(name, {})


@pytest.mark.parametrize("bad", [[0.0] * 3, [float("nan")] + [0.0] * (EMBEDDING_DIM - 1), "x", [True] * EMBEDDING_DIM])
def test_bad_vectors_rejected(bad):
    with pytest.raises(ValueError):
        personal_db.vector_literal(bad)


def test_init_is_additive(fake):
    personal_db.init_table(fake["conn"])
    statements = [e[0] for e in fake["conn"].executed]
    assert any(s.startswith("CREATE TABLE IF NOT EXISTS") for s in statements)
    assert any("ADD COLUMN IF NOT EXISTS embedding extensions.vector(1536)" in s for s in statements)
    assert not any(w in s.upper() for s in statements for w in ("DROP", "DELETE", "TRUNCATE"))


def test_ingest_default_db_uses_personal_backend(fake):
    from scripts import ingest
    assert isinstance(ingest.default_db(), PersonalDb)


def test_retrieve_personal_backend_fails_closed_for_hybrid(fake, monkeypatch):
    from api import index
    monkeypatch.setenv("RAG_DATA_MODE", "hybrid")
    with pytest.raises(ValueError, match="personal"):
        index.retrieve({"question": "q", "live": True})


def test_retrieve_uses_personal_db_without_supabase_keys(fake, monkeypatch):
    from api import index
    for k in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "RAG_DATA_MODE", "RETRIEVAL_RPC", "ONLINE_INGEST_MODE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("langchain_openai.OpenAIEmbeddings.embed_query", lambda self, q: VEC)
    fake["conn"].match_rows = [("i1", "a.pdf", 1, "c1", 0.9)]
    out = index.retrieve({"question": "q", "live": True})
    assert out["evidence"][0]["id"] == "i1" and out["usage"]["embedding_calls"] == 1
