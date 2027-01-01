"""Weekly update check on the in-process scheduler.

Default policy is notify-only (never installs). Only when the operator
explicitly sets ``JARVIS_UPGRADE_AUTO=auto`` does the job hand off to
``autoupdate.run_auto_update`` (download+verify, then supervisor
orchestration with backup/stop/apply/migrate/start/health/commit/rollback;
unsigned packages are refused at the policy gate by default).

Registered by ``src/tasks/local_handlers.py`` on the single-instance local
scheduler (the same one that runs heartbeats/reminders). The job:

* runs ``UpgradeManager.check()`` only (no download, no backup, no apply);
* notifies through the existing tray-balloon/console notifier when a newer
  version exists;
* records the last check time/result in ``upgrade-state/last-check.json``;
* re-enqueues itself for the next week with a deterministic job key so a
  scheduler restart does not duplicate or skip the cycle.

Update sources, in priority order:

* ``JARVIS_UPGRADE_RELEASE_DIR`` — local release directory
* ``JARVIS_UPGRADE_MANIFEST_URL`` — HTTP(S) manifest URL
* neither set → the **default source**: the release manifest published with
  the project's GitHub releases (``DEFAULT_MANIFEST_URL``). Set
  ``JARVIS_UPGRADE_NO_DEFAULT_SOURCE=1`` to opt out entirely (then, with no
  env source either, no job is seeded — there is nothing to check).

Nothing here auto-installs. The notification only tells the user a newer
version exists and that they must confirm the upgrade.
"""

from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.common.atomic_write import atomic_write_text
from src.common.upgrade_value import clean_notify_row, judged_delay, judged_interval
from src.tasks.job_blocking import run_job_blocking
from src.tasks.local_scheduler import ACTIVE_STATUSES, LocalScheduler
from src.tasks.reminder_notify import build_default_notifier

from .autoupdate import channel_from_env, policy_from_env, run_auto_update
from .manager import (
    UpgradeConfig,
    UpgradeManager,
    default_state_dir as upgrade_state_dir,
)
from .sources import build_source

UPDATE_CHECK_JOB = "jarvis.upgrade.weekly-check"
UPDATE_CHECK_KEY_PREFIX = "jarvis.upgrade.weekly-check"
CHECK_STATE_SCHEMA = "jarvis.update-check/1"

DEFAULT_INTERVAL_SECONDS = 7 * 24 * 3600
MIN_INTERVAL_SECONDS = 60.0


def update_check_interval_seconds() -> float:
    """``JARVIS_UPDATE_CHECK_INTERVAL`` in seconds (default 7 days, min 60)."""
    raw = os.environ.get("JARVIS_UPDATE_CHECK_INTERVAL")
    if not raw:
        return float(DEFAULT_INTERVAL_SECONDS)
    value = judged_interval(raw)
    if value is None:
        raise ValueError(
            "JARVIS_UPDATE_CHECK_INTERVAL must be a finite number "
            f">= {MIN_INTERVAL_SECONDS:g}s within cap"
        )
    return value


def default_app_root() -> Path:
    """程序根目录（安装树 / 源码仓库），不是用户工作区。

    ``JARVIS_APP_ROOT`` 可显式覆盖（测试与自定义安装用）。**不能**用
    ``JARVIS_WORKSPACE_ROOT``：安装版启动器把它指向 ``<data>/workspace``，
    拿它当程序根会让升级检查错目录。
    """
    raw = os.environ.get("JARVIS_APP_ROOT")
    if raw:
        return Path(raw).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def default_state_dir(app_root: Path | None = None) -> Path:
    raw = os.environ.get("JARVIS_UPGRADE_STATE_DIR")
    if raw:
        return Path(raw).resolve()
    # 与 CLI/管理器共用口径：状态落数据目录，程序目录只读。
    return upgrade_state_dir(app_root or default_app_root())


#: 默认更新源：项目 GitHub 仓库的最新发布清单。运营者发布新版时把
#: ``release-manifest.json`` 作为 release 资产上传，这个固定地址即生效；
#: 清单不存在时检查会如实记 error（不通知、不假报"已是最新"）。
DEFAULT_MANIFEST_URL = (
    "https://github.com/yhd952700-prog/jarvis/releases/latest/download/"
    "release-manifest.json"
)


def default_source_disabled() -> bool:
    return os.environ.get("JARVIS_UPGRADE_NO_DEFAULT_SOURCE", "").strip() in TRUTHY_WORDS


