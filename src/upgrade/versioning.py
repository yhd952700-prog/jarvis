"""Version discovery and comparison.

``src/version.py`` (``APP_VERSION``) is the single source of truth and wins
whenever it exists in the application tree — source checkout and installed
payload both ship it, so the running code and the upgrade logic cannot drift.
``pyproject.toml`` and ``JARVIS_RELEASE.json`` are packaging projections kept
for older trees; installed distribution metadata is the last resort. It is
never guessed: if all of them are missing the caller gets a
``VersionReadError`` and the user is told checking is impossible.

Judgement (invalid-version refusal, source priority
with per-source validation, per-source shape gates,
is-newer selection) sole authority is the TS core
``sidecar/src/upgrade-version-judgement.ts`` (IPC
``upgrade.version``, global_legacy envelope — this
module does not touch account/Space); the former
Python judgement was deleted (dual-engine 256A).
This module is a thin adapter probing in the old
order (Path joins, is_file, read_text, the
APP_VERSION regex extraction, tomllib/json parsing,
packaging Version parsing/comparison, importlib
metadata lookup), typed facts (existence, shape and
parse-success/error-kind booleans) cross IPC,
version strings/file contents/paths/exception text
never cross IPC and are refilled locally, and a
core outage fails closed.
"""

from __future__ import annotations
from src.common.atomic_write import load_json_file, read_bounded_text

import json
import re
import tomllib
from importlib import metadata
from pathlib import Path
from typing import Any, Optional, Tuple

from packaging.version import InvalidVersion, Version

from .errors import VersionReadError


