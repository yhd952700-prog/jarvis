"""Post-install self-check: real service startup, databases, key tables.

This runs **after** the new code has been installed and is the gate before the
upgrade is declared successful. Any issue makes the manager roll back
automatically; it is not a suggestion the user has to act on.

The service is verified by *actually starting it* (see
:mod:`src.upgrade.startup_probe`): a sandbox copy of the installed code, a
temporary free port, the full uvicorn lifespan, and a health-endpoint poll.
That catches the failures users hit most -- port already taken, migration error,
missing dependency, lifespan exception -- which an import-only check cannot see.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from ..common.redaction import sanitize_text
from ..common.sqlite_connection import connect_sqlite_readonly
from ..common.upgrade_value import (
    clean_mapping,
    judged_attr_name,
    judged_busy_timeout_ms,
    judged_count,
    judged_data_paths,
    judged_dotted_name,
    judged_expected_tables,
    judged_flag,
    judged_path_text,
    judged_required_text,
)
from .console_contract import FrontendContractError, verify_health_contract, verify_installed
from .dataguard import is_sqlite_file, iter_files, verify_expected_tables
from .startup_probe import StartupCheckConfig, StartupReport, run_startup_check


@dataclass(frozen=True)
class SelfCheckConfig:
    """What the post-install gate checks.

    ``check_service=False`` exists for diagnostics/tests only; the production
    default (``True``) is what makes a broken release roll back.
    """

    service_module: str = "src.gateway.main"
    service_attr: str = "app"
    check_service: bool = True
    busy_timeout_ms: int = 5000
    startup: StartupCheckConfig = field(default_factory=StartupCheckConfig)

    def __post_init__(self) -> None:
        module = judged_dotted_name(self.service_module)
        attr = judged_attr_name(self.service_attr)
        busy = judged_busy_timeout_ms(self.busy_timeout_ms)
        if module is None or attr is None or busy is None:
            raise ValueError("自检配置形状不合法")
        if not isinstance(self.check_service, bool):
            raise ValueError("自检配置形状不合法")
        if not isinstance(self.startup, StartupCheckConfig):
            raise ValueError("自检配置形状不合法")
        object.__setattr__(self, "service_module", module)
        object.__setattr__(self, "service_attr", attr)
        object.__setattr__(self, "busy_timeout_ms", busy)


@dataclass
class SelfCheckIssue:
    kind: str
    path: str
    detail: str

    def __post_init__(self) -> None:
        kind = judged_required_text(self.kind)
        self.kind = kind.strip() if kind else "unknown"
        path = judged_required_text(self.path)
        self.path = path if path else ""
        detail = judged_required_text(self.detail)
        self.detail = detail if detail else ""

    def to_dict(self) -> Dict[str, str]:
        # 构造后篡改同样清洗，容器绝不 repr 骑行。
        kind = judged_required_text(self.kind)
        path = judged_required_text(self.path)
        detail = judged_required_text(self.detail)
        return {
            "kind": kind.strip() if kind else "unknown",
            "path": path if path else "",
            "detail": detail if detail else "",
        }


@dataclass
class SelfCheckReport:
    ok: bool
    service_checked: bool = False
    service_ok: bool = False
    service_detail: str = ""
    startup: Optional[StartupReport] = None
    frontend_contract: Dict[str, Any] = field(default_factory=dict)
    databases_checked: int = 0
    tables_checked: int = 0
    issues: List[SelfCheckIssue] = field(default_factory=list)
    checked_at: str = ""

    def __post_init__(self) -> None:
        self.ok = judged_flag(self.ok)
        self.service_checked = judged_flag(self.service_checked)
        self.service_ok = judged_flag(self.service_ok)
        detail = judged_required_text(self.service_detail)
        self.service_detail = detail if detail else ""
        if not isinstance(self.startup, StartupReport):
            self.startup = None
        self.frontend_contract = clean_mapping(self.frontend_contract)
        self.databases_checked = judged_count(self.databases_checked) or 0
        self.tables_checked = judged_count(self.tables_checked) or 0
        self.issues = [i for i in self.issues
                       if isinstance(i, SelfCheckIssue)] \
            if isinstance(self.issues, list) else []
        checked = judged_required_text(self.checked_at)
        self.checked_at = checked if checked else ""

    def to_dict(self) -> Dict[str, Any]:
        startup = None
        if isinstance(self.startup, StartupReport):
            try:
                raw = self.startup.to_dict()
            except Exception:
                raw = {}
            startup = clean_mapping(raw) if isinstance(raw, dict) else {}
            startup["ok"] = judged_flag(startup.get("ok"))
        detail = judged_required_text(self.service_detail)
        checked = judged_required_text(self.checked_at)
        issues = self.issues if isinstance(self.issues, list) else []
        return {
            "ok": judged_flag(self.ok),
            "service_checked": judged_flag(self.service_checked),
            "service_ok": judged_flag(self.service_ok),
            "service_detail": detail if detail else "",
            "startup": startup,
            "frontend_contract": clean_mapping(self.frontend_contract),
            "databases_checked": judged_count(self.databases_checked) or 0,
            "tables_checked": judged_count(self.tables_checked) or 0,
            "issues": [i.to_dict() for i in issues
                       if isinstance(i, SelfCheckIssue)],
            "checked_at": checked if checked else "",
        }


def run_self_check(
    app_root: Path | str,
    data_paths: Iterable[Path],
    *,
    expected_tables: Optional[Dict[str, List[str]]] = None,
    config: Optional[SelfCheckConfig] = None,
) -> SelfCheckReport:
    """Check the installed app without modifying the live installation."""
    if config is None:
        config = SelfCheckConfig()
    if not isinstance(config, SelfCheckConfig):
        raise ValueError("自检配置形状不合法")
    root_text = judged_path_text(app_root)
    judged_paths = judged_data_paths(data_paths)
    expected = judged_expected_tables(expected_tables)
    if root_text is None or judged_paths is None or expected is None:
        raise ValueError("自检入口形状不合法")
    root = Path(root_text)
    report = SelfCheckReport(ok=True, checked_at=datetime.now(timezone.utc).isoformat())

    if config.check_service:
        report.service_checked = True
        startup = run_startup_check(
            root,
            module=config.service_module,
            attr=config.service_attr,
            config=config.startup,
        )
        if not isinstance(startup, StartupReport):
            startup = StartupReport(ok=False, reason="启动探针返回形状不合法")
        report.startup = startup
        report.service_ok = judged_flag(startup.ok)
        reason = judged_required_text(startup.reason) or ""
        health_path = judged_required_text(startup.health_path) or ""
        seconds = startup.startup_seconds
        if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) \
                or seconds != seconds or seconds in (float("inf"), float("-inf")):
            seconds = 0.0
        fallback_note = (
            "；兜底路径只证明路由已挂载，未证明 lifespan/数据库就绪"
            if judged_flag(startup.health_path_is_fallback)
            else ""
        )
        report.service_detail = reason or (
            f"服务已真实启动并通过健康检查（{health_path}，"
            f"{float(seconds):.1f} 秒）{fallback_note}"
        )
        if not report.service_ok:
            report.ok = False
            report.issues.append(
                SelfCheckIssue("service", sanitize_text(str(root)),
                               reason or "服务自检未通过")
            )

    # Front-end/back-end contract gate. A package without the console build
    # output upgrades the service but leaves the browser on the old UI; the
    # service is healthy, so nothing else catches it.
    try:
        verified = verify_installed(root)
        if not isinstance(verified, tuple) or len(verified) != 3:
            raise FrontendContractError("前后端契约校验返回形状不合法，已拒绝放行")
        applicable_raw, stamp, note_raw = verified
        if not isinstance(applicable_raw, bool) or not isinstance(stamp, dict):
            raise FrontendContractError("前后端契约校验返回形状不合法，已拒绝放行")
        applicable = applicable_raw
        note = judged_required_text(note_raw) or ""
        stamp = clean_mapping(stamp)
        report.frontend_contract = {
            "applicable": applicable,
            "checked": applicable,
            "api_contract": stamp.get("api_contract"),
            "frontend_version": stamp.get("frontend_version"),
            "console_files": stamp.get("console_files"),
            "console_fingerprint": stamp.get("console_fingerprint"),
            "note": note,
        }
        if applicable and report.startup is not None and report.service_ok:
            health_body = report.startup.health_body
            if not isinstance(health_body, dict):
                raise FrontendContractError(
                    "运行中的服务健康回包形状不合法，已拒绝放行")
            verify_health_contract(stamp, health_body)
            running = judged_required_text(health_body.get("api_contract"))
            report.frontend_contract["running_api_contract"] = running
    except FrontendContractError as exc:
        report.ok = False
        report.issues.append(
            SelfCheckIssue(
                "frontend_contract", sanitize_text(str(root)), sanitize_text(str(exc))
            )
        )

    paths = [Path(path) for path in judged_paths]
    for path in iter_files(paths):
        if not is_sqlite_file(path):
            continue
        report.databases_checked += 1
        try:
            conn = connect_sqlite_readonly(
                    path, busy_timeout_ms=config.busy_timeout_ms)
            try:
                # ``SELECT 1`` is a constant expression: some SQLite builds
                # never touch the file while preparing it, so a corrupt
                # database passed the gate as healthy. Read the schema instead
                # -- that forces page 1 to be parsed on every build.
                conn.execute("SELECT count(*) FROM sqlite_master")
            finally:
                conn.close()
        except sqlite3.Error as exc:
            report.ok = False
            report.issues.append(
                SelfCheckIssue(
                    "sqlite",
                    sanitize_text(str(path)),
                    sanitize_text(f"数据库无法打开：{exc}"),
                )
            )

    if expected:
        table_issues = verify_expected_tables(
            paths, expected, busy_timeout_ms=config.busy_timeout_ms
        )
        report.tables_checked = sum(len(tables) for tables in expected.values())
        if table_issues:
            report.ok = False
            for issue in table_issues:
                report.issues.append(
                    SelfCheckIssue(
                        issue.kind, sanitize_text(issue.path), sanitize_text(issue.detail)
                    )
                )

    return report