def effective_manifest_url() -> Optional[str]:
    """显式配置优先；都没有时用默认 GitHub 发布清单（可显式退出）。"""
    configured = os.environ.get("JARVIS_UPGRADE_MANIFEST_URL")
    if configured:
        return configured
    if default_source_disabled():
        return None
    return DEFAULT_MANIFEST_URL


def source_configured() -> bool:
    return bool(
        os.environ.get("JARVIS_UPGRADE_RELEASE_DIR")
        or effective_manifest_url()
    )


def build_manager_from_env() -> UpgradeManager:
    app_root = default_app_root()
    release_dir = os.environ.get("JARVIS_UPGRADE_RELEASE_DIR")
    # 优先级：本地发布目录 > 清单 URL（build_source 只许配一个源）。
    # 默认 URL 只在没有本地目录时才轮到，避免"目录 + 默认 URL"双源被拒。
    manifest_url = None if release_dir else effective_manifest_url()
    source = build_source(
        release_dir=Path(release_dir) if release_dir else None,
        manifest_url=manifest_url or None,
        manifest_sha256=os.environ.get("JARVIS_UPGRADE_MANIFEST_SHA256") or None,
    )
    config = UpgradeConfig(
        app_root=app_root,
        # 与 CLI 共用同一套解析：显式参数 > JARVIS_DATA_DIR > 安装树默认
        # （%LOCALAPPDATA%\Jarvis\data）> 便携/开发 <app>/data。
        data_dir=None,
        backup_root=os.environ.get("JARVIS_UPGRADE_BACKUP_ROOT") or None,
        state_dir=default_state_dir(app_root),
        source=source,
        public_key=os.environ.get("JARVIS_UPGRADE_PUBLIC_KEY") or None,
        channel=channel_from_env(),
    )
    return UpgradeManager(config)


def _notify_result_dicts(results: Any) -> List[Dict[str, Any]]:
    if not isinstance(results, (list, tuple)):
        return []
    output: List[Dict[str, Any]] = []
    for result in results:
        if hasattr(result, "as_dict"):
            try:
                result = result.as_dict()
            except Exception:  # noqa: BLE001 - garbage row reads not-ok
                result = None
        output.append(clean_notify_row(result))
    return output


def _write_error_state(
    exc: BaseException, *, next_check_at: str, state_dir: Path | None = None
) -> Dict[str, Any]:
    """Record an unexpected failure without ever claiming 已是最新."""
    state = {
        "schema": CHECK_STATE_SCHEMA,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "trigger": "weekly",
        "status": "error",
        "message": f"无法检查更新：{type(exc).__name__}: {exc}",
        "current_version": None,
        "latest_version": None,
        "notified": False,
        "notify_results": [],
        "next_check_at": next_check_at,
    }
    target = state_dir or default_state_dir()
    target.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        target / "last-check.json",
        json.dumps(state, ensure_ascii=False, indent=2),
    )
    return state


