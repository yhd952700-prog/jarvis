"""身份完整性密钥自举回归：全新安装 / 旧数据升级 / 密钥丢失但身份库仍在。

背景：``JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY`` 未设置时，身份内核会拒绝
登记表里的每一行（fail-closed）。普通用户装好后会卡在「无人可登录」。
本文件锁住三条路径的行为与可读性，以及密钥落盘位置/权限。
"""
from __future__ import annotations

import json
import os
import stat

import pytest

from src.common import integrity_key as ik
from src.kernels.identity._persistence import (
    FIELD_INTEGRITY,
    JsonFileStore,
    compute_row_tag,
)


def _write_registry(path, rows, *, wrapped=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"humans": rows} if wrapped else rows
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _row(principal: str) -> dict:
    return {
        "principal": principal,
        "display_name": principal,
        "permissions": ["admin"],
        "scope": "L0",
        "registered_at": "2026-11-06T00:00:00Z",
    }


def test_fresh_install_generates_key_in_data_dir(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    key = ik.ensure_integrity_key(data_dir=tmp_path)

    assert len(key) == 64 and key.isalnum()
    key_file = tmp_path / "config" / "integrity.key"
    assert key_file.is_file()
    assert ik.read_key_file(key_file) == key
    if os.name == "nt":
        assert key_file.read_bytes().startswith(b"JARVIS-DPAPI-1:")
    else:
        # POSIX 无 DPAPI：RAW 形态 + 下方 0600 权限就是本平台的落盘形态。
        assert key_file.read_bytes().startswith(b"JARVIS-RAW-1:")
    # 密钥值本身绝不打印到控制台。
    captured = capsys.readouterr()
    assert key not in captured.out and key not in captured.err
    if os.name != "nt":
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o600


def test_key_is_stable_across_restarts(tmp_path, monkeypatch):
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    first = ik.ensure_integrity_key(data_dir=tmp_path)
    second = ik.ensure_integrity_key(data_dir=tmp_path)
    assert first == second


def test_env_key_is_persisted_so_it_survives_env_loss(tmp_path, monkeypatch):
    monkeypatch.setenv(ik.INTEGRITY_KEY_ENV, "operator-provided-key")
    key = ik.ensure_integrity_key(data_dir=tmp_path)
    assert key == "operator-provided-key"
    assert ik.read_key_file(tmp_path / "config" / "integrity.key") == key


def test_env_and_file_conflict_uses_env_and_warns(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv(ik.INTEGRITY_KEY_ENV, "env-key-" "0123456789")
    key_file = tmp_path / "config" / "integrity.key"
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key_file.write_text("file-key-" "0123456789\n", encoding="utf-8")

    assert ik.ensure_integrity_key(data_dir=tmp_path) == "env-key-" "0123456789"
    assert "不一致" in capsys.readouterr().err


def test_legacy_untagged_rows_are_signed_on_upgrade(tmp_path, capsys, monkeypatch):
    """已有数据升级：旧版无签名行补签后能真正被人身份内核接纳。"""
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    registry = _write_registry(
        tmp_path / "config" / "human_identities.json", [_row("jarvis")]
    )

    key = ik.ensure_integrity_key(data_dir=tmp_path)
    assert "补签" in capsys.readouterr().err

    payload = json.loads(registry.read_text(encoding="utf-8"))
    assert payload["humans"][0][FIELD_INTEGRITY]

    monkeypatch.setenv(ik.INTEGRITY_KEY_ENV, key)
    store = JsonFileStore(str(registry))
    admitted = store.load_all()
    assert [row["principal"] for row in admitted] == ["jarvis"]
    assert store.last_load_report["rejected"] == []


def test_missing_key_with_signed_registry_is_explicit_not_silent(
    tmp_path, capsys, monkeypatch
):
    """密钥丢失但身份库仍有已签名行：给出可读恢复步骤，旧行仍被拒绝。"""
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    old_key = "lost-key-" "0123456789"
    row = _row("jarvis")
    row[FIELD_INTEGRITY] = compute_row_tag(row, old_key)
    registry = _write_registry(
        tmp_path / "config" / "human_identities.json", [row]
    )

    new_key = ik.ensure_integrity_key(data_dir=tmp_path)
    err = capsys.readouterr().err
    assert "密钥缺失" in err
    assert "恢复" in err and "重新注册" in err
    assert new_key != old_key
    assert new_key not in err

    monkeypatch.setenv(ik.INTEGRITY_KEY_ENV, new_key)
    store = JsonFileStore(str(registry))
    assert store.load_all() == []
    assert store.last_load_report["rejected"] == ["jarvis"]


def test_unreadable_registry_warns_but_still_bootstraps(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    bad = tmp_path / "config" / "human_identities.json"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text("{not json", encoding="utf-8")

    key = ik.ensure_integrity_key(data_dir=tmp_path)
    assert len(key) == 64
    assert "无法解析" in capsys.readouterr().err


def test_launcher_bootstraps_key_when_env_is_absent(tmp_path, monkeypatch, capsys):
    """源码/自用版直接跑 start_jarvis.py 时同样会自举密钥。"""
    from scripts import start_jarvis as sl

    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(sl, "ROOT", tmp_path)

    assert sl._ensure_identity_integrity_key() is True
    assert (tmp_path / "data" / "config" / "integrity.key").is_file()
    assert os.environ[ik.INTEGRITY_KEY_ENV].strip()
    assert os.environ[ik.INTEGRITY_KEY_ENV] not in capsys.readouterr().err


def test_installed_launcher_helper_delegates(tmp_path, monkeypatch):
    """安装版入口的助手把数据目录交给统一实现（全新安装路径）。"""
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    from scripts import launch_installed as li

    key = li._ensure_integrity_key(tmp_path / "data" / "config" / "integrity.key")
    assert len(key) == 64
    assert (tmp_path / "data" / "config" / "integrity.key").is_file()


def test_gateway_main_bootstraps_key_when_env_is_absent(tmp_path, monkeypatch, capsys):
    """``python -m src.gateway`` 直启路径同样自举密钥（P1-1 回归）。

    此前该路径从未调用 ``ensure_integrity_key``：首启注册的行无签名标签、
    同进程可用、重启后 100% 被 fail-closed 拒认。锁住 ``__main__`` 的接点：
    首启在数据目录生成密钥文件（POSIX 0600）并注入进程环境，二启（清掉
    环境变量模拟新进程）复用同一把密钥，且密钥值不出现在输出里。
    """
    from src.gateway import __main__ as gateway_main

    data_dir = tmp_path / "data"
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data_dir))

    assert gateway_main._ensure_identity_integrity_key() is True
    key_file = data_dir / "config" / "integrity.key"
    assert key_file.is_file()
    if os.name != "nt":
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o600
    first_key = os.environ[ik.INTEGRITY_KEY_ENV]
    assert first_key == ik.read_key_file(key_file)
    captured = capsys.readouterr()
    assert first_key not in captured.out and first_key not in captured.err
    assert "自供给" in captured.out

    # 模拟重启：新进程没有环境变量，应复用数据目录里的同一把密钥。
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV)
    assert gateway_main._ensure_identity_integrity_key() is True
    assert os.environ[ik.INTEGRITY_KEY_ENV] == first_key
    assert "已复用" in capsys.readouterr().out


