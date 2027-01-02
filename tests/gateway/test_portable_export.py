"""S3-4 数据可携带补齐：Owner 一键导出四类开放格式 + 凭据哨兵实证。

不 mock「导出成功」：包真的落盘、真的解压、manifest 哈希真的逐个
复算、四类计数真的与数据源对账；假 Key 真的植入源数据，断言或者
导出中止（fail-closed），或者导出包全文检索零命中（被排除/剥离）。
"""
from __future__ import annotations

import hashlib
import io
import json
import zipfile
from types import SimpleNamespace

import pytest

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode
from src.portable_export import (
    ExportSources,
    assemble_export,
    run_export,
    scan_bytes,
    strip_secret_fields,
)
from src.portable_export.sentinel import CredentialSentinelError

FAKE_OPENAI_KEY = "sk-proj-FAKE0FAKE0FAKE0FAKE0FAKE0123456789"
FAKE_PEM = (
    "-----BEGIN " + "PRIVATE KEY-----\nMIIFAKEFAKEFAKE\n"
    + "-----END " + "PRIVATE KEY-----"
)
FAKE_JWT = (
    "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0."
    "abcdefghijklmnopqrstuvwx"
)


def _context(principal: str = "owner1", *, root: bool = True) -> AccountContext:
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=(principal,), standalone=False
    )


def _sources(**overrides) -> ExportSources:
    base = dict(
        memories=lambda ctx: [
            {"id": "m1", "text": "偏好简洁回答", "source": "user",
             "tags": ["偏好"], "created_at": "2026-11-01T09:00:00"},
            {"id": "m2", "text": "客户在东南亚", "source": "user",
             "tags": [], "created_at": "2026-11-02T09:00:00"},
        ],
        knowledge=lambda ctx: [
            {"document_id": "d1", "title": "报价口径", "source": "manual",
             "chunks": 1, "text": "报价只用页面价。"},
        ],
        files=lambda ctx: (
            [
                {"path": "reports/a.txt", "size": 5, "content": b"hello"},
                {"path": "notes.md", "size": 3, "content": b"# n"},
            ],
            {"files": 2, "bytes": 8, "skipped": []},
        ),
        bots=lambda ctx: [
            {"name": "bot-a", "display_name": "巡检 Bot", "role_description": "盯台账",
             "status": "active", "default_capabilities": ["read"],
             "owner_account_id": "owner1"},
            {"name": "bot-b", "display_name": "简报 Bot", "role_description": "晨间简报",
             "status": "paused", "default_capabilities": [],
             "owner_account_id": "owner1"},
        ],
        tasks=lambda ctx: [
            {"journal": "task", "execution_id": "e1", "events": 2,
             "tasks_completed": 1, "tasks_failed": 0, "task_names": ["t1"],
             "first_event_at": "2026-11-01T00:00:00",
             "last_event_at": "2026-11-01T00:01:00",
             "event_index": [{"seq": 1, "event_type": "task_completed",
                              "task_name": "t1", "ts": "2026-11-01T00:01:00"}]},
        ],
        usage=lambda ctx: {
            "principal": "owner1", "calls": 7, "tokens_in": 10,
            "tokens_out": 20, "total_tokens": 30,
            "by_key_owner": [{"key_owner": "owner1", "calls": 7,
                              "tokens_in": 10, "tokens_out": 20,
                              "total_tokens": 30}],
        },
        audit=lambda ctx: {
            "stats": {"total": 1},
            "events": [{"event_id": "a1", "event_type": "login",
                        "timestamp": 1793000000.0, "source": "gateway",
                        "user_id": "owner1", "severity": "low",
                        "status": "success"}],
            "events_total": 1,
        },
    )
    base.update(overrides)
    return ExportSources(**base)


# --------------------------------------------------------------------------- #
# 完整性：四类计数对账 + manifest 哈希复算
# --------------------------------------------------------------------------- #

