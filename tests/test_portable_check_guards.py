"""portable-check guards: data_portability collectors/archive + sentinel shapes."""
import io
import zipfile

import pytest

from src.gateway import data_portability as dp
from src.portable_export.sentinel import (
    CredentialSentinelError,
    assert_clean,
    scan_bytes,
)


class Ctx:
    principal = "alice"
    subtree = ("alice", "bob")
    is_root = False
    standalone = False


def test_json_strict_and_epoch():
    out = dp._json_bytes({"x": float("nan"), "token": "abc", "ok": 1})
    assert b"NaN" not in out and b"abc" not in out and b'"ok": 1' in out
    assert dp._iso_from_epoch(float("inf")) == ""
    assert dp._iso_from_epoch(1e20) == ""
    assert dp._iso_from_epoch(True) == ""
    assert dp._iso_from_epoch(["1"]) == ""
    assert dp._iso_from_epoch(1700000000).startswith("2023-")


def test_markdown_renderers_judged():
    conv = dp._conversation_markdown(["s"], "abc")
    assert "消息数：0" in conv
    conv = dp._conversation_markdown("s", [
        "junk", {"role": ["user"], "content": {"token": "x"},
                 "created_at": float("inf")},
        {"role": "user", "content": "hi", "created_at": 1700000000}])
    assert "hi" in conv and "token" not in conv and "['user']" not in conv
    mem = dp._memory_markdown("p", ["junk", {
        "text": "t", "tags": "abc", "source": ["x"]}])
    assert "标签：abc" in mem and "a、b、c" not in mem and "['x']" not in mem
    emp = dp._employees_markdown([{"name": "a", "stats": "x",
                                   "default_capabilities": "abc",
                                   "agent_count": ["1"]}])
    assert "能力：abc" in emp and "代理数：0" in emp
    goals = dp._goals_markdown([{"natural_language": ["x"],
                                 "task_count": {"a": 1},
                                 "error": {"token": "t"}}])
    assert "['x']" not in goals and "token" not in goals
    know = dp._knowledge_markdown({"title": ["t"], "authorization": "x",
                                   "text": {"token": 1}, "chunks": "banana"})
    assert "token" not in know and "分块数：0" in know


def test_usage_csv_judged():
    out = dp._usage_csv({"by_key_owner": "abc", "calls": float("nan")})
    assert "NaN" not in out
    out = dp._usage_csv({"by_key_owner": ["junk", {
        "key_owner": ["x"], "calls": {"t": 1}, "tokens_in": 5}],
        "principal": ["p"], "calls": 3})
    assert "['x']" not in out and "{'t': 1}" not in out and ",5," in out
    assert dp._usage_csv("junk").count("\n") >= 1


def test_knowledge_pagination_judged():
    class Svc:
        def __init__(self, page, chunks=None):
            self.page = page
            self.chunks = chunks or {"chunks": []}

        def list_documents(self, limit, offset, scope):
            return self.page

        def document_chunks(self, did, scope):
            return self.chunks

    for page in (None, "junk", {"documents": "abc", "total": "banana"},
                 {"documents": ["junk"], "total": float("inf")}):
        docs, manifest = dp.export_knowledge(Ctx(), service=Svc(page))
        assert docs == [] and manifest["documents"] == 0
    docs, _ = dp.export_knowledge(Ctx(), service=Svc(
        {"documents": [{"document_id": "d1", "title": ["t"]}], "total": 1},
        {"chunks": "abc"}))
    assert docs[0]["title"] == "" and docs[0]["text"] == ""
    docs, _ = dp.export_knowledge(Ctx(), service=Svc(
        {"documents": [{"document_id": "d1"}], "total": 1},
        {"chunks": ["junk", {"text": "hello"}, {"text": ["x"]}]}))
    assert docs[0]["text"] == "hello" and docs[0]["chunks"] == 1


