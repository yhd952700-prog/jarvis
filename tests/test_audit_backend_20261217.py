"""全代码检查小修（后端）回归：2026-12-17 九项。

1 account_context standalone 仅账号树为空成立（对齐 auth._account_is_root）
2 secret_store Windows DACL 走 ensure_restricted_to_current_user
3 secret_store 非 32 字节 key 创建/解包同口径拒绝
4 ai_management _TERMINAL_GOAL_STATES 二次定义改名
5 collaboration 闭包默认参绑定 outcome
6 alerts AlertThreshold 重定义 + threshold 往返
7 account_settings Optional 导入
8 voice/providers 重复 LocalSttProvider 删前者
9 ops_console ``or True`` 死分支
"""
from __future__ import annotations

import threading
import time
import typing
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------- #
# 1. account_context standalone
# --------------------------------------------------------------------------- #
class _FakeManager:
    def __init__(self, nodes):
        self._nodes = nodes

    def get_account(self, principal):
        return self._nodes.get(principal)

    def account_nodes(self):
        return dict(self._nodes)

    def subtree_principals(self, principal):
        return [principal] if principal in self._nodes else []


def _payload(sub="outsider"):
    return SimpleNamespace(sub=sub, metadata={"kind": "human"})


def test_standalone_only_when_account_tree_empty(monkeypatch):
    from src.gateway import account_context as ac

    # 树为空：老部署独立根，standalone + is_root 成立。
    monkeypatch.setattr(ac, "get_identity_manager", lambda: _FakeManager({}))
    ctx = ac.require_account_principal(payload=_payload())
    assert ctx.standalone is True
    assert ctx.is_root is True
    assert ctx.subtree == ("outsider",)
    scope = ac.key_scope_for(principal="outsider")
    assert scope.is_root is True and scope.allow_unowned is True

    # 树已存在、主体在树外：既非 standalone 也非根，只看自己。
    boss = ac._standalone_node("boss")
    monkeypatch.setattr(
        ac, "get_identity_manager", lambda: _FakeManager({"boss": boss}))
    ctx = ac.require_account_principal(payload=_payload())
    assert ctx.standalone is False
    assert ctx.is_root is False
    assert ctx.is_owner is False
    assert ctx.subtree == ("outsider",)
    assert ctx.node.permissions == frozenset()
    assert not ctx.has_scope("model:manage")
    scope = ac.key_scope_for(principal="outsider")
    assert scope.is_root is False
    assert scope.allow_unowned is False
    assert scope.allow_owners == ("outsider",)
    # 经 context 构造的 Key 视角同口径。
    scope2 = ac.key_scope_for(ctx)
    assert scope2.is_root is False and scope2.allow_unowned is False


# --------------------------------------------------------------------------- #
# 2/3. secret_store DACL + 非 32 字节 key
# --------------------------------------------------------------------------- #
def test_secret_store_restricts_via_ensure_restricted(tmp_path, monkeypatch):
    from src.security import secret_store as ss

    calls = []
    monkeypatch.setattr(
        ss, "ensure_restricted_to_current_user",
        lambda path: calls.append(Path(path)) or True)
    store = ss.LocalEncryptedSecretStore(
        str(tmp_path / "store"), passphrase="tmp-passphrase")
    store.set("k", "v")
    names = {p.name for p in calls}
    assert "master.kek" in names
    assert any(name.endswith(".bin") for name in names)


def test_secret_store_non_32_byte_key_rejected_on_create_and_unwrap(tmp_path):
    from src.security import secret_store as ss

    short_key = tmp_path / "short.key"
    short_key.write_bytes(b"too-short")
    store_dir = tmp_path / "store"
    with pytest.raises(ss.SecretBackendUnavailable):
        ss.LocalEncryptedSecretStore(str(store_dir), key_file=str(short_key))
    # 创建被拒时不得留下半成品 master.kek（否则重启走解包路径更难收拾）。
    assert not (store_dir / "master.kek").exists()

    good_key = tmp_path / "good.key"
    good_key.write_bytes(b"k" * 32)
    store = ss.LocalEncryptedSecretStore(
        str(store_dir), key_file=str(good_key))
    store.set("a", "1")
    # 32 字节 key 正常往返。
    again = ss.LocalEncryptedSecretStore(
        str(store_dir), key_file=str(good_key))
    assert again.get("a") == "1"
    # 解包侧同口径拒绝非 32 字节（而不是拿原文喂 AESGCM 抛 ValueError）。
    good_key.write_bytes(b"truncated")
    with pytest.raises(ss.SecretBackendUnavailable):
        ss.LocalEncryptedSecretStore(str(store_dir), key_file=str(good_key))


