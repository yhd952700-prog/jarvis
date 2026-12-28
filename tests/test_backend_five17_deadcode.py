"""backend-five17 分片 B：重复面/死码十查收敛等价与负测。

十查（动态反射/配置/插件/事件/路由/迁移/外部/Worker/定时/构建）：
- 真死仅未用导入 2 处（skill_share.Optional、voiceprint.datetime/
  timezone）；safe_math._eval_* 反射、local_handlers globals() 动态
  注册、workbench 未用导入（Space 面分片 A）保留不碰。
刻意分离（绑模块全局/路由/错误契约）：dual_engine supervisor/
envelope（Space 信封）、integrations _require_enabled x10（绑各自
enabled()/异常/文案，ported 面）、_default_db_path/_state_path/
_settings_path（绑各自文件名/env/默认路径）、_now_iso/_iso 各格式、
_finite_number 三错误契约、canonical hashutil（哈希链 ensure_ascii
口径，改之失效旧哈希）/licensing（payload 键集+无分隔符）/
permission_center 递归规范化、identity _unb64（validate+BundleError）、
rfc3161_provider _der_len（短形 only fail-closed）、process_supervisor
_env_int（非法配置 fail-fast 抛错）、sensitive/firewall _truthy
（敏感词/PowerShell 0-1 语义）、_audit 其余（principal/outcome/
correlation 各异）、approvals/_owners_for/_visible_accounts/
_require_self/_validated_space_id（Space/PC 面）。
"""
from __future__ import annotations

import os
import re

import pytest


def test_b64_single_authority():
    from src.common.base64_codec import b64_decode, b64_encode
    from src.cli import backup_commands
    from src.gateway import account_backup, auth
    from src.kernels.identity import _backup
    from src.security.evidence import interfaces, local_provider

    for mod in (backup_commands, account_backup, auth, _backup, interfaces):
        assert mod._b64 is b64_encode
    assert local_provider._b64_local is b64_encode
    assert auth._unb64 is b64_decode
    assert interfaces._unb64 is b64_decode
    assert local_provider._unb64_local is b64_decode
    assert b64_encode(b"\x00\xff") == "AP8="
    assert b64_decode("AP8=") == b"\x00\xff"
    with pytest.raises(Exception):
        b64_decode("!!!not-b64!!!")


def test_der_length_superseded_by_asn1_der():
    # global26 pyasn1 asn1_der is sole DER authority; hand der_length deleted
    from src.kernels.audit import trusted_timestamp
    from src.security.evidence import rfc3161_cms

    assert not hasattr(trusted_timestamp, "_der_len")
    assert not hasattr(rfc3161_cms, "_der_len")


def test_canonical_json_single_authority():
    from src.automation import contracts
    from src.common.hash_chain import canonical_bytes, canonical_json_text
    from src.dual_engine import protocol
    from src.gateway import org_templates, skill_share
    from src.security.evidence import adapter, verifier
    from src.selfmod import evidence
    from src.selfupgrade import manifest

    assert manifest.canonical_json is canonical_json_text
    assert org_templates._canonical is canonical_json_text
    # automation 保留 default=str、dual/skill/selfmod 字节形、evidence
    # ensure_ascii 形均经 partial 绑同一权威
    assert contracts.canonical_json.func is canonical_json_text
    assert protocol.canonical_json.func is canonical_bytes
    assert skill_share._canonical.func is canonical_bytes
    assert evidence._canonical.func is canonical_bytes
    assert adapter._canonical is canonical_bytes
    assert verifier._canonical is canonical_bytes
    assert canonical_json_text({"b": 1, "a": "中文"}) == '{"a":"中文","b":1}'
    assert contracts.canonical_json({"x": object()}).startswith('{"x":"<object')
    assert protocol.canonical_json({"a": "中文"}) == '{"a":"中文"}'.encode()
    assert adapter._canonical({"a": "中文"}) == b'{"a":"\\u4e2d\\u6587"}'
    with pytest.raises(TypeError):
        manifest.canonical_json({"x": object()})


