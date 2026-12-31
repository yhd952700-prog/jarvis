"""程序 / 数据分离核查适配层：判定唯一权威在 TS 核心。

安装版布局是程序 ``D:\\Jarvis`` 与数据 ``D:\\JarvisData`` 分离、卸载
``uninsneveruninstall``；便携/开发形态数据在 ``<app>/data``，靠
``protected_paths`` 保证升级包写不到、旧文件清理删不到。本模块把这条
制度变成可审计的核查 + apply 前 fail-closed 门。

判定（数据目录与程序目录相同/包含程序目录不合格、数据在程序目录内
仅 protected 覆盖才便携合格、数据在外 separated、状态目录/备份根在
程序目录内同须 protected 覆盖、layout 只由数据项定、ok 须全项过、
检查序 data/state/backup）已真移植到
``sidecar/src/separation-audit.ts``（Paperclip MIT validator 判定
形式，目录级许可核见 sidecar/NOTICE.md），Python 判定已删除。本模块
只做路径解析、相对路径/protected glob 事实抽取（wcmatch 唯一权威）
与 detail 文案本地回填，经 ``src/dual_engine/separation_audit.py``
调 TS 核心；只进 typed facts（相等/包含/在位/protected 布尔），
路径、相对路径、protected 模式不进 IPC。核心不可用时 fail-closed
报 ok=False / layout=invalid，绝不编造 separated 结论，升级 apply
门据此拒绝。
"""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

from src.common.audit_value import (
    report_dir_or_none,
    separation_verdict_or_none,
    text_or_none,
)
from src.common.path_glob import protected_path_match
from src.dual_engine import separation_audit as _contract
from src.dual_engine.computer import ComputerContractError


