"""明文存储18抽样配套：真风险落盘必须 owner-only（POSIX 0600）。"""
import os
import stat

import pytest

posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX mode bits")


def _mode(path):
    return stat.S_IMODE(os.stat(path).st_mode) & 0o077


@posix_only
def test_jwt_private_key_owner_only(tmp_path):
    from src.security.jwt_handler import JWTHandler

    km = JWTHandler(algorithm="RS256", private_key=b"PRIVATE", public_key=b"PUBLIC")
    km.save_keys(str(tmp_path))
    assert _mode(tmp_path / "private.pem") == 0
    assert (tmp_path / "private.pem").read_bytes() == km._private_key


@posix_only
def test_context_compression_store_owner_only(tmp_path):
    from src.ai.context_compression import SpaceOriginalStore

    store = SpaceOriginalStore(base=tmp_path)
    token = store.put("space-a", "sensitive original text")
    files = list(tmp_path.rglob("*.json"))
    assert len(files) == 1 and token in files[0].name
    assert _mode(files[0]) == 0


@posix_only
def test_tool_output_persist_owner_only(tmp_path, monkeypatch):
    import src.ai.jarvis as jarvis
    import src.ai.workspace as workspace

    monkeypatch.setattr(workspace, "workspace_root", lambda: str(tmp_path))
    out = jarvis._persist_tool_output("secret tool output", "demo")
    assert out and _mode(out) == 0


@posix_only
def test_goal_archive_owner_only(tmp_path):
    from src.gateway.ai_management import AIStateManager as GoalManager

    path = tmp_path / "archive.jsonl"
    GoalManager._write_archive_lines(str(path), ['{"goal": "x"}'])
    assert _mode(path) == 0
    # 存量过宽文件追加时收紧
    os.chmod(path, 0o644)
    GoalManager._write_archive_lines(str(path), ['{"goal": "y"}'])
    assert _mode(path) == 0
    assert path.read_text(encoding="utf-8").count("\n") == 2