def test_four_categories_counts_and_manifest_hashes(tmp_path):
    result = run_export(_context(), tmp_path, sources=_sources(), stamp="test1")

    manifest = json.loads((result.directory / "manifest.json").read_text("utf-8"))
    assert manifest["format"] == "jarvis.portable-export"
    assert manifest["format_version"] == 1
    cats = manifest["categories"]
    # 记忆 = 2 条记忆 + 1 篇知识库；文件 2；Bot 2；台账 = 1 execution + 1 审计事件
    assert cats["memory"]["items"] == 3
    assert cats["files"]["items"] == 2
    assert cats["bots"]["items"] == 2
    assert cats["ledger"]["items"] == 2
    assert cats["ledger"]["task_executions"] == 1
    assert cats["ledger"]["usage_calls"] == 7
    assert cats["ledger"]["audit_events"] == 1
    assert manifest["totals"]["items"] == 9

    # manifest 逐文件哈希/字节复算，与磁盘实物逐一对账
    seen = set()
    for info in cats.values():
        assert info["bytes"] == sum(f["bytes"] for f in info["files"])
        for entry in info["files"]:
            raw = (result.directory / entry["path"]).read_bytes()
            assert len(raw) == entry["bytes"]
            assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
            seen.add(entry["path"])
    on_disk = {
        str(p.relative_to(result.directory)).replace("\\", "/")
        for p in result.directory.rglob("*") if p.is_file()
    }
    # 磁盘文件 = manifest 登记的四类文件 + README + manifest 本身
    assert on_disk == seen | {"README.md", "manifest.json"}
    assert manifest["totals"]["files"] == len(on_disk) - 1  # 不含 manifest 自身


def test_zip_matches_directory(tmp_path):
    result = run_export(_context(), tmp_path, sources=_sources(), stamp="testzip")
    with zipfile.ZipFile(io.BytesIO(result.zip_path.read_bytes())) as archive:
        names = set(archive.namelist())
        for name in names:
            assert archive.read(name) == (result.directory / name).read_bytes()
    on_disk = {
        str(p.relative_to(result.directory)).replace("\\", "/")
        for p in result.directory.rglob("*") if p.is_file()
    }
    assert names == on_disk


def test_open_formats_parseable(tmp_path):
    result = run_export(_context(), tmp_path, sources=_sources(), stamp="fmt")
    root = result.directory
    memories = json.loads((root / "memory/memories.json").read_text("utf-8"))
    assert [e["text"] for e in memories["entries"]] == ["偏好简洁回答", "客户在东南亚"]
    bots = json.loads((root / "bots/bots.json").read_text("utf-8"))
    assert [b["name"] for b in bots["bots"]] == ["bot-a", "bot-b"]
    tasks_csv = (root / "ledger/tasks.csv").read_text("utf-8")
    assert "e1" in tasks_csv
    usage_csv = (root / "ledger/usage.csv").read_text("utf-8")
    assert "30" in usage_csv
    assert (root / "memory/knowledge/001-报价口径.md").exists()
    assert "盯台账" in (root / "bots/bots.md").read_text("utf-8")


# --------------------------------------------------------------------------- #
# 凭据哨兵实证：植入假 Key → 中止（fail-closed）
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "override",
    [
        {"memories": lambda ctx: [
            {"id": "x", "text": f"我的 key 是 {FAKE_OPENAI_KEY}", "source": "user",
             "tags": [], "created_at": "2026-11-01T00:00:00"}]},
        {"knowledge": lambda ctx: [
            {"document_id": "d", "title": "t", "source": "s", "chunks": 1,
             "text": FAKE_PEM}]},
        {"files": lambda ctx: (
            [{"path": "innocent.txt", "size": 10,
              "content": f"token: {FAKE_JWT}".encode()}],
            {"files": 1, "bytes": 10, "skipped": []})},
        {"bots": lambda ctx: [
            {"name": "b", "display_name": "B",
             "role_description": f"备注里写了 {FAKE_OPENAI_KEY}",
             "status": "active", "default_capabilities": [],
             "owner_account_id": "owner1"}]},
        {"tasks": lambda ctx: [
            {"journal": "task", "execution_id": "e", "events": 1,
             "tasks_completed": 0, "tasks_failed": 0,
             "task_names": [FAKE_OPENAI_KEY], "first_event_at": "",
             "last_event_at": "", "event_index": []}]},
        {"usage": lambda ctx: {
            "principal": "owner1", "calls": 1, "tokens_in": 0, "tokens_out": 0,
            "total_tokens": 0,
            "by_key_owner": [{"key_owner": FAKE_OPENAI_KEY, "calls": 1,
                              "tokens_in": 0, "tokens_out": 0,
                              "total_tokens": 0}]}},
        {"audit": lambda ctx: {
            "stats": {}, "events_total": 1,
            "events": [{"event_id": "a", "event_type": FAKE_OPENAI_KEY,
                        "timestamp": 0.0, "source": "s", "user_id": "u",
                        "severity": "low", "status": "ok"}]}},
    ],
    ids=["memory", "knowledge", "file", "bot-freetext", "task", "usage", "audit"],
)
def test_planted_credential_aborts_export_fail_closed(tmp_path, override):
    # Dedicated dest (same shape as the atomic test below): conftest
    # points JARVIS_DATA_DIR at tmp_path/data and unrelated code may
    # create it during the run, so the strong empty-dest assertion
    # targets the export dest itself, with no exclusions.
    dest = tmp_path / "exports"
    dest.mkdir()
    with pytest.raises(CredentialSentinelError) as excinfo:
        run_export(_context(), dest, sources=_sources(**override), stamp="bad")
    # 人话原因含类别与形态，绝不回显假 Key 原文
    message = str(excinfo.value)
    assert "导出已中止" in message
    assert FAKE_OPENAI_KEY not in message
    assert FAKE_JWT not in message
    # fail-closed：目标目录下不留任何导出产物（目录/ZIP/暂存全无）
    assert list(dest.iterdir()) == []