def _judge(params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import upgrade_version_judgement as contract

    return contract.judge("upgrade_version_judgement", params)


def _probe_parse(text: Any):
    # str/strip/Version probe in the old order; only
    # InvalidVersion is caught, exactly as before.
    try:
        version = Version(str(text).strip())
    except InvalidVersion as exc:
        return {"invalid": True}, None, exc, None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        return {"probe_error": True}, None, None, exc
    return {}, version, None, None


def parse_version(text: str, *, context: str = "版本号") -> Version:
    facts, version, cause, probe_exc = _probe_parse(text)
    verdict = _judge({"op": "parse", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "error_invalid":
        raise VersionReadError(f"{context}无效：{text!r}") from cause
    if action == "ok":
        return version
    raise VersionReadError("版本判定核心返回无效结果")


_APP_VERSION_RE = re.compile(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)


def _probe_src(app_root: Any):
    try:
        module = app_root / "src" / "version.py"
        is_file = bool(module.is_file())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        return {"probe_error": True}, None, exc
    facts: dict[str, Any] = {"is_file": is_file}
    if not is_file:
        return facts, None, None
    try:
        text = read_bounded_text(module)
    except (OSError, UnicodeDecodeError):
        facts["read_caught"] = True
        return facts, None, None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    try:
        match = _APP_VERSION_RE.search(text)
        matched = bool(match)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    facts["match"] = matched
    if not matched:
        return facts, None, None
    try:
        value = match.group(1).strip()
        facts["value_truthy"] = bool(value)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    return facts, value, None


def _read_src_version(app_root: Path) -> Optional[str]:
    """Read ``APP_VERSION`` from ``<app_root>/src/version.py``.

    只读源码文本、不 import：升级检查可能在别的安装树上下文中运行，
    import 会把"正在运行的进程版本"和"被检查的树"混为一谈。
    """
    facts, value, probe_exc = _probe_src(app_root)
    verdict = _judge({"op": "read_src", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "value":
        return value
    if action == "none":
        return None
    raise VersionReadError("版本判定核心返回无效结果")


def _probe_stripped_value(value: Any, facts: dict[str, Any]):
    # Old shape: value.strip() if isinstance(value, str)
    # and value.strip() else None -- strip is probed
    # twice on the value path, in the old order.
    try:
        is_str = isinstance(value, str)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return None, exc
    facts["value_is_str"] = is_str
    if not is_str:
        return None, None
    try:
        truthy = bool(value.strip())
        facts["strip_truthy"] = truthy
        if not truthy:
            return None, None
        return value.strip(), None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return None, exc


def _probe_pyproject(version_file: Any):
    try:
        data = tomllib.loads(read_bounded_text(version_file))
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return {"caught": True}, None, None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        return {"probe_error": True}, None, exc
    facts: dict[str, Any] = {}
    try:
        project = data.get("project")
        is_dict = isinstance(project, dict)
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    facts["project_is_dict"] = is_dict
    if not is_dict:
        return facts, None, None
    try:
        value = project.get("version")
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    stripped, probe_exc = _probe_stripped_value(value, facts)
    return facts, stripped, probe_exc


def _read_pyproject(version_file: Path) -> Optional[str]:
    facts, value, probe_exc = _probe_pyproject(version_file)
    verdict = _judge({"op": "read_pyproject", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "value":
        return value
    if action == "none":
        return None
    raise VersionReadError("版本判定核心返回无效结果")


def _probe_release(app_root: Any):
    try:
        marker = app_root / "JARVIS_RELEASE.json"
        is_file = bool(marker.is_file())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        return {"probe_error": True}, None, exc
    facts: dict[str, Any] = {"is_file": is_file}
    if not is_file:
        return facts, None, None
    try:
        data = load_json_file(marker)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        facts["caught"] = True
        return facts, None, None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    try:
        is_dict = isinstance(data, dict)
        facts["data_is_dict"] = is_dict
        value = data.get("version") if is_dict else None
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["probe_error"] = True
        return facts, None, exc
    stripped, probe_exc = _probe_stripped_value(value, facts)
    return facts, stripped, probe_exc


def _read_release_marker(app_root: Path) -> Optional[str]:
    facts, value, probe_exc = _probe_release(app_root)
    verdict = _judge({"op": "read_release", **facts})
    action = verdict.get("action")
    if action == "raise_probe":
        raise probe_exc  # type: ignore[misc]
    if action == "value":
        return value
    if action == "none":
        return None
    raise VersionReadError("版本判定核心返回无效结果")


_CONTEXTS = {
    "src": "src/version.py 版本号",
    "pyproject": "pyproject.toml 版本号",
    "release": "JARVIS_RELEASE.json 版本号",
    "metadata": "已安装包版本号",
}


def read_current_version(app_root: str | Path) -> Tuple[str, str]:
    """Return ``(version, source)`` for the application at ``app_root``.

    Raises ``VersionReadError`` rather than returning a fabricated fallback.
    """
    facts: dict[str, Any] = {"op": "read_current"}
    values: dict[str, Any] = {}
    probe_excs: dict[str, Any] = {}
    parse_cause: Any = None
    metadata_cause: Any = None
    root: Any = None
    root_ok = False

    def probe_parse(stage: str, value: Any) -> None:
        nonlocal parse_cause
        parse_facts, _version, cause, probe_exc = _probe_parse(value)
        facts["parse"] = parse_facts
        parse_cause = cause
        if probe_exc is not None:
            probe_excs[stage] = probe_exc

    try:
        root = Path(app_root)
        root_ok = True
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["root_probe_error"] = True
        probe_excs["root"] = exc
    if root_ok:
        src_facts, src_value, src_exc = _probe_src(root)
        facts["src"] = src_facts
        values["src"] = src_value
        if src_exc is not None:
            probe_excs["src"] = src_exc
        elif src_facts.get("value_truthy"):
            probe_parse("src", src_value)
        else:
            _probe_fallbacks(
                facts, values, probe_excs, probe_parse, root,
            )
            metadata_cause = values.pop("_metadata_cause", None)
    verdict = _judge(facts)
    action = verdict.get("action")
    stage = verdict.get("stage")
    if action == "raise_probe":
        raise probe_excs[stage]  # type: ignore[misc]
    if action == "error_invalid":
        raise VersionReadError(
            f"{_CONTEXTS[stage]}无效：{values[stage]!r}"
        ) from parse_cause
    if action == "error_metadata":
        raise VersionReadError(
            f"无法确定当前版本：{root} 下没有 pyproject.toml / JARVIS_RELEASE.json，"
            "且未安装 jarvis-ai-os 包"
        ) from metadata_cause
    if action == "source":
        return values[stage], verdict["source"]
    raise VersionReadError("版本判定核心返回无效结果")


def _probe_fallbacks(facts, values, probe_excs, probe_parse, root):
    # Probe sequencing short-circuits exactly where the
    # old code did; the TS core selects the verdict.
    try:
        pyproject = root / "pyproject.toml"
        is_file = bool(pyproject.is_file())
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["pyproject_file"] = {"probe_error": True}
        probe_excs["pyproject_file"] = exc
        return
    facts["pyproject_file"] = {"is_file": is_file}
    if is_file:
        py_facts, py_value, py_exc = _probe_pyproject(pyproject)
        facts["pyproject"] = py_facts
        values["pyproject"] = py_value
        if py_exc is not None:
            probe_excs["pyproject"] = py_exc
            return
        if py_facts.get("strip_truthy"):
            probe_parse("pyproject", py_value)
            return
    rel_facts, rel_value, rel_exc = _probe_release(root)
    facts["release"] = rel_facts
    values["release"] = rel_value
    if rel_exc is not None:
        probe_excs["release"] = rel_exc
        return
    if rel_facts.get("strip_truthy"):
        probe_parse("release", rel_value)
        return
    try:
        value = metadata.version("jarvis-ai-os")
    except metadata.PackageNotFoundError as exc:
        facts["metadata"] = {"missing": True}
        values["_metadata_cause"] = exc
        return
    except BaseException as exc:  # noqa: BLE001 - old-order probe
        facts["metadata"] = {"probe_error": True}
        probe_excs["metadata"] = exc
        return
    facts["metadata"] = {}
    values["metadata"] = value
    probe_parse("metadata", value)


def is_newer(candidate: str, current: str) -> bool:
    cand_facts, cand_version, cand_cause, cand_exc = _probe_parse(candidate)
    facts: dict[str, Any] = {"op": "is_newer", "candidate": cand_facts}
    cur_cause: Any = None
    cur_exc: Any = None
    comparison: Any = None
    comparison_exc: Any = None
    if not cand_facts:
        cur_facts, cur_version, cur_cause, cur_exc = _probe_parse(current)
        facts["current"] = cur_facts
        if not cur_facts:
            try:
                comparison = cand_version > cur_version
            except BaseException as exc:  # noqa: BLE001 - probe
                facts["comparison_probe_error"] = True
                comparison_exc = exc
    verdict = _judge(facts)
    action = verdict.get("action")
    stage = verdict.get("stage")
    if action == "raise_probe":
        raise {
            "candidate": cand_exc,
            "current": cur_exc,
            "comparison": comparison_exc,
        }[stage]  # type: ignore[misc]
    if action == "error_invalid":
        if stage == "candidate":
            raise VersionReadError(
                f"版本号无效：{candidate!r}") from cand_cause
        raise VersionReadError(
            f"版本号无效：{current!r}") from cur_cause
    if action == "ok":
        return comparison
    raise VersionReadError("版本判定核心返回无效结果")
