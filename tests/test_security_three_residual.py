"""三大类抽样真残留回归：allowlist 穿越 / skills 异常上屏 / adapter body 日志。"""
import json
import logging

import pytest

from src.ai.host_command import allowlist as al


def test_rollback_rejects_traversal(tmp_path, monkeypatch):
    versions = tmp_path / "versions"
    versions.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"entries": []}), encoding="utf-8")
    monkeypatch.setattr(al, "_versions_dir", lambda: versions)
    for bad in ("../outside.json", str(outside), "sub/x.json", "..\\outside.json"):
        with pytest.raises(FileNotFoundError):
            al.rollback_allowlist(bad, principal="t")


def test_rollback_rejects_symlink_escape(tmp_path, monkeypatch):
    versions = tmp_path / "versions"
    versions.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps({"entries": []}), encoding="utf-8")
    (versions / "20260101T000000000000.json").symlink_to(outside)
    monkeypatch.setattr(al, "_versions_dir", lambda: versions)
    with pytest.raises(FileNotFoundError):
        al.rollback_allowlist("20260101T000000000000.json", principal="t")


def test_skills_errors_generic(monkeypatch):
    from src.gateway import skills

    def boom(*a, **k):
        raise RuntimeError("db at /home/x/secret.db password=hunter2")

    monkeypatch.setattr(
        "src.ai.tools_local.build_local_tool_registry", boom, raising=False)
    index, err = skills._load_capability_index()
    assert index == {} and err and "hunter2" not in err and "/home" not in err


def test_adapter_body_log_redacted(caplog):
    from src.integrations.base_adapter import BaseIntegrationAdapter, IntegrationConfig

    class _A(BaseIntegrationAdapter):
        async def connect(self):
            return True

        async def disconnect(self):
            return None

        async def health_check(self):
            return True

        def get_status(self):
            return None

    adapter = _A(IntegrationConfig(name="t", base_url="https://example.invalid"))
    with caplog.at_level(logging.DEBUG):
        adapter._log_request(
            "POST", "https://example.invalid/x",
            {"Authorization": "Bearer abcdefghij"},
            '{"password": "hunter2secret", "note": "ok"}')
        adapter._log_response(
            "POST", "https://example.invalid/x", 200,
            '{"api_key": "sk-1234567890abcdef"}')
    text = caplog.text
    assert "hunter2secret" not in text
    assert "sk-1234567890abcdef" not in text
    assert "abcdefghij" not in text
