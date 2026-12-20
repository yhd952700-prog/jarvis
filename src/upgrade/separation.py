"""程序 / 数据分离核查（升级制度任务书：用户数据不放安装器覆盖目录）。

安装版布局是程序 ``D:\\Jarvis`` 与数据 ``D:\\JarvisData`` 分离、卸载
``uninsneveruninstall``；便携/开发形态数据在 ``<app>/data``，靠
``protected_paths`` 保证升级包写不到、旧文件清理删不到。本模块把这条
制度变成可审计的核查 + apply 前 fail-closed 门：

* 数据目录 == 程序目录、或程序目录在数据目录内：不合格（覆盖安装会
  冲掉数据，或数据备份把程序一起卷走）；
* 数据目录在程序目录内：仅当相对路径被 ``protected_paths`` 覆盖
  （便携形态 ``data``）才合格，否则不合格；
* 状态目录 / 备份根在程序目录内：同上，须被 protected 覆盖；
* 数据目录在程序目录外（安装版常态）：合格。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from src.common.path_glob import protected_path_match


def _resolve(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def _rel_within(path: Path, parent: Path) -> Optional[str]:
    try:
        rel = path.relative_to(parent)
    except ValueError:
        return None
    return rel.as_posix()


def _protected(rel: str, patterns: Iterable[str]) -> bool:
    # 委托 wcmatch 唯一权威（src.common.path_glob），与 archive 归档写入/
    # 陈旧清理共用同一出口：旧 fnmatch 整串实现已删（全球扩展第十三批
    # 分片 A），其 ``*`` 跨 ``/`` 会误称 data/a/b.pem 被 ``data/*.pem`` 覆盖。
    return protected_path_match(rel, patterns)


def audit_program_data_separation(
    *,
    app_root: str | Path,
    data_dir: str | Path,
    state_dir: str | Path | None = None,
    backup_root: str | Path | None = None,
    protected_paths: Iterable[str] = (),
) -> Dict[str, Any]:
    """返回 ``{ok, layout, checks, issues}``；issues 非空即不合格。"""
    app = _resolve(app_root)
    data = _resolve(data_dir)
    patterns = tuple(protected_paths)
    checks: List[Dict[str, Any]] = []
    issues: List[str] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})
        if not ok:
            issues.append(f"{name}：{detail}")

    if data == app:
        record("data_dir", False, "数据目录与程序目录相同，覆盖安装会冲掉用户数据")
        layout = "invalid"
    elif _rel_within(app, data) is not None:
        record("data_dir", False, "程序目录位于数据目录内，数据备份/清理会卷走程序文件")
        layout = "invalid"
    else:
        rel = _rel_within(data, app)
        if rel is None:
            record("data_dir", True, f"数据目录在程序目录外：{data}")
            layout = "separated"
        elif _protected(rel, patterns):
            record(
                "data_dir",
                True,
                f"便携形态：数据在程序目录内 {rel}/，已被 protected_paths 覆盖，"
                "升级包写不到、旧文件清理删不到",
            )
            layout = "portable"
        else:
            record(
                "data_dir",
                False,
                f"数据目录在程序目录内（{rel}/）且未被 protected_paths 覆盖，"
                "升级覆盖可能冲掉用户数据",
            )
            layout = "invalid"

    for name, raw in (("state_dir", state_dir), ("backup_root", backup_root)):
        if raw is None:
            continue
        path = _resolve(raw)
        rel = _rel_within(path, app)
        if rel is None:
            record(name, True, f"{name} 在程序目录外：{path}")
        elif _protected(rel, patterns):
            record(name, True, f"{name} 在程序目录内 {rel}/，已被 protected_paths 覆盖")
        else:
            record(
                name,
                False,
                f"{name} 在程序目录内（{rel}/）且未被 protected_paths 覆盖",
            )

    return {
        "ok": not issues,
        "layout": layout,
        "app_root": str(app),
        "data_dir": str(data),
        "checks": checks,
        "issues": issues,
    }