def test_secret_store_rotate_to_non_32_byte_key_keeps_live_store(tmp_path):
    from src.security import secret_store as ss

    store_dir = tmp_path / "store"
    store = ss.LocalEncryptedSecretStore(
        str(store_dir), passphrase="old-pass")
    store.set("a", "1")
    short_key = tmp_path / "short.key"
    short_key.write_bytes(b"nope")
    with pytest.raises(ss.SecretBackendUnavailable):
        store.rotate(new_key_file=str(short_key))
    # 轮换被拒后活库与落盘库都仍可用旧口令。
    assert store.get("a") == "1"
    again = ss.LocalEncryptedSecretStore(
        str(store_dir), passphrase="old-pass")
    assert again.get("a") == "1"


# --------------------------------------------------------------------------- #
# 4. ai_management 终态集二次定义
# --------------------------------------------------------------------------- #
def test_terminal_goal_states_not_shadowed(monkeypatch):
    from src.gateway.ai_management import AIStateManager

    # 归档口径（含 interrupted 等）与 completed_at 口径（三态）分开。
    assert "interrupted" in AIStateManager._TERMINAL_GOAL_STATES
    assert "completed_unattributed" in AIStateManager._TERMINAL_GOAL_STATES
    assert AIStateManager._COMPLETED_AT_GOAL_STATES == frozenset(
        {"completed", "failed", "cancelled"})

    entry = {"state": "interrupted"}
    AIStateManager._stamp_goal_completed_at(entry)
    assert "completed_at" not in entry
    entry = {"state": "completed"}
    AIStateManager._stamp_goal_completed_at(entry)
    assert entry["completed_at"] > 0

    # 归档候选筛选认 interrupted：17 个 interrupted、热集上限 16 → 归档最旧 1 个。
    monkeypatch.setenv("JARVIS_GOALS_MAX_ACTIVE", "16")
    manager = object.__new__(AIStateManager)
    snapshot = {
        f"g{i}": {"state": "interrupted", "created_at": float(i)}
        for i in range(17)
    }
    assert manager._select_archive_candidates(snapshot) == ["g0"]


# --------------------------------------------------------------------------- #
# 5. team_service 派活闭包默认参绑定（原 collaboration，第七批迁入）
# --------------------------------------------------------------------------- #
class _EchoProvider:
    def generate_with_retry(self, prompt, **kwargs):
        return f"OUT({prompt})"


class _FakeTeamStore:
    def __init__(self):
        self.failed = []
        self.completed = []
        self.blocked = []

    def create_task(self, **kwargs):
        return {"task_id": "t1"}

    def ensure_member(self, role, agent_id=None):
        pass

    def record_message(self, **kwargs):
        pass

    def list_tasks(self, **kwargs):
        return []

    def fail_task(self, task_id, error):
        self.failed.append((task_id, error))

    def complete_task(self, task_id, **kwargs):
        self.completed.append((task_id, kwargs))

    def block_task(self, task_id, error, **kwargs):
        self.blocked.append((task_id, error))


