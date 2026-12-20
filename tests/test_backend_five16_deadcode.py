"""backend-five16 分片 B：重复面/死码十查收敛等价与负测。

口径：唯一权威身份/源码断言先红后绿；行为断言基线与收敛后同绿。
十查（动态反射/配置/插件/事件/路由/迁移/外部/Worker/定时/构建）：
- 真死私有函数仅 safe_math._eval_*（simpleeval 反射分派），保留；
- tasks.local_handlers 四个 register/seed 导入经 globals() 字符串
  动态注册（OptionalJobGroupSpec），保留不删；
- gateway.workbench 未用导入属 Space 面（分片 A），不碰。
刻意分离：dual_engine supervisor_transport/envelope_space_id（Space
信封+绑路由）、approvals/approvals_center 判定（PC 核销面分片 C）、
_validated_space_id/_owners_for/_visible_accounts/_require_self/
_is_owner/_org_viewer（账号/Space 判定）、a2a 系 load_state 与
host_command/kernels reload、totp/voiceprint _get_record（绑模块
全局）、integrations _default_center（懒导入避冷导入）、
permission_center（PC 面）均保留。
"""

from __future__ import annotations

import os
import re
import sqlite3
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ _time
def test_time_aliases_single_authority():
    from src._time import (
        local_now_iso_ms,
        utc_now_iso_aware,
        utc_now_iso_aware_seconds,
    )
    from src.ai import preview_server, tools_local
    from src.model_hub import store as model_hub_store
    from src.selfmod import evidence, gates, service as selfmod_service
    from src.selfupgrade import manifest
    from src.tasks import checkpoint

    assert model_hub_store.utc_now_iso is utc_now_iso_aware
    assert selfmod_service._utc_now is utc_now_iso_aware
    assert checkpoint._utc_now_iso is utc_now_iso_aware
    assert evidence._utc_now is utc_now_iso_aware_seconds
    assert gates._utc_now is utc_now_iso_aware_seconds
    assert manifest.utc_now is utc_now_iso_aware_seconds
    assert preview_server._now_iso is local_now_iso_ms
    assert tools_local._now_iso is local_now_iso_ms
    # 行为：aware 全精度 / 秒精度 / 本地毫秒三格式互不混用
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+\+00:00",
        model_hub_store.utc_now_iso())
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00", manifest.utc_now())
    assert re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}",
        preview_server._now_iso())


# --------------------------------------------------------------- file hash
def test_sha256_file_wrappers_single_authority():
    from src.cli import backup_commands
    from src.common.file_hash import sha256_file
    from src.gateway import skill_install, skill_runtime
    from src.upgrade import downloader

    assert backup_commands._sha256_file is sha256_file
    assert skill_install._sha256_file is sha256_file
    assert skill_runtime._sha256_file is sha256_file
    assert skill_runtime.sha256_file is sha256_file
    assert downloader._sha256_file is sha256_file


# ----------------------------------------------------------------- desktop
def test_desktop_no_window_flags_single_authority():
    from src.desktop import about, desktop_shortcut, firewall, service
    from src.desktop._platform import no_window_flags

    assert about._no_window_flags is no_window_flags
    assert desktop_shortcut._no_window_flags is no_window_flags
    assert firewall._no_window_flags is no_window_flags
    assert service._no_window_flags is no_window_flags
    if os.name != "nt":
        assert no_window_flags() == 0


# -------------------------------------------------------------- data paths
def test_data_dir_and_repo_root_single_authority(monkeypatch):
    from src.common.data_paths import data_dir_or_default, repo_root
    from src.desktop import window_icon
    from src.gateway import a2a, status
    from src.upgrade import startup_migration

    assert a2a._data_dir is data_dir_or_default
    assert status._data_dir is data_dir_or_default
    assert window_icon.app_root is repo_root
    assert startup_migration.repo_root is repo_root
    assert repo_root() == ROOT
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_DATA_DIR", raising=False)
    assert isinstance(data_dir_or_default(), Path)


# --------------------------------------------------------- knowledge clean
def test_knowledge_clean_single_authority():
    from src.ai.knowledge import memory, service

    assert memory._clean_optional("  x  ", "f") == "x"
    assert memory._clean_optional(None, "f") == ""
    with pytest.raises(service.KnowledgeError):
        memory._clean_optional("x" * 201, "f")
    src = (ROOT / "src/ai/knowledge/memory.py").read_text(encoding="utf-8")
    assert "return _clean_identifier(value, field, limit)" in src


# ------------------------------------------------------------- hermes flag
def test_hermes_enabled_flags_use_env_flag(monkeypatch):
    from src.integrations.hermes import (
        bounded_memory,
        skill_draft,
        text_sanitize,
    )

    for mod, fn in (
        (bounded_memory, bounded_memory.memory_enabled),
        (skill_draft, skill_draft.skill_draft_enabled),
        (text_sanitize, text_sanitize.text_sanitize_enabled),
    ):
        monkeypatch.delenv(mod.ENABLED_ENV, raising=False)
        assert fn() is True
        for off in ("0", "false", "NO", " off "):
            monkeypatch.setenv(mod.ENABLED_ENV, off)
            assert fn() is False
        monkeypatch.setenv(mod.ENABLED_ENV, "1")
        assert fn() is True
        src = Path(mod.__file__).read_text(encoding="utf-8")
        assert "_OFF_VALUES" not in src
        assert "env_flag(ENABLED_ENV)" in src