def test_scan_bytes_detects_each_pattern_kind():
    assert scan_bytes(f"key {FAKE_OPENAI_KEY}".encode())
    assert scan_bytes(FAKE_PEM.encode())
    assert scan_bytes(FAKE_JWT.encode())
    assert scan_bytes(b"AKIAIOSFODNN7EXAMPLE")
    assert scan_bytes(b'data = "JARVIS-DPAPI-1:abcdef"')
    assert scan_bytes(b'{"api_key_enc": "0123456789abcdef"}')
    assert scan_bytes(b'password = "hunter2hunter2"')
    assert scan_bytes("普通中文叙述，没有任何凭据。".encode("utf-8")) == []


# --------------------------------------------------------------------------- #
# 凭据哨兵实证：被排除/剥离的假 Key → 导出成功且全文零命中
# --------------------------------------------------------------------------- #

def test_never_export_basenames_excluded_and_zero_hits(tmp_path):
    sources = _sources(files=lambda ctx: (
        [
            {"path": "model_config.key", "size": len(FAKE_OPENAI_KEY),
             "content": FAKE_OPENAI_KEY.encode()},
            {"path": "vault/master.kek", "size": 8, "content": b"KEKMATRL"},
            {"path": "db/model_registry.sqlite3", "size": 8, "content": b"SQLITE!!"},
            {"path": "keep.txt", "size": 2, "content": b"ok"},
        ],
        {"files": 4, "bytes": 99, "skipped": []},
    ))
    result = run_export(_context(), tmp_path, sources=sources, stamp="excl")
    manifest = result.manifest
    assert manifest["categories"]["files"]["items"] == 1
    assert set(manifest["excluded"]["excluded_file_paths"]) == {
        "model_config.key", "vault/master.kek", "db/model_registry.sqlite3",
    }
    # 导出包全文检索：假 Key 零命中
    for path in result.directory.rglob("*"):
        if path.is_file():
            assert FAKE_OPENAI_KEY.encode() not in path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(result.zip_path.read_bytes())) as archive:
        for name in archive.namelist():
            assert FAKE_OPENAI_KEY.encode() not in archive.read(name)


def test_bot_secret_fields_stripped_and_zero_hits():
    sources = _sources(bots=lambda ctx: [
        {"name": "bot-a", "display_name": "A", "role_description": "干活",
         "status": "active", "default_capabilities": ["read"],
         "owner_account_id": "owner1",
         "api_key": FAKE_OPENAI_KEY,
         "config": {"nested_token": FAKE_JWT, "model": "deepseek"}},
    ])
    assembled = assemble_export(_context(), sources=sources)
    bots = json.loads(assembled.payloads["bots/bots.json"].decode("utf-8"))
    assert bots["secret_fields_stripped"] == 2
    assert "api_key" not in bots["bots"][0]
    assert bots["bots"][0]["config"] == {"model": "deepseek"}
    for data in assembled.payloads.values():
        assert FAKE_OPENAI_KEY.encode() not in data
        assert FAKE_JWT.encode() not in data
        assert scan_bytes(data) == []


def test_strip_secret_fields_nested():
    cleaned, stripped = strip_secret_fields(
        {"a": 1, "items": [{"password": "x", "keep": 2}], "api_key_enc": "zzz"}
    )
    assert cleaned == {"a": 1, "items": [{"keep": 2}]}
    assert len(stripped) == 2