def _resolve(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def _judged_path(value) -> Path | None:
    """Bounded path text/Path, else None (garbage never crashes).

    Exact Path only: an evil Path subclass __str__ hook crashed
    the audit instead of reading garbage (separation-check).
    Windows alias segments (ADS colon, CON, trailing dot/space)
    delegate to the path authority; they are a second spelling
    of the same dir on the target platform.
    """
    if type(value) is Path or (
            type(value).__name__ in ("PosixPath", "WindowsPath")
            and type(value).__module__ == "pathlib"):
        value = str(value)
    text = report_dir_or_none(value)
    if text is None:
        return None
    from src.common.path_value import alias_component_or_none
    parts = text.replace("\\", "/").split("/")
    for index, part in enumerate(parts):
        if part in ("", ".", "..", "~"):
            continue
        if index == 0 and len(part) == 2 and part[1] == ":":
            continue  # drive letter
        if alias_component_or_none(part) is None:
            return None
    try:
        return _resolve(text)
    except (OSError, RuntimeError, ValueError):
        return None


_MAX_PATTERNS = 1000


def _judged_patterns(value) -> tuple[str, ...] | None:
    """Protected patterns: bare string is one pattern, never chars.

    Exact bounded container only (a 100k generator/list scanned
    unbounded); patterns are relative globs inside the program
    dir -- absolute, drive, backslash, ``..`` escape and
    secret-shaped patterns are garbage, duplicates collapse.
    """
    if value is None:
        return ()
    if type(value) is str:
        value = (value,)
    if type(value) not in (list, tuple) \
            or len(value) > _MAX_PATTERNS:
        return None
    from src.common.redaction import contains_secret
    out: list[str] = []
    for item in value:
        text = text_or_none(item, cap=4096)
        if not text or text.startswith(("/", "\\")) \
                or "\\" in text or contains_secret(text) \
                or (len(text) >= 2 and text[1] == ":") \
                or any(part == ".." for part in text.split("/")):
            return None
        if text not in out:
            out.append(text)
    return tuple(out)


def _fail_closed(app, data, detail: str) -> dict[str, Any]:
    return {
        "ok": False,
        "layout": "invalid",
        "app_root": str(app) if app is not None else "",
        "data_dir": str(data) if data is not None else "",
        "checks": [{"name": "data_dir", "ok": False,
                    "detail": detail}],
        "issues": [f"data_dir：{detail}"],
    }


def _rel_within(path: Path, parent: Path) -> str | None:
    try:
        rel = path.relative_to(parent)
    except ValueError:
        return None
    return rel.as_posix()


def _protected(rel: str, patterns: Iterable[str]) -> bool:
    # 委托 wcmatch 唯一权威（src.common.path_glob），与 archive 归档写入/
    # 陈旧清理共用同一出口：旧 fnmatch 整串实现已删（全球扩展第十三批
    # 分片 A），其 ``*`` 跨 ``/`` 会误称 data/a/b.pem 被 ``data/*.pem`` 覆盖。
    try:
        return protected_path_match(rel, patterns) is True
    except Exception:
        return False


def _detail(name: str, code: str, path: Path, rel: str | None) -> str:
    """判定 code 本地回填 detail 文案（文案留 Python 单一真相）。"""
    if name == "data_dir":
        if code == "same":
            return "数据目录与程序目录相同，覆盖安装会冲掉用户数据"
        if code == "app_inside_data":
            return "程序目录位于数据目录内，数据备份/清理会卷走程序文件"
        if code == "outside":
            return f"数据目录在程序目录外：{path}"
        if code == "portable_protected":
            return (
                f"便携形态：数据在程序目录内 {rel}/，已被 protected_paths 覆盖，"
                "升级包写不到、旧文件清理删不到"
            )
        return (
            f"数据目录在程序目录内（{rel}/）且未被 protected_paths 覆盖，"
            "升级覆盖可能冲掉用户数据"
        )
    if code == "outside":
        return f"{name} 在程序目录外：{path}"
    if code == "inside_protected":
        return f"{name} 在程序目录内 {rel}/，已被 protected_paths 覆盖"
    return f"{name} 在程序目录内（{rel}/）且未被 protected_paths 覆盖"


def audit_program_data_separation(
    *,
    app_root: str | Path,
    data_dir: str | Path,
    state_dir: str | Path | None = None,
    backup_root: str | Path | None = None,
    protected_paths: Iterable[str] = (),
) -> dict[str, Any]:
    """返回 ``{ok, layout, checks, issues}``；issues 非空即不合格。"""
    app = _judged_path(app_root)
    data = _judged_path(data_dir)
    patterns = _judged_patterns(protected_paths)
    if app is None or data is None or patterns is None:
        return _fail_closed(
            app, data, "分离核查入参不合法，fail-closed 拒绝")
    resolved: dict[str, tuple[Path, str | None]] = {
        "data_dir": (data, _rel_within(data, app)),
    }
    facts: dict[str, Any] = {
        "data_eq_app": data == app,
        "app_within_data": _rel_within(app, data) is not None,
        "data_within_app": resolved["data_dir"][1] is not None,
        "data_protected": (
            _protected(resolved["data_dir"][1], patterns)
            if resolved["data_dir"][1] is not None else False
        ),
    }
    for name, prefix, raw in (
        ("state_dir", "state", state_dir),
        ("backup_root", "backup", backup_root),
    ):
        facts[f"{prefix}_present"] = raw is not None
        if raw is None:
            facts[f"{prefix}_within_app"] = False
            facts[f"{prefix}_protected"] = False
            continue
        path = _judged_path(raw)
        if path is None:
            return _fail_closed(
                app, data, "分离核查入参不合法，fail-closed 拒绝")
        rel = _rel_within(path, app)
        resolved[name] = (path, rel)
        facts[f"{prefix}_within_app"] = rel is not None
        facts[f"{prefix}_protected"] = (
            _protected(rel, patterns) if rel is not None else False
        )
    try:
        verdict = _contract.default_client().call(
            "audit", _contract.GLOBAL_SPACE, facts)
    except ComputerContractError:
        detail = "分离判定核心不可用，fail-closed 拒绝（不编造 separated 结论）"
        return _fail_closed(app, data, detail)
    verdict = separation_verdict_or_none(verdict, list(resolved))
    if verdict is None:
        detail = "分离判定结论不合法，fail-closed 拒绝（不编造 separated 结论）"
        return _fail_closed(app, data, detail)
    checks: list[dict[str, Any]] = []
    issues: list[str] = []
    for check in verdict["checks"]:
        name = check["name"]
        path, rel = resolved[name]
        detail = _detail(name, check["code"], path, rel)
        checks.append({"name": name, "ok": check["ok"], "detail": detail})
        if not check["ok"]:
            issues.append(f"{name}：{detail}")
    return {
        "ok": verdict["ok"],
        "layout": verdict["layout"],
        "app_root": str(app),
        "data_dir": str(data),
        "checks": checks,
        "issues": issues,
    }