def test_env_str_and_truthy_single_authority():
    from src.ai import channels
    from src.automation import gate
    from src.common.env_parse import env_str, truthy_in
    from src.gateway import startup_profile
    from src.integrations import github_digest, google_workspace, whatsapp_business
    from src.knowledge import evaluation
    from src.tasks import reminders

    for mod in (channels, github_digest, google_workspace, whatsapp_business):
        assert mod._env is env_str
    assert evaluation._env is env_str
    os.environ["FIVE17_ENV"] = "  v  "
    try:
        assert env_str("FIVE17_ENV") == "v"
        assert env_str("FIVE17_MISSING", None) is None
        assert env_str("FIVE17_MISSING") == ""
    finally:
        del os.environ["FIVE17_ENV"]
    # startup_profile 开关判定已移 env_flag 唯一权威
    # （flag-check），Python 不再留 _truthy 词表副本。
    assert not hasattr(startup_profile, "_truthy")
    # reminders 真值词表随判定移入 TS 核（双引擎 178A
    # reminder-settings）：Python _truthy 只剩薄适配器，
    # 归一化后交 _settings_judge 裁定，不再绑 truthy_in
    # 词表副本；恢复 partial 会重造已删的 Python 判定。
    import inspect

    truthy_src = inspect.getsource(reminders._truthy)
    assert re.search(r'_settings_judge\(\s*"truthy"', truthy_src)
    assert "truthy_in" not in truthy_src
    # automation gate 装配闸词表随判定移入 TS 核（双引擎第四十批 A），
    # Python 不再留 _truthy 判定副本。
    assert not hasattr(gate, "_truthy")
    assert truthy_in("on", ("1", "true", "yes", "on")) \
        and not truthy_in(None, ("1", "true", "yes", "on"))
    assert reminders._truthy("enabled") and reminders._truthy(True)
    assert not reminders._truthy(0) and not reminders._truthy(None)


def test_env_int_single_authority(monkeypatch):
    from src.ai import jarvis, providers
    from src.common.env_parse import env_int
    from src.kernels.audit import _env_int as audit_env_int
    from src.logging_config import _env_int as logging_env_int

    for fn in (jarvis._env_int, providers._env_int, audit_env_int,
               logging_env_int):
        assert fn.func is env_int
    monkeypatch.setenv("FIVE17_N", " 7 ")
    assert jarvis._env_int("FIVE17_N", 3, minimum=1, maximum=5) == 5
    assert providers._env_int("FIVE17_N", 3) == 7
    monkeypatch.setenv("FIVE17_N", "2.9")
    assert audit_env_int("FIVE17_N", 3) == 2  # int(float) 口径保留
    monkeypatch.setenv("FIVE17_N", "junk")
    assert jarvis._env_int("FIVE17_N", 3, minimum=10) == 10  # 默认也 clamp
    assert providers._env_int("FIVE17_N", 3, minimum=10) == 3  # 非法不 clamp
    assert logging_env_int("FIVE17_N", 3) == 3
    monkeypatch.setenv("FIVE17_N", "-4")
    assert logging_env_int("FIVE17_N", 3) == 0
    monkeypatch.delenv("FIVE17_N")
    assert providers._env_int("FIVE17_N", 3, minimum=10) == 10  # 空走默认再 clamp
    assert audit_env_int("FIVE17_N", 3, minimum=10) == 3


def test_tool_fail_and_new_id_single_authority():
    from src.ai import team_store
    from src.ai.tools import browser_tools, media_tools, voice_tools, x_tools
    from src.ai.tools.base import tool_fail
    from src.common.ids import prefixed_id
    from src.tasks import routines, teach
    from src.workflow import store as workflow_store

    for mod in (browser_tools, media_tools, voice_tools, x_tools):
        assert mod._fail is tool_fail
    assert tool_fail("s", "e") == {"success": False, "status": "s", "error": "e"}
    for mod in (team_store, routines, teach, workflow_store):
        assert mod._new_id is prefixed_id
    assert re.fullmatch(r"abc_[0-9a-f]{12}", prefixed_id("abc"))
    assert re.fullmatch(r"abc_[0-9a-f]{6}", prefixed_id("abc", 6))


