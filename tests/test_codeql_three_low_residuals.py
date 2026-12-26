"""CodeQL 三大类抽样 3 条低真残留回归（2026-12-26）。

1. knowledge/memory persist 文件名哈希化，user_id 分隔符不得越界；
   旧安全文件名迁移读取并落盘哈希名，含分隔符的旧名绝不读。
2. security_cluster _section 失败 reason 只留异常类型名+通用文案。
3. mcp_adapter disconnect detail 过 redact_log_text 再截断。
"""
import hashlib
import json
from pathlib import Path

from src.gateway.security_cluster import _section
from src.knowledge.memory import InMemoryBackend, MemoryItem

ROOT = Path(__file__).resolve().parents[1]


def _hashed(user_id: str) -> str:
    return hashlib.sha256(user_id.encode("utf-8")).hexdigest() + "_memories.json"


def test_memory_persist_filename_hashed_no_traversal(tmp_path, monkeypatch):
    persist = tmp_path / "persist"
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(persist))
    user_id = "../../evil"
    backend = InMemoryBackend(user_id=user_id)
    backend.add(MemoryItem(content="x", user_id=user_id))
    assert (persist / _hashed(user_id)).exists()
    assert not (tmp_path / "evil_memories.json").exists()
    assert [p.name for p in persist.iterdir()] == [_hashed(user_id)]


def test_memory_legacy_file_migration_read(tmp_path, monkeypatch):
    persist = tmp_path / "persist"
    persist.mkdir()
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(persist))
    user_id = "employee_alice"
    legacy = persist / f"{user_id}_memories.json"
    legacy.write_text(json.dumps([{
        "id": "m1", "content": "hello", "tier": "semantic",
        "user_id": user_id,
    }]), encoding="utf-8")
    backend = InMemoryBackend(user_id=user_id)
    assert backend.get("m1", user_id=user_id) is not None
    # 迁移落盘哈希名，旧文件保留作备份。
    assert (persist / _hashed(user_id)).exists()
    assert legacy.exists()


def test_memory_legacy_traversal_name_never_read(tmp_path, monkeypatch):
    persist = tmp_path / "persist"
    persist.mkdir()
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(persist))
    # 旧拼法会指向 persist 上一级的 evil_memories.json，绝不迁移读取。
    (tmp_path / "evil_memories.json").write_text(json.dumps([{
        "id": "m2", "content": "outside", "tier": "semantic",
        "user_id": "../evil",
    }]), encoding="utf-8")
    backend = InMemoryBackend(user_id="../evil")
    assert backend.get_all(user_id="../evil") == []


def test_security_section_reason_hides_exception_text():
    def boom():
        raise RuntimeError("secret-token-abc /home/someone/path")

    out = _section(boom)
    assert out == {"status": "unknown",
                   "reason": "RuntimeError: 安全判定暂时不可用"}
    assert "secret-token-abc" not in json.dumps(out)


def test_mcp_disconnect_detail_redacted_and_truncated():
    src = (ROOT / "src/adapters/mcp/mcp_adapter.py").read_text(
        encoding="utf-8")
    assert "from ...common.redaction import redact_log_text" in src
    assert '"detail": redact_log_text(str(exc))[:500]' in src
    assert '"detail": str(exc)' not in src