# --------------------------------------------------------------------------- #
# 原子写：中途失败不留半成品；大体量完整落盘
# --------------------------------------------------------------------------- #

def test_atomic_failure_leaves_no_partial(tmp_path, monkeypatch):
    import src.portable_export.service as service

    def _boom(_assembled):
        raise RuntimeError("zip 写入中途失败（模拟）")

    monkeypatch.setattr(service, "build_zip_bytes", _boom)
    # Dedicated dest: conftest points JARVIS_DATA_DIR at
    # tmp_path/data and unrelated code may create it during the
    # run; the atomic contract is about the export dest itself.
    dest = tmp_path / "exports"
    with pytest.raises(RuntimeError):
        run_export(_context(), dest, sources=_sources(), stamp="atomic")
    assert list(dest.iterdir()) == []


def test_large_volume_export_reconciles(tmp_path):
    many_memories = [
        {"id": f"m{i}", "text": f"记忆条目 {i}", "source": "bulk",
         "tags": [], "created_at": "2026-11-01T00:00:00"}
        for i in range(2000)
    ]
    many_files = [
        {"path": f"bulk/f{i:04d}.bin", "size": 1024, "content": bytes([i % 251]) * 1024}
        for i in range(300)
    ]
    sources = _sources(
        memories=lambda ctx: many_memories,
        files=lambda ctx: (many_files, {"files": 300, "bytes": 300 * 1024, "skipped": []}),
    )
    result = run_export(_context(), tmp_path, sources=sources, stamp="big")
    cats = result.manifest["categories"]
    assert cats["memory"]["items"] == 2001  # 2000 记忆 + 1 知识库
    assert cats["files"]["items"] == 300
    assert cats["files"]["bytes"] == 300 * 1024
    for entry in cats["files"]["files"]:
        raw = (result.directory / entry["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == entry["sha256"]


# --------------------------------------------------------------------------- #
# 网关端点：Owner-only 门 + 哨兵 422
# --------------------------------------------------------------------------- #

class _Recorder:
    def __init__(self):
        self.events = []

    def record_event(self, **kwargs):
        self.events.append(kwargs)


@pytest.fixture()
def gateway_env(monkeypatch):
    recorder = _Recorder()
    monkeypatch.setattr(
        "src.gateway.portable_export.get_identity_manager", lambda: recorder
    )
    monkeypatch.setattr(
        "src.gateway.owner.get_identity_manager", lambda: recorder
    )
    import src.portable_export.service as service

    monkeypatch.setattr(service, "default_sources", lambda: _sources())
    return SimpleNamespace(recorder=recorder)


def test_gateway_owner_gets_zip_with_manifest(gateway_env):
    from src.gateway.portable_export import export_portable

    response = export_portable(None, _context(root=True))
    assert response.media_type == "application/zip"
    with zipfile.ZipFile(io.BytesIO(response.body)) as archive:
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
    assert set(manifest["categories"]) == {"memory", "files", "bots", "ledger"}
    assert gateway_env.recorder.events  # 成功写了审计


def test_gateway_non_owner_403(gateway_env):
    from fastapi import HTTPException

    from src.gateway.portable_export import export_portable

    with pytest.raises(HTTPException) as excinfo:
        export_portable(None, _context(root=False))
    assert excinfo.value.status_code == 403


def test_gateway_sentinel_hit_returns_422_without_secret(monkeypatch):
    from fastapi import HTTPException

    import src.portable_export.service as service
    from src.gateway.portable_export import export_portable

    recorder = _Recorder()
    monkeypatch.setattr(
        "src.gateway.owner.get_identity_manager", lambda: recorder
    )
    monkeypatch.setattr(
        "src.gateway.portable_export.get_identity_manager", lambda: recorder
    )
    bad = _sources(memories=lambda ctx: [
        {"id": "x", "text": FAKE_OPENAI_KEY, "source": "user", "tags": [],
         "created_at": "2026-11-01T00:00:00"}])
    monkeypatch.setattr(service, "default_sources", lambda: bad)
    with pytest.raises(HTTPException) as excinfo:
        export_portable(None, _context(root=True))
    assert excinfo.value.status_code == 422
    assert FAKE_OPENAI_KEY not in str(excinfo.value.detail)