def make_update_check_handler(
    scheduler: LocalScheduler,
    *,
    manager_factory: Optional[Callable[[], UpgradeManager]] = None,
    notifier_factory: Optional[Callable[[], Any]] = None,
    interval_seconds: Optional[float] = None,
) -> Callable[..., Any]:
    """Build the async job handler. Tests inject ``manager_factory``/notifier."""
    base_interval = (
        update_check_interval_seconds()
        if interval_seconds is None else judged_interval(interval_seconds)
    )
    if base_interval is None:
        raise ValueError(
            f"interval_seconds must be finite >= {MIN_INTERVAL_SECONDS:g} within cap")

    async def handler(interval_seconds: Optional[float] = None) -> Dict[str, Any]:  # noqa: A002
        current_interval = (
            base_interval if interval_seconds is None
            else judged_interval(interval_seconds)
        )
        if current_interval is None:
            raise ValueError("interval_seconds must be finite within cap")
        next_run = scheduler.now() + timedelta(seconds=current_interval)
        next_check_at = next_run.isoformat()
        manager: Optional[UpgradeManager] = None
        try:
            manager = (manager_factory or build_manager_from_env)()
            if policy_from_env() == "auto":
                # 运营者显式开启自动更新：查版→下载校验→supervisor 编排
                # （备份/停进程/应用/迁移/启动/健康/提交/失败回滚）。
                # 未签名包默认在策略门拒绝，见 autoupdate.run_auto_update。
                auto = await run_job_blocking(
                    run_auto_update, manager, trigger="weekly-auto"
                )
                manager.annotate_last_check(
                    notified=False,
                    notify_results=[],
                    next_check_at=next_check_at,
                )
                return {
                    "status": (auto.get("check") or {}).get("status", "auto"),
                    "message": auto.get("message", ""),
                    "current_version": (auto.get("check") or {}).get(
                        "current_version"
                    ),
                    "latest_version": auto.get("target_version"),
                    "channel": auto.get("channel"),
                    "policy": auto.get("policy"),
                    "action": auto.get("action"),
                    "notified": False,
                    "next_check_at": next_check_at,
                }
            result = await run_job_blocking(manager.check, trigger="weekly")
            notified = False
            if result.update_available and result.release is not None:
                title = f"贾维斯有新版本 {result.release.version}"
                body = (
                    f"当前版本 {result.current_version}，发现新版本 {result.release.version}。"
                    "请打开贾维斯确认升级；不会自动安装。"
                )
                notifier = (notifier_factory or build_default_notifier)()
                results = await run_job_blocking(notifier.notify, title, body)
                dicts = _notify_result_dicts(results)
                notified = any(item.get("ok") is True for item in dicts)
                manager.annotate_last_check(
                    notified=notified,
                    notify_results=dicts,
                    next_check_at=next_check_at,
                )
            else:
                manager.annotate_last_check(
                    notified=False,
                    notify_results=[],
                    next_check_at=next_check_at,
                )
            return {
                "status": result.status.value,
                "message": result.message,
                "current_version": result.current_version,
                "latest_version": result.latest_version,
                "notified": notified,
                "next_check_at": next_check_at,
            }
        except Exception as exc:  # noqa: BLE001 - record failure, never fake success
            _write_error_state(
                exc,
                next_check_at=next_check_at,
                state_dir=manager.config.state_dir if manager is not None else None,
            )
            return {
                "status": "error",
                "message": f"无法检查更新：{type(exc).__name__}: {exc}",
                "notified": False,
                "next_check_at": next_check_at,
            }
        finally:
            if manager is not None:
                manager.close()
            # Deterministic key: a retry or a restart cannot create a duplicate
            # weekly cycle. max_attempts=1: a failed check is recorded, not retried
            # into a notification storm.
            # 自调度入队走工作线程（Wave 4 P1(a)），不用同步 enqueue 堵事件循环。
            await scheduler.enqueue_async(
                UPDATE_CHECK_JOB,
                run_at=next_run,
                job_key=f"{UPDATE_CHECK_KEY_PREFIX}:{next_check_at}",
                payload={"interval_seconds": current_interval},
                max_attempts=1,
            )

    return handler


def register_update_check_job(
    scheduler: LocalScheduler,
    *,
    manager_factory: Optional[Callable[[], UpgradeManager]] = None,
    notifier_factory: Optional[Callable[[], Any]] = None,
    interval_seconds: Optional[float] = None,
) -> None:
    scheduler.register(
        UPDATE_CHECK_JOB,
        make_update_check_handler(
            scheduler,
            manager_factory=manager_factory,
            notifier_factory=notifier_factory,
            interval_seconds=interval_seconds,
        ),
    )


def seed_update_check_job(
    scheduler: LocalScheduler,
    *,
    manager_factory: Optional[Callable[[], UpgradeManager]] = None,
    notifier_factory: Optional[Callable[[], Any]] = None,
    interval_seconds: Optional[float] = None,
    force: bool = False,
    initial_delay_seconds: float = 0.0,
) -> Optional[int]:
    """Queue the first check once per active cycle (idempotent across restarts)."""
    configured = force is True or manager_factory is not None or source_configured()
    if not configured:
        return None
    for job in scheduler.list_jobs(limit=200):
        if (
            job.get("job_name") == UPDATE_CHECK_JOB
            and job.get("status") in ACTIVE_STATUSES
        ):
            return None
    interval = (
        update_check_interval_seconds()
        if interval_seconds is None else judged_interval(interval_seconds)
    )
    if interval is None:
        raise ValueError("interval_seconds must be finite within cap")
    delay = judged_delay(initial_delay_seconds)
    if delay is None:
        raise ValueError("initial_delay_seconds must be finite >= 0 within cap")
    run_at = scheduler.now() + timedelta(seconds=delay)
    return scheduler.enqueue(
        UPDATE_CHECK_JOB,
        run_at=run_at,
        job_key=f"{UPDATE_CHECK_KEY_PREFIX}:start:{run_at.isoformat()}",
        payload={"interval_seconds": interval},
        max_attempts=1,
    )
