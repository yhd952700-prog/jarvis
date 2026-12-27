"""import-check 20261226 guards: knowledge/memory import shapes fail-closed."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _ctx():
    node = AccountNode(principal="owner1", parent_id="root1", depth=1,
                       root_id="root1")
    return AccountContext(principal="owner1", node=node,
                          subtree=("owner1",), standalone=False)


@pytest.fixture()
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB",
                       str(tmp_path / "mem.sqlite3"))
    monkeypatch.setattr(
        "src.gateway.data_portability.get_identity_manager",
        lambda: SimpleNamespace(record_event=lambda **k: None))


class _Svc:
    def __init__(self, status=None, outcome=None):
        self._status = {"enabled": True} if status is None else status
        self._outcome = outcome
        self.ingested = []

    def status(self):
        return self._status

    def ingest(self, text, doc_id=None, metadata=None,
               owner_account_id=None, **_kw):
        self.ingested.append((text, doc_id, metadata))
        return {"deduplicated": False} if self._outcome is None \
            else self._outcome


def test_knowledge_container_fields_never_repr_imported(isolated):
    from src.gateway.data_portability import import_knowledge

    svc = _Svc()
    result = import_knowledge(_ctx(), [
        {"text": ["secret"], "title": "t"},
        {"text": "real", "title": {"t": 1}, "source": ["s"],
         "document_id": ["d"]},
    ], service=svc)
    assert result["skipped"] == 1
    assert result["imported"] == 1
    text, doc_id, metadata = svc.ingested[0]
    assert text == "real"
    assert doc_id == "import-2"
    assert metadata["source"] == "import"
    assert metadata["title"] == ""


def test_knowledge_non_list_and_unbounded_rejected(isolated):
    from fastapi import HTTPException

    from src.gateway.data_portability import import_knowledge

    for bad in ("abc", {"a": 1}, 123, None):
        with pytest.raises(HTTPException):
            import_knowledge(_ctx(), bad, service=_Svc())
    svc = _Svc()
    result = import_knowledge(
        _ctx(), [{"text": "x" * 200001}, {"text": "ok"}], service=svc)
    assert result["skipped"] == 1 and result["imported"] == 1
    with pytest.raises(HTTPException):
        import_knowledge(_ctx(), [{"text": "y"}] * 10001, service=_Svc())


def test_knowledge_status_and_outcome_garbage_fail_closed(isolated):
    from fastapi import HTTPException

    from src.gateway.data_portability import import_knowledge

    for status in ({"enabled": "false"}, "banana", {"enabled": 1}):
        svc = _Svc(status=status)
        with pytest.raises(HTTPException):
            import_knowledge(_ctx(), [{"text": "hi"}], service=svc)
        assert svc.ingested == []
    svc = _Svc(outcome="banana")
    result = import_knowledge(_ctx(), [{"text": "hi"}], service=svc)
    assert result["imported"] == 0 and result["skipped"] == 1
    assert result["errors"]
    svc = _Svc(outcome={"deduplicated": "false"})
    result = import_knowledge(_ctx(), [{"text": "hi"}], service=svc)
    assert result["imported"] == 1 and result["deduplicated"] == 0


def test_memory_container_fields_never_repr_stored(isolated):
    from src.gateway.account_memory import _connect
    from src.gateway.data_portability import import_memories

    result = import_memories(_ctx(), [
        {"text": ["mem"]},
        {"text": "real", "source": {"s": 1}, "created_at": "banana",
         "space_id": ["sp"], "tags": [["t"], 123, True, " ok "]},
    ])
    assert result["skipped"] == 1 and result["imported"] == 1
    assert result["space_downgraded"] == 0
    with _connect() as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT text, source, created_at, space_id, tags "
            "FROM account_memory_entries")]
    assert len(rows) == 1
    assert rows[0]["text"] == "real"
    assert rows[0]["source"] == "import"
    assert rows[0]["created_at"] != "banana"
    assert rows[0]["space_id"] == ""
    assert json.loads(rows[0]["tags"]) == ["ok"]


def test_memory_non_list_rejected_and_valid_roundtrip(isolated):
    from fastapi import HTTPException

    from src.gateway.data_portability import import_memories

    for bad in ("abc", {"a": 1}, 123, None):
        with pytest.raises(HTTPException):
            import_memories(_ctx(), bad)
    entry = {"text": "偏好简洁", "source": "user",
             "created_at": "2026-11-01T09:00:00", "tags": ["偏好"]}
    assert import_memories(_ctx(), [entry])["imported"] == 1
    assert import_memories(_ctx(), [entry])["skipped"] == 1
