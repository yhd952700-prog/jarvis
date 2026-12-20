"""后端五家融合第十四批分片A 负测：vault_provider claim 释放真缺口。

十三批 B 回退项：release_vault_claims 已导入未用，finalize 失败
批准单在途卡死。覆盖三处：finalize 错误返回须 release（内部
best-effort release 失败时调用方幂等重试，tool_registry 同口径）、
finalize 抛未预期异常须 release 后 fail-closed、env 构建失败
（注入结果缺名）须在 finalize 前 release 且绝不 finalize。
成功路径 lease/close complete 不变。
"""
from __future__ import annotations

import pytest


def _wire(monkeypatch, *, exec_args=None, finalize=None):
    """替身 vault_runtime 三函数 + find_env_entry_ids，记录调用。"""
    from src.ai import vault_runtime
    from src.gateway import vault as vault_mod

    calls = {"release": [], "finalize": [], "complete": []}
    monkeypatch.setattr(
        vault_mod, "find_env_entry_ids",
        lambda wanted, space_id=None: {n: "e1" for n in wanted})
    monkeypatch.setattr(
        vault_runtime, "inject_vault_refs_claimed",
        lambda args, refs, agent_id=None, space_id=None, tool_name="": (
            {"MY_TOKEN": "s3cr3t"} if exec_args is None else exec_args,
            ["s3cr3t"], None, ["c1"]))

    def _finalize(claim_ids, agent_id="", space_id=None):
        calls["finalize"].append(list(claim_ids))
        if finalize is not None:
            return finalize()
        return None

    monkeypatch.setattr(
        vault_runtime, "finalize_vault_execution", _finalize)
    monkeypatch.setattr(
        vault_runtime, "release_vault_claims",
        lambda ids, agent_id="", reason="": calls["release"].append(
            (list(ids), agent_id, reason)) or list(ids))
    monkeypatch.setattr(
        vault_runtime, "complete_vault_claims",
        lambda ids, agent_id="": calls["complete"].append(list(ids)))
    return calls


def _provider():
    from src.computer.terminal.vault_provider import (
        VaultSecretBlockedError, vault_secret_provider)

    return vault_secret_provider, VaultSecretBlockedError


def test_finalize_error_releases_claim(monkeypatch):
    calls = _wire(monkeypatch, finalize=lambda: {
        "code": "approval_claim_expired", "claim_released": True})
    provider, blocked = _provider()
    with pytest.raises(blocked, match="approval_claim_expired"):
        provider("space-a", ["MY_TOKEN"], bot_key="bot-1")
    assert calls["release"] and calls["release"][0][0] == ["c1"]
    assert calls["release"][0][1] == "bot-1"
    assert calls["complete"] == []


def test_finalize_exception_releases_claim_and_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("finalize exploded s3cr3t")

    calls = _wire(monkeypatch, finalize=boom)
    provider, blocked = _provider()
    with pytest.raises(blocked, match="vault_unavailable") as excinfo:
        provider("space-a", ["MY_TOKEN"], bot_key="bot-1")
    assert "s3cr3t" not in str(excinfo.value)
    assert calls["release"] and calls["release"][0][0] == ["c1"]
    assert calls["complete"] == []


def test_env_build_failure_releases_before_finalize(monkeypatch):
    # 注入成功却缺名（竞态）：finalize 前 release，绝不 finalize 烧单。
    calls = _wire(monkeypatch, exec_args={})
    provider, blocked = _provider()
    with pytest.raises(blocked, match="vault_unavailable"):
        provider("space-a", ["MY_TOKEN"], bot_key="bot-1")
    assert calls["release"] and calls["release"][0][0] == ["c1"]
    assert calls["finalize"] == []
    assert calls["complete"] == []


def test_success_lease_close_completes_once(monkeypatch):
    calls = _wire(monkeypatch)
    provider, _blocked = _provider()
    lease = provider("space-a", ["MY_TOKEN"], bot_key="bot-1")
    assert lease.env == {"MY_TOKEN": "s3cr3t"}
    lease.close()
    lease.close()
    assert calls["finalize"] == [["c1"]]
    assert calls["complete"] == [["c1"]]
    assert calls["release"] == []
    assert lease.env == {}