def test_collaboration_late_thread_does_not_pollute_retry_outcome():
    from src.ai.team_service import TeamService

    store = _FakeTeamStore()
    service = TeamService(provider=_EchoProvider(), store=store)
    _ = service.manager_id
    worker = service._members["researcher"]

    calls = {"n": 0}
    lock = threading.Lock()

    def fake_execute(task, **kwargs):
        with lock:
            calls["n"] += 1
            n = calls["n"]
        if n == 1:
            # 第一轮超时（timeout=0.05）后晚归，返回 completed。
            time.sleep(0.25)
            return {"status": "completed", "result": "late"}
        # 重试轮在晚归之后才返回空结果：若闭包按变量捕获 outcome，
        # 晚归的 completed 会写进重试轮 dict，被误判为重试成功。
        time.sleep(0.35)
        return {}

    worker.execute = fake_execute
    result = service.dispatch("principal-1", "researcher", "job",
                              timeout=0.05)
    assert result["status"] == "accepted"
    deadline = time.time() + 5
    while time.time() < deadline and not (store.failed or store.completed):
        time.sleep(0.02)
    assert store.completed == []
    assert len(store.failed) == 1


# --------------------------------------------------------------------------- #
# 6. alerts AlertThreshold
# --------------------------------------------------------------------------- #
def test_alert_threshold_single_definition_and_roundtrip():
    from src.observability.alerts.models import (
        Alert, AlertRule, AlertSeverity, AlertThreshold, AlertType,
    )

    source = (REPO / "src/observability/alerts/models.py").read_text(
        encoding="utf-8")
    assert source.count("class AlertThreshold") == 1

    threshold = AlertThreshold(
        operator="gte", value=90.0, duration=60.0, timeout=300.0)
    assert threshold.check(95.0) is True
    assert threshold.check(10.0) is False
    assert AlertThreshold.from_dict(threshold.to_dict()) == threshold

    alert = Alert(
        id="a1", alert_type=AlertType.METRIC_THRESHOLD, name="cpu",
        severity=AlertSeverity.HIGH, message="hot", source="test",
        metric_name="cpu_pct", threshold=threshold)
    restored = Alert.from_dict(alert.to_dict())
    assert restored.threshold == threshold

    no_threshold = Alert.from_dict({**alert.to_dict(), "threshold": None})
    assert no_threshold.threshold is None

    rule = AlertRule(
        id="r1", name="cpu", description="", alert_type=AlertType.CUSTOM,
        metric_name="cpu_pct", threshold=threshold)
    assert AlertRule.from_dict(rule.to_dict()).threshold == threshold


# --------------------------------------------------------------------------- #
# 7. account_settings Optional
# --------------------------------------------------------------------------- #
def test_account_settings_optional_annotation_resolves():
    from src.gateway import account_settings

    hints = typing.get_type_hints(account_settings.idle_lock_timeout_seconds)
    assert hints["return"] == typing.Optional[int]


# --------------------------------------------------------------------------- #
# 8. voice/providers LocalSttProvider 只剩一份
# --------------------------------------------------------------------------- #
def test_local_stt_provider_defined_once(monkeypatch):
    source = (REPO / "src/voice/providers.py").read_text(encoding="utf-8")
    assert source.count("class LocalSttProvider") == 1
    from src.voice import providers

    monkeypatch.setattr(providers, "configured_provider", lambda kind: "local")
    assert isinstance(providers.get_stt_provider(),
                      providers.LocalSttProvider)


# --------------------------------------------------------------------------- #
# 9. ops_console or True 死分支
# --------------------------------------------------------------------------- #
def test_ops_console_add_budget_patch(tmp_path, monkeypatch):
    from src.ai import budget as budget_mod
    from src.ai import ops_console as ops

    source = (REPO / "src/ai/ops_console.py").read_text(encoding="utf-8")
    assert "or True" not in source

    captured = {}
    monkeypatch.setattr(
        budget_mod, "get_employee_budget",
        lambda bot_id: {"policy": {"max_cost": 5.0}})
    monkeypatch.setattr(
        budget_mod, "set_employee_budget",
        lambda bot_id, patch: captured.update(patch) or {"ok": True})
    monkeypatch.setattr(ops, "_audit", lambda *a, **k: None)
    store = ops.OpsStateStore(tmp_path / "ops.json")
    result = ops.control_bot("bot-a", "add_budget", amount=10.0, store=store)
    assert captured == {"cost_cap": 15.0}
    assert result["budget"] == {"ok": True}