# ---------------------------------------------------------------- singleton
def test_singleton_mixin_single_authority():
    from src.common.dot_path import MISSING, _Missing
    from src.common.singleton import SingletonMixin
    from src.config_manager import ConfigManager
    from src.gateway.ai_management import AIStateManager
    from src.gateway.projects import ProjectStore

    for cls in (AIStateManager, ProjectStore, ConfigManager, _Missing):
        assert issubclass(cls, SingletonMixin)
        assert "__new__" not in cls.__dict__
    assert _Missing() is MISSING
    assert bool(MISSING) is False
    assert ProjectStore() is ProjectStore()


# ------------------------------------------------------------- sqlite close
def test_sqlite_close_mixin_adopters():
    from src.ai.distill import ExampleStore
    from src.ai.distill_finetune import FineTuneJobStore
    from src.automation.confirm import SqliteConfirmationBroker
    from src.avatar_state.persistence import AvatarStateStore
    from src.common.sqlite_store import SqliteCloseMixin
    from src.knowledge.vector_store import PersistentVectorStore
    from src.model_hub.store import ModelHubStore
    from src.selfmod.ledger import SelfModLedger
    from src.tasks.local_scheduler import LocalScheduler
    from src.tasks.reminders import ReminderStore
    from src.upgrade.ledger import UpgradeLedger

    for cls in (ExampleStore, FineTuneJobStore, SqliteConfirmationBroker,
                AvatarStateStore, PersistentVectorStore, ModelHubStore,
                SelfModLedger, LocalScheduler, ReminderStore, UpgradeLedger):
        assert issubclass(cls, SqliteCloseMixin), cls
        assert "close" not in cls.__dict__, cls

    class _Probe(SqliteCloseMixin):
        def __init__(self):
            self._lock = threading.Lock()
            self._conn = sqlite3.connect(":memory:")

    probe = _Probe()
    probe.close()
    assert probe._conn is None
    probe.close()  # 幂等：二次关闭不抛


def test_calendar_connect_mixin():
    from src.calendar_ledger.calendar_store import CalendarStore
    from src.calendar_ledger.ledger import LedgerStore
    from src.common.sqlite_store import SqlitePathConnectMixin

    for cls in (CalendarStore, LedgerStore):
        assert issubclass(cls, SqlitePathConnectMixin), cls
        assert "_connect" not in cls.__dict__, cls


# -------------------------------------------------------------------- stop
def test_stoppable_thread_mixin():
    from src.common.disk_pressure import DiskPressureMonitor
    from src.common.thread_stop import StoppableThreadMixin
    from src.gateway.memory_watchdog import MemoryWatchdog

    for cls in (DiskPressureMonitor, MemoryWatchdog):
        assert issubclass(cls, StoppableThreadMixin), cls
        assert "stop" not in cls.__dict__, cls

    class _Probe(StoppableThreadMixin):
        def __init__(self):
            self._stop = threading.Event()
            self._thread = None
            self.interval_s = 0.01

    probe = _Probe()
    probe.stop()
    assert probe._stop.is_set()


# --------------------------------------------------------------------- hwm
def test_hwm_save_mixin(tmp_path):
    from src.security.audit_logger import CryptoAuditLogger
    from src.security.audit_policy import AuditKernel
    from src.security.hwm_counter import HwmSaveMixin

    for cls in (CryptoAuditLogger, AuditKernel):
        assert issubclass(cls, HwmSaveMixin), cls
        assert "_save_hwm" not in cls.__dict__, cls
        assert "_load_hwm" not in cls.__dict__, cls

    class _Probe(HwmSaveMixin):
        def __init__(self, path):
            self._hwm_path = str(path)
            self._entries_ever_written = 7
            self._lock = threading.Lock()

    path = tmp_path / "hwm.json"
    probe = _Probe(path)
    probe._save_hwm()
    assert probe._entries_ever_written == 7
    assert path.exists()


# --------------------------------------------------------------------- ids
def test_new_uuid_single_authority():
    from src.common.ids import new_uuid
    from src.integrations import orm_models
    from src.kernels.event import create_correlation_id
    from src.kernels.execution import _journal
    from src.model_hub import service as model_hub_service

    assert orm_models.gen_uuid is new_uuid
    assert create_correlation_id is new_uuid
    assert _journal.new_execution_id is new_uuid
    assert model_hub_service._new_id is new_uuid
    assert re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
        new_uuid())


# ---------------------------------------------------------------- listeners
def test_remove_listener_mixin():
    from src.common.listeners import ListenerRegistryMixin
    from src.compliance.registry import ComplianceRegistry
    from src.security.rate_limit import RateLimitManager

    for cls in (ComplianceRegistry, RateLimitManager):
        assert issubclass(cls, ListenerRegistryMixin), cls
        assert "remove_listener" not in cls.__dict__, cls

    class _Probe(ListenerRegistryMixin):
        def __init__(self):
            self._listeners = []

    probe = _Probe()
    cb = lambda event: None  # noqa: E731
    probe._listeners.append(cb)
    assert probe.remove_listener(cb) is True
    assert probe.remove_listener(cb) is False


# ------------------------------------------------------------ unused imports
def test_unused_imports_removed_dynamic_kept():
    conv = (ROOT / "src/ai/conversation_store.py").read_text(encoding="utf-8")
    assert "\nimport re\n" not in conv
    mh = (ROOT / "src/model_hub/store.py").read_text(encoding="utf-8")
    assert "import hidden_repo_store_path, repo_root" not in mh
    dl = (ROOT / "src/upgrade/downloader.py").read_text(encoding="utf-8")
    assert "\nimport hashlib\n" not in dl
    # 动态注册面保留：globals() 字符串解析的四个名字必须仍在模块命名空间
    from src.tasks import local_handlers

    for name in ("register_system_jobs", "seed_system_jobs",
                 "register_update_check_job", "seed_update_check_job"):
        assert callable(getattr(local_handlers, name)), name