def test_gateway_main_keeps_explicit_env_key(tmp_path, monkeypatch):
    """显式环境变量优先：接点不得覆盖、也不得另生成密钥文件。"""
    from src.gateway import __main__ as gateway_main

    monkeypatch.setenv(ik.INTEGRITY_KEY_ENV, "operator-provided-key")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))

    assert gateway_main._ensure_identity_integrity_key() is True
    assert os.environ[ik.INTEGRITY_KEY_ENV] == "operator-provided-key"
    assert not (tmp_path / "data" / "config" / "integrity.key").exists()


def test_gateway_bootstrapped_key_admits_signed_rows_after_restart(
    tmp_path, monkeypatch
):
    """自举密钥签出的行在「重启」（新 store + 仅靠再次自举恢复密钥）后仍可验。"""
    from src.gateway import __main__ as gateway_main

    data_dir = tmp_path / "data"
    registry = data_dir / "config" / "human_identities.json"
    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data_dir))

    assert gateway_main._ensure_identity_integrity_key() is True
    store = JsonFileStore(str(registry))
    assert store.upsert(_row("rootadmin")) is True
    payload = json.loads(registry.read_text(encoding="utf-8"))
    assert payload["humans"][0][FIELD_INTEGRITY]

    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV)
    assert gateway_main._ensure_identity_integrity_key() is True
    reloaded = JsonFileStore(str(registry))
    admitted = reloaded.load_all()
    assert [row["principal"] for row in admitted] == ["rootadmin"]
    assert reloaded.last_load_report["rejected"] == []


@pytest.mark.skipif(os.name != "nt", reason="Windows ACL 断言仅在 Windows 生效")
def test_windows_key_acl_is_restricted(tmp_path, monkeypatch):
    """Windows 必须把密钥文件收紧成受保护的 DACL（仅当前用户、无继承）。

    ``chmod`` 的 mode 位在 Windows 不构成访问控制，所以这里直接读回 DACL：
    既要求 ``SE_DACL_PROTECTED`` 置位，也要求唯一 ACE 属于当前用户。
    """
    import win32security

    from src.common.fs_permissions import is_restricted_to_current_user
    from src.common.windows_acl import current_user_sid_string

    monkeypatch.delenv(ik.INTEGRITY_KEY_ENV, raising=False)
    key = ik.ensure_integrity_key(data_dir=tmp_path)
    assert len(key) == 64

    key_file = tmp_path / "config" / "integrity.key"
    assert is_restricted_to_current_user(key_file)

    descriptor = win32security.GetFileSecurity(
        str(key_file), win32security.DACL_SECURITY_INFORMATION
    )
    control = descriptor.GetSecurityDescriptorControl()[0]
    assert control & win32security.SE_DACL_PROTECTED, hex(control)
    dacl = descriptor.GetSecurityDescriptorDacl()
    assert dacl.GetAceCount() == 1, "密钥文件只允许当前用户一条 ACE"
    (_type, flags), _mask, sid = dacl.GetAce(0)
    assert not flags & win32security.INHERITED_ACE
    assert win32security.ConvertSidToStringSid(sid) == current_user_sid_string()
