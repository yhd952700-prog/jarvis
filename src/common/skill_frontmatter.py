"""SKILL.md frontmatter 分界+解析唯一权威单出口（python-frontmatter）。

小众成熟开源线 B 分片 B 真装入：python-frontmatter 1.3.0（MIT，
仅依赖已在册的 PyYAML）为分界定位与解析的唯一权威。此前两处
手写同一职责——``gateway/skill_import.split_frontmatter`` 与
``integrations/hermes/skill_draft._frontmatter_shape`` 各写一套
逐行找 ``---`` 分界循环，现均委托本模块，手写分界已删。

产品契约外壳（判定语义归 TS 唯一权威，见下）：
- 只认文档首行恰好 ``---``（BOM 可在前；库默认 ``-{3,}`` 收紧为
  恰好三横线，``----``/前导空行/``...`` 结尾一律不认，fail-closed，
  与 Hermes TS 判定同口径）；
- YAML 读取走硬ened handler：SafeLoader 去 YAML 1.1 bool 解析
  （``name: yes`` 是 slug 字面 "yes"，不被吞成 True），锚点别名
  一律拒绝（别名展开面，旧 skill_import 的 safe_load 放行现治愈）；
- 状态四分：``none``（无/未闭合分界）/ ``empty``（空块）/
  ``error``（畸形 YAML/非映射/别名，error 为不回显原文的类文案）/
  ``ok``（映射）。调用方按各自契约映射，绝不猜测补齐；
- frontmatter 缺失直接 ImportError，绝不回落手写分界（第二权威）。

Judgement sole authority (dual-engine 189A): the frontmatter
verdicts (first-line boundary decision, split-failure mapping,
load-error classification, none/empty/error/ok status and
error-text selection, body-source selection) live ONLY in the
TS core ``sidecar/src/skill-frontmatter-judgement.ts`` (IPC
``skill.frontmatter``, global_legacy envelope); the former
Python judgement in this module was deleted. This module is
now a thin adapter probing in the old order and extracting
typed facts (first-line character-class runs, probe
error-kind codes, data-shape booleans); skill text, YAML
data, body and error text never cross IPC and are refilled
locally. The python-frontmatter/PyYAML hardened parsing
below stays Python data plane. Core unavailable fails
closed -- no frontmatter verdict is fabricated locally.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Optional

import yaml
from frontmatter.default_handlers import YAMLHandler


class _FrontmatterLoader(yaml.SafeLoader):
    """SafeLoader without YAML 1.1 bool resolution (slug words survive)."""


_FrontmatterLoader.yaml_implicit_resolvers = {
    key: [
        (tag, regexp)
        for tag, regexp in resolvers
        if tag != "tag:yaml.org,2002:bool"
    ]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _reject_aliases(node: Any, seen: set) -> None:
    """Fail closed on anchor aliases (alias-expansion surface)."""
    if id(node) in seen:
        raise ValueError("frontmatter aliases are not allowed")
    seen.add(id(node))
    value = getattr(node, "value", None)
    if isinstance(value, list):
        for item in value:
            if isinstance(item, tuple):
                for sub in item:
                    _reject_aliases(sub, seen)
            else:
                _reject_aliases(item, seen)


class _HardenedYAMLHandler(YAMLHandler):
    """python-frontmatter YAML handler, boundary + loader tightened."""

    FM_BOUNDARY = re.compile(r"^---[ \t]*$", re.MULTILINE)

    def load(self, fm: str, **kwargs: Any) -> Any:
        loader = _FrontmatterLoader(fm)
        try:
            node = loader.get_single_node()
            if node is None:
                return None
            _reject_aliases(node, set())
            return loader.construct_document(node)
        finally:
            loader.dispose()


_HANDLER = _HardenedYAMLHandler()
# Boundary judgement lives in the TS core; this pattern is
# kept only to reproduce the old TypeError probe when an
# evil split returns a non-str first line.
_FIRST_LINE = re.compile(r"^---[ \t]*$")


@dataclass(frozen=True)
class SkillFrontmatter:
    status: str  # none | empty | error | ok
    data: Optional[Dict[str, Any]] = None
    body: str = ""
    error: Optional[str] = None


def _judge(phase: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.skill_frontmatter_judgement import judge

    verdict = judge(
        "skill_frontmatter_judgement", {"phase": phase, **params})
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"skill frontmatter probe {source} failed "
            "without a captured error")
    return verdict


def _first_line_runs(first_line: str) -> tuple[list[list[int]], bool]:
    """Character-class runs of the first line as typed facts.

    Classes: 1=dash, 2=space/tab, 0=other. Only the first
    four runs cross; a passing line has at most two runs, so
    capping can never flip the TS verdict. The exact str
    value is read past any subclass __iter__/__str__ override,
    matching what the old regex match saw.
    """
    runs: list[list[int]] = []
    runs_capped = False
    for ch in str.__str__(first_line):
        cls = 1 if ch == "-" else 2 if ch in " \t" else 0
        if runs and runs[-1][0] == cls:
            runs[-1][1] += 1
        elif len(runs) < 4:
            runs.append([cls, 1])
        else:
            runs_capped = True
            break
    return runs, runs_capped


def parse_skill_frontmatter(text: Any) -> SkillFrontmatter:
    """Locate + parse a leading YAML frontmatter block (syntax only)."""
    errors: dict[str, BaseException] = {}
    is_str = isinstance(text, str)
    params: dict[str, Any] = {
        "is_str": is_str, "runs": [], "runs_capped": False}
    stripped: Any = None
    if is_str:
        try:
            stripped = text.lstrip("\ufeff")
            first_line = stripped.split("\n", 1)[0].rstrip("\r")
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            errors["boundary_probe"] = exc
            params["error_source"] = "boundary_probe"
        else:
            if isinstance(first_line, str):
                runs, runs_capped = _first_line_runs(first_line)
                params["runs"] = runs
                params["runs_capped"] = runs_capped
            else:
                try:
                    _FIRST_LINE.match(first_line)
                except BaseException as exc:  # noqa: BLE001
                    errors["boundary_probe"] = exc
                    params["error_source"] = "boundary_probe"
    verdict = _judge("boundary", params, errors)
    if verdict.get("action") == "not_text":
        return SkillFrontmatter(status="none")
    if verdict.get("action") != "proceed":
        return SkillFrontmatter(status="none", body=text)

    classify: dict[str, Any] = {"split_error_kind": 0}
    try:
        fm, content = _HANDLER.split(stripped)
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["split_probe"] = exc
        classify["split_error_kind"] = (
            1 if isinstance(exc, ValueError) else 2)
        _judge("classify", classify, errors)
        return SkillFrontmatter(status="none", body=text)

    body: Any = None
    converted: Any = None
    load_exc: BaseException | None = None
    try:
        body = content.strip("\r\n")
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["strip_probe"] = exc
        classify["strip_error"] = "strip_probe"
    else:
        try:
            data = _HANDLER.load(fm)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["load_probe"] = exc
            load_exc = exc
            if isinstance(exc, ValueError):
                classify["load_error_kind"] = 1
            elif isinstance(exc, yaml.YAMLError):
                classify["load_error_kind"] = 2
            else:
                classify["load_error_kind"] = 3
        else:
            classify["load_error_kind"] = 0
            classify["data_is_none"] = data is None
            classify["data_is_dict"] = isinstance(data, dict)
            if isinstance(data, dict):
                try:
                    converted = {
                        str(key): value
                        for key, value in data.items()}
                except BaseException as exc:  # noqa: BLE001
                    errors["convert_probe"] = exc
                    classify["convert_error"] = "convert_probe"
    verdict = _judge("classify", classify, errors)
    action = verdict.get("action")
    if action == "error":
        source = verdict.get("error_source")
        if source == "load_value_error":
            error = str(load_exc)
        elif source == "yaml_error":
            error = "frontmatter is not valid YAML"
        else:
            error = "frontmatter must be a YAML mapping"
        return SkillFrontmatter(status="error", body=body, error=error)
    if action == "empty":
        return SkillFrontmatter(status="empty", body=body)
    return SkillFrontmatter(status="ok", data=converted, body=body)