def test_sha256_text_single_authority():
    from src.ai import tool_registry
    from src.automation import audit, replay
    from src.common.hash_chain import sha256_text
    from src.selfmod import evidence

    assert audit._sha256_text is sha256_text
    assert replay._sha256_text is sha256_text
    assert tool_registry._sha256_text.func is sha256_text
    assert evidence._sha256_text.func is sha256_text
    assert sha256_text("中文") == audit._sha256_text("中文")
    # errors=replace 口径：孤代理不抛、孤代理替换为 ?
    assert tool_registry._sha256_text("\ud800") == sha256_text("?")
    with pytest.raises(UnicodeEncodeError):
        sha256_text("\ud800")


def test_parse_iso_or_none_single_authority():
    from src.common.iso_time import parse_iso_or_none
    from src.gateway import skill_runtime
    from src.observability import death_report

    assert skill_runtime._parse_iso is parse_iso_or_none
    assert death_report._parse_iso is parse_iso_or_none
    assert parse_iso_or_none("") is None
    assert parse_iso_or_none(None) is None
    assert parse_iso_or_none("junk") is None
    assert parse_iso_or_none("2026-12-19T01:02:03+00:00").hour == 1


def test_host_command_tokenize_single_authority():
    from src.ai.host_command import capability, validate

    assert validate._tokenize is capability._tokenize
    assert capability._tokenize('git commit -m "a b"') is not None
    assert capability._tokenize("") == []
    # shell-check: unparseable/non-text command tokenizes to None
    # (fail-closed deny at callers), never an empty argv that
    # could read as a valid no-op command.
    assert capability._tokenize(None) is None
    assert capability._tokenize('"unclosed') is None


def test_state_change_audit_single_authority(monkeypatch):
    from src.ai import bot_patrol, correction_rules, probation
    from src.common import state_audit
    from src.mcp_client import approval_flow

    calls = []

    class _Store:
        def log_event(self, **kw):
            calls.append(kw)

    import src.kernels.audit as audit_mod
    monkeypatch.setattr(audit_mod, "get_audit_store", lambda: _Store())
    bot_patrol._audit("act", "ok", {"k": 1})
    correction_rules._audit("act", "", "ok", {})
    probation._audit("act", "", "ok", {})
    approval_flow._audit("act", "u1", "ok", {})
    assert [c["principal_id"] for c in calls] == [
        "bot_patrol", "owner", "system", "u1"]
    assert all(c["details"]["action"] == "act" for c in calls)
    # 审计故障 fail-open 不抛
    def boom():
        raise RuntimeError("down")
    monkeypatch.setattr(audit_mod, "get_audit_store", boom)
    bot_patrol._audit("act", "ok", {})
    assert state_audit.state_change_audit is not None


def test_clean_name_single_authority():
    from src.ai import budget
    from src.common.name_clean import clean_required_name
    from src.gateway import employees_ext, skill_bindings

    assert budget._clean_name("  甲  ") == "甲"
    with pytest.raises(budget.BudgetError):
        budget._clean_name("  ")
    with pytest.raises(ValueError):
        employees_ext._clean_name("甲\x01乙")  # 控制字符口径保留
    with pytest.raises(skill_bindings.SkillBindingConflict):
        skill_bindings._clean_name("", "技能 id", 128)
    assert clean_required_name(" x ", label="名", limit=5,
                                 error=ValueError) == "x"
    # 三处源码均委托同一权威（绑各自异常/上限）
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for rel in ("src/ai/budget.py", "src/gateway/employees_ext.py",
                "src/gateway/skill_bindings.py"):
        assert "clean_required_name" in (root / rel).read_text()


def test_safe_name_single_authority():
    from src.common.safe_name import safe_file_name
    from src.gateway import data_portability
    from src.portable_export import service

    assert data_portability._safe_name.func is safe_file_name
    assert service._safe_name is safe_file_name
    assert safe_file_name("a/b:c") == "a-b-c"
    assert safe_file_name("", "fb") == "fb"
    assert safe_file_name("中文 名") == "中文-名"
    # data_portability 保留 Windows 保留名守卫，portable 不加
    assert data_portability._safe_name("CON") == "_CON"
    assert service._safe_name("CON") == "CON"


def test_unused_imports_removed():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    skill_share = (root / "src/gateway/skill_share.py").read_text()
    assert "Optional" not in skill_share.split("def ")[0] or \
        skill_share.count("Optional") > 1
    voiceprint = (root / "src/voice/voiceprint.py").read_text()
    assert "from datetime import" not in voiceprint or \
        voiceprint.count("datetime") > 2
