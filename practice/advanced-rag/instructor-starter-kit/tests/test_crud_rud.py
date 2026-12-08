"""CRUD Read/Update/Delete 라우트 테스트 (실제 DB 없이 `_run`을 메모리 저장소로 대체)."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from api import crud
from api.index import app

TOKEN = "test-token"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("CRUD_API_TOKEN", TOKEN)
    store = {1: "first", 2: "second"}

    def fake_run(operation, query, params, *, many=False, commit=False):
        if query.startswith("SELECT") and many:
            (limit,) = params
            return [(i, store[i], NOW) for i in sorted(store, reverse=True)[:limit]]
        if query.startswith("SELECT"):
            (i,) = params
            return (i, store[i], NOW) if i in store else None
        if query.startswith("UPDATE"):
            content, i = params
            if i not in store:
                return None
            store[i] = content
            return (i, content, NOW)
        if query.startswith("DELETE"):
            (i,) = params
            return (i, store.pop(i), NOW) if i in store else None
        raise AssertionError(query)

    monkeypatch.setattr(crud, "_run", fake_run)
    return TestClient(app), store


def test_all_methods_require_token(client):
    c, _ = client
    for method, url in [("get", "/api/crud"), ("get", "/api/crud/1"),
                        ("put", "/api/crud/1"), ("delete", "/api/crud/1")]:
        r = getattr(c, method)(url)
        assert r.status_code == 403, (method, url)
        assert r.json()["detail"] == "Unauthorized CRUD request"


def test_list_and_read(client):
    c, _ = client
    body = c.get("/api/crud?limit=1", headers=HEADERS).json()
    assert body["operation"] == "READ" and body["count"] == 1
    assert body["items"][0]["id"] == 2
    one = c.get("/api/crud/1", headers=HEADERS).json()
    assert one["content"] == "first" and one["operation"] == "READ"


def test_update_then_delete_only_target(client):
    c, store = client
    r = c.put("/api/crud/1", json={"content": "changed"}, headers=HEADERS)
    assert r.status_code == 200 and r.json()["operation"] == "UPDATE"
    assert store == {1: "changed", 2: "second"}
    r = c.delete("/api/crud/1", headers=HEADERS)
    assert r.status_code == 200 and r.json()["operation"] == "DELETE"
    assert store == {2: "second"}


def test_missing_and_invalid_input(client):
    c, _ = client
    assert c.get("/api/crud/99", headers=HEADERS).status_code == 404
    assert c.put("/api/crud/99", json={"content": "x"}, headers=HEADERS).status_code == 404
    assert c.delete("/api/crud/99", headers=HEADERS).status_code == 404
    assert c.get("/api/crud/0", headers=HEADERS).status_code == 422
    assert c.get("/api/crud?limit=0", headers=HEADERS).status_code == 422
    assert c.put("/api/crud/1", json={"content": ""}, headers=HEADERS).status_code == 422