def test_collect_bots_nested_secrets(monkeypatch):
    import src.workbench.store as ws

    class FakeStore:
        def list_bots(self, owners):
            return [
                {"id": "b1", "owner_account_id": "alice", "name": "x",
                 "config": {"api_key": "sk-secret",
                            "nested": {"password": "p", "keep": 1}},
                 "monkey": "m", "auth_token": "t"},
                {"id": "b2", "owner_account_id": ["alice"]},
                {1: "k", "id": "b3", "owner_account_id": "alice"},
                "junk",
            ]

    monkeypatch.setattr(ws, "get_workbench_store", lambda: FakeStore())
    bots = dp.collect_bots(Ctx())
    text = repr(bots)
    assert "sk-secret" not in text and "'password'" not in text
    assert "auth_token" not in text and "monkey" in text
    assert [b["id"] for b in bots] == ["b1", "b3"]


def test_foreign_tripwire_and_credential_names():
    assert dp._export_contains_foreign_data(
        Ctx(), ["junk"], [], [], []) is False
    assert dp._export_contains_foreign_data(Ctx(), [], [], [], [{
        "document_id": "d", "owner_account_id": "bob",
        "authorization": "x"}]) is True
    assert dp._export_contains_foreign_data(
        Ctx(), [{"owner": ["bob"]}], [], [], []) is True
    for name in ("credentials.json", "token.txt", "passwords.csv",
                 "secret.txt", "api_keys.json", "cookies.txt", ".env"):
        assert dp._looks_like_credential(name), name
    assert not dp._looks_like_credential("notes.md")


def test_sentinel_shapes_fail_closed():
    assert scan_bytes("sk-" + "a" * 30)
    assert scan_bytes(b"clean text") == []
    for garbage in (123, None, ["x"], {"x": 1}):
        assert scan_bytes(garbage), garbage
        with pytest.raises(CredentialSentinelError):
            assert_clean("cat", "f.txt", garbage)
    with pytest.raises(CredentialSentinelError) as exc:
        assert_clean(["cat"], {"p": 1}, b"sk-" + b"a" * 30)
    assert "['cat']" not in str(exc.value) and "{'p'" not in str(exc.value)


def test_build_archive_flag_and_paths(monkeypatch, tmp_path):
    monkeypatch.setenv('AUDIT_DB_PATH', str(tmp_path / 'audit.db'))
    monkeypatch.setattr(dp, "collect_conversations", lambda c: (
        [], {"sessions": 0, "messages": 0, "allow_legacy": False}))
    monkeypatch.setattr(dp, "collect_memories", lambda p: [])
    monkeypatch.setattr(dp, "collect_goals", lambda c: [{"archived": "false"}])
    monkeypatch.setattr(dp, "collect_employees", lambda c: [])
    monkeypatch.setattr(dp, "collect_decisions", lambda p: [])
    monkeypatch.setattr(dp, "collect_bots", lambda c: [])
    monkeypatch.setattr(dp, "collect_enterprise_knowledge", lambda c: [])
    monkeypatch.setattr(dp, "collect_usage", lambda p: {"calls": float("nan")})
    monkeypatch.setattr(dp, "collect_workspace_files", lambda c: (
        [{"path": "a.txt", "size": 1, "content": b"x"}],
        {"files": 1, "bytes": 1, "skipped": [], "skipped_credentials": [],
         "skipped_reasons": []}))
    monkeypatch.setattr(dp, "export_knowledge", lambda c, service=None: (
        [], {"documents": 0, "owners": ["alice"], "include_unowned": False,
             "shared_documents": 0, "authorization_sources": []}))
    monkeypatch.setattr(dp, "collect_account_settings", lambda p: {})
    content, manifest = dp.build_export_archive(Ctx(), include_files="false")
    names = zipfile.ZipFile(io.BytesIO(content)).namelist()
    assert "files/a.txt" not in names
    assert manifest["scope"]["include_files"] is False
    assert manifest["contents"]["archived_goals"] == 0
    assert b"NaN" not in content
    monkeypatch.setattr(dp, "collect_workspace_files", lambda c: (
        [{"path": "../evil.txt", "size": 1, "content": b"x"}],
        {"files": 1, "bytes": 1, "skipped": [], "skipped_credentials": [],
         "skipped_reasons": []}))
    with pytest.raises(ValueError):
        dp.build_export_archive(Ctx(), include_files=True)
