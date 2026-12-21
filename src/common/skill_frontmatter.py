"""SKILL.md frontmatter 分界+解析唯一权威单出口（python-frontmatter）。

小众成熟开源线 B 分片 B 真装入：python-frontmatter 1.3.0（MIT，
仅依赖已在册的 PyYAML）为分界定位与解析的唯一权威。此前两处
手写同一职责——``gateway/skill_import.split_frontmatter`` 与
``integrations/hermes/skill_draft._frontmatter_shape`` 各写一套
逐行找 ``---`` 分界循环，现均委托本模块，手写分界已删。

产品契约外壳（判定语义仍 JARVIS，不外移）：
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
_FIRST_LINE = re.compile(r"^---[ \t]*$")


@dataclass(frozen=True)
class SkillFrontmatter:
    status: str  # none | empty | error | ok
    data: Optional[Dict[str, Any]] = None
    body: str = ""
    error: Optional[str] = None


def parse_skill_frontmatter(text: Any) -> SkillFrontmatter:
    """Locate + parse a leading YAML frontmatter block (syntax only)."""
    if not isinstance(text, str):
        return SkillFrontmatter(status="none")
    stripped = text.lstrip("\ufeff")
    first_line = stripped.split("\n", 1)[0].rstrip("\r")
    if not _FIRST_LINE.match(first_line):
        return SkillFrontmatter(status="none", body=text)
    try:
        fm, content = _HANDLER.split(stripped)
    except ValueError:
        return SkillFrontmatter(status="none", body=text)
    body = content.strip("\r\n")
    try:
        data = _HANDLER.load(fm)
    except ValueError as exc:
        return SkillFrontmatter(status="error", body=body, error=str(exc))
    except yaml.YAMLError:
        return SkillFrontmatter(
            status="error", body=body,
            error="frontmatter is not valid YAML")
    if data is None:
        return SkillFrontmatter(status="empty", body=body)
    if not isinstance(data, dict):
        return SkillFrontmatter(
            status="error", body=body,
            error="frontmatter must be a YAML mapping")
    return SkillFrontmatter(
        status="ok",
        data={str(key): value for key, value in data.items()},
        body=body,
    )
