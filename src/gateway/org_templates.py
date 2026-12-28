"""组织架构模板（企业工作台 P3A 收尾）—— 模板是数据，不是代码。

边界
----
* 一套模板 = 一棵节点树 + 岗位节点 + 汇报边，用 JSON 描述；可导入/导出。
* 内置模板随包分发、**只读**：可复制为自定义模板再改；只允许隐藏，不允许真删。
  理由：内置 JSON 在升级时会重新分发，真删会在下次升级被回填；隐藏记在
  ``org_template_prefs``，持久生效且可恢复。自定义模板可改名、改内容、硬删。
* **不预设、不自动套用**：本模块所有路由都只被人类令牌调用（``main.py`` 挂
  ``_require_human``），且不注册任何 Agent 工具；前端打开抽屉时不预选模板、不自动
  预览、不自动写入。
* 套用是一次普通写操作：在同一个事务里追加一版 ``template_apply`` 快照，可回滚。

三种套用模式
------------
* ``subtree``：把模板根建到指定父节点下（父节点为空 = 顶层）。
* ``merge``：模板根映射到锚点节点，其子节点按名称递归匹配；同名同类型合并，
  同名不同类型冲突，无同名新建。
* ``replace``：删除该账号全部节点与任职后，按模板整树重建。

dry-run 与并发
--------------
预览只读，返回 ``preview_token``（账号 + 模板指纹 + base_seq + 模式 + 目标 +
选择集 + 冲突处理的 sha256）。套用必须带回该令牌；服务端重新计算，不一致返回
``409 ORG_TEMPLATE_STALE_PREVIEW``，不写入任何数据。
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import sqlite3
import time
import uuid
from typing import Any, Dict, List, Optional, Sequence, Set

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.common.hash_chain import canonical_json_text as _canonical
from src.common.org_value import org_flag, org_seq, org_sort_order
from . import org
from .account_context import deny
from .policy import principal_may_write

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/org/templates", tags=["org-templates"])

TEMPLATE_KIND = "jarvis.org.template"
TEMPLATE_SCHEMA_VERSION = 1
BUILTIN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "org_templates_builtin")

MAX_TEMPLATE_NODES = 200
MAX_TEMPLATE_DEPTH = 16
MAX_TEMPLATE_JSON = 512 * 1024
MAX_SELECTION = 200

MODES = ("subtree", "merge", "replace")

_builtin_cache: Optional[List[Dict[str, Any]]] = None
# 目录 stamp（文件名+mtime_ns+size）：内置目录缺失/损坏的负结果
# 不再永久缓存，升级补文件或修文件后下次请求即生效；返回深拷贝
# 防调用方改 entry 毒化缓存（cache-sweep 2026-12-26）。
_builtin_stamp: Any = None


# ── 基础工具 ──────────────────────────────────────────────────


def _invalid(message: str) -> HTTPException:
    return deny(422, "ORG_TEMPLATE_INVALID", message)


def _not_found() -> HTTPException:
    return deny(404, "ORG_TEMPLATE_NOT_FOUND", "资源不存在或无权访问")


def _canonical_hash(value: Any) -> str:
    return "sha256:" + hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


# ── 模板校验与规范化（判定唯一权威在 TS 核心）──────────────────
# Judgement lives ONLY in the TS core
# ``sidecar/src/org-template-judgement.ts`` (IPC
# ``org.template``, dual-engine 142A); this adapter
# extracts typed facts in the old evaluation order
# (payload kind/schema, template name/root, node
# tree, node-count cap, industry/description/
# version/sort tail) and refills the cleaned
# template / deny messages locally -- template and
# node names, descriptions and industry text never
# cross IPC, keys and folded sibling names travel
# as equality tokens only. Core unavailable fails
# closed: no verdict is fabricated and nothing is
# stored. The Python judgement formerly here
# (_validate_payload / _canonical_node /
# _clean_name / _clean_text rules) is deleted.

_KEY_FIRST = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
_KEY_REST = _KEY_FIRST | frozenset("_.:-")


def _char_facts(text: str) -> dict[str, Any]:
    first_control = -1
    first_surrogate = -1
    has_newline_tab = False
    for index, char in enumerate(text):
        code = ord(char)
        if first_control < 0 and (
                (code < 0x20 and char not in ("\n", "\r", "\t"))
                or code == 0x7F):
            first_control = index
        if first_surrogate < 0 and 0xD800 <= code <= 0xDFFF:
            first_surrogate = index
        if char in ("\n", "\r", "\t"):
            has_newline_tab = True
    return {
        "first_control": first_control,
        "first_surrogate": first_surrogate,
        "has_newline_tab": has_newline_tab,
    }


class _TemplateFacts:
    """Typed-fact extraction with captured-error replay refs."""

    def __init__(self) -> None:
        self.captured: list[BaseException] = []

    def capture(self, exc: BaseException) -> int:
        self.captured.append(exc)
        return len(self.captured) - 1

    def get(self, obj: Any, key: str):
        try:
            return obj.get(key), None
        except BaseException as exc:  # noqa: BLE001 - replayed by TS order
            return None, self.capture(exc)

    def name_fact(self, value: Any):
        try:
            text = str(value or "")
        except BaseException as exc:  # noqa: BLE001
            return "", {"ref": self.capture(exc), "length": 0,
                        "stripped_empty": True, "first_control": -1,
                        "first_surrogate": -1, "has_newline_tab": False}
        fact = {"ref": None, "length": len(text),
                "stripped_empty": not text.strip()}
        fact.update(_char_facts(text))
        return text, fact

    def text_fact(self, value: Any):
        try:
            text = str(value or "").strip()
        except BaseException as exc:  # noqa: BLE001
            return "", {"ref": self.capture(exc), "length": 0,
                        "first_control": -1, "first_surrogate": -1}
        chars = _char_facts(text)
        return text, {"ref": None, "length": len(text),
                      "first_control": chars["first_control"],
                      "first_surrogate": chars["first_surrogate"]}

    def raise_verdict(self, verdict: dict[str, Any],
                      labels: dict[str, str],
                      lengths: dict[str, int],
                      limits: dict[str, int],
                      node_rows: list[dict[str, Any]]) -> None:
        outcome = verdict.get("outcome")
        if outcome == "ok":
            return
        where = str(verdict.get("where") or "")
        label = labels.get(where, "")
        if outcome == "replay":
            exc = self.captured[int(verdict["ref"])]
            if verdict.get("wrap") == "name":
                if isinstance(exc, HTTPException):
                    raise exc
                raise _invalid(f"{label}不合法：{exc}") from exc
            raise exc
        code = str(verdict.get("code") or "")
        index = verdict.get("index")
        row = node_rows[int(index)] if isinstance(index, int) \
            and 0 <= index < len(node_rows) else {}
        messages = {
            "payload_not_dict": "模板必须是 JSON 对象。",
            "kind_invalid": f"模板 kind 必须是 {TEMPLATE_KIND}。",
            "schema_missing": "模板缺少 schema_version。",
            "schema_version":
                f"只支持 schema_version={TEMPLATE_SCHEMA_VERSION} 的模板。",
            "template_missing": "模板缺少 template 对象。",
            "root_missing": "模板缺少 root 节点。",
            "depth_exceeded": f"模板层级超过 {MAX_TEMPLATE_DEPTH} 层。",
            "node_not_dict": "模板节点必须是对象。",
            "key_invalid": "模板节点 key 只能包含字母、数字、点、"
                           "下划线、冒号与短横线，且不超过 64 字符。",
            "key_duplicate": f"模板节点 key「{row.get('key', '')}」重复。",
            "sibling_duplicate":
                f"同一上级下存在重名节点「{row.get('name', '')}」。",
            "node_kind_invalid":
                f"节点类型「{row.get('kind', '')}」不支持。",
            "children_not_list": "children 必须是数组。",
            "too_many_nodes": f"模板节点数超过 {MAX_TEMPLATE_NODES}。",
            "name_control": f"{label}不合法：{label}包含不允许的"
                            "控制字符，请检查后重试。",
            "name_surrogate": f"{label}不合法：{label}包含无效的"
                              " Unicode 字符，请检查后重试。",
            "name_newline": f"{label}不合法：{label}不能包含换行或"
                            "制表符，请检查后重试。",
            "name_empty": f"{label}不合法：{label}不能为空，"
                          "请填写有效内容。",
            "name_too_long": f"{label}不合法：{label}过长，最多允许 "
                             f"{org.MAX_NAME} 个字符"
                             f"（当前 {lengths.get(where, 0)} 个）。",
            "text_too_long": f"{label}超过 {limits.get(where, 0)} 个字符。",
            "text_control": f"{label}不合法：{label}包含不允许的"
                            "控制字符，请检查后重试。",
            "text_surrogate": f"{label}不合法：{label}包含无效的"
                              " Unicode 字符，请检查后重试。",
        }
        raise _invalid(messages.get(code, "模板不合法。"))


def _clean_name(value: Any, label: str) -> str:
    from src.dual_engine.org_template import judge

    facts = _TemplateFacts()
    text, fact = facts.name_fact(value)
    verdict = judge("validate_name", "", {"fact": fact})
    facts.raise_verdict(verdict, {"name": label},
                        {"name": len(text)}, {}, [])
    return text


def _clean_text(value: Any, label: str, limit: int) -> str:
    from src.dual_engine.org_template import judge

    facts = _TemplateFacts()
    text, fact = facts.text_fact(value)
    verdict = judge("validate_text", "",
                    {"fact": fact, "limit": limit})
    facts.raise_verdict(verdict, {"text": label}, {},
                        {"text": limit}, [])
    return text


def _validate_payload(payload: Any) -> dict[str, Any]:
    """校验并返回白名单化的模板对象；错误统一 422 ``ORG_TEMPLATE_INVALID``。

    Judgement lives ONLY in the TS core (see the
    adapter note above); this function extracts
    typed facts and refills the cleaned template
    locally. Core unavailable fails closed.
    """
    from src.dual_engine.org_template import judge

    facts = _TemplateFacts()
    payload_is_dict = isinstance(payload, dict)
    kind_ok = False
    kind_ref = None
    schema: dict[str, Any] = {"outcome": "caught"}
    template = None
    template_ref = None
    template_name = ""
    template_name_fact: dict[str, Any] = {"ref": None, "length": 0,
                                          "stripped_empty": True,
                                          "first_control": -1,
                                          "first_surrogate": -1,
                                          "has_newline_tab": False}
    template_name_get_ref = None
    root = None
    root_ref = None
    if payload_is_dict:
        try:
            kind_ok = bool(payload.get("kind") == TEMPLATE_KIND)
        except BaseException as exc:  # noqa: BLE001
            kind_ref = facts.capture(exc)
        try:
            # version-check d: exact int fact only; int() truncated
            # 1.9/True/"1" into schema 1 before the TS verdict.
            from src.common.version_value import judged_counter_version
            version_value = judged_counter_version(
                payload.get("schema_version"))
            if version_value is None or version_value > 1000000:
                schema = {"outcome": "caught"}
            else:
                schema = {"outcome": "ok", "value": version_value}
        except (TypeError, ValueError):
            schema = {"outcome": "caught"}
        except BaseException as exc:  # noqa: BLE001
            schema = {"outcome": "replay", "ref": facts.capture(exc)}
        template, template_ref = facts.get(payload, "template")
    template_is_dict = isinstance(template, dict)
    if template_is_dict:
        raw_name, template_name_get_ref = facts.get(template, "name")
        if template_name_get_ref is None:
            template_name, template_name_fact = facts.name_fact(raw_name)
        root, root_ref = facts.get(template, "root")
    root_is_dict = isinstance(root, dict)

    key_tokens: dict[str, int] = {}
    name_tokens: dict[str, int] = {}
    node_facts: list[dict[str, Any]] = []
    node_rows: list[dict[str, Any]] = []
    stopped = False

    def token(table: dict[str, int], value: str) -> int:
        if value not in table:
            table[value] = len(table) + 1
        return table[value]

    def walk(raw: Any, depth: int, sibling_group: int) -> dict[str, Any]:
        nonlocal stopped
        row: dict[str, Any] = {"key": "", "name": "", "kind": "",
                               "description": "", "children": []}
        if depth > MAX_TEMPLATE_DEPTH:
            node_facts.append({"depth": depth, "is_dict": False,
                               "iter_ref": None})
            node_rows.append(row)
            stopped = True
            return row
        if not isinstance(raw, dict):
            node_facts.append({"depth": depth, "is_dict": False,
                               "iter_ref": None})
            node_rows.append(row)
            return row
        fact: dict[str, Any] = {"depth": depth, "is_dict": True,
                                "iter_ref": None,
                                "sibling_group": sibling_group}
        raw_key, fact["key_ref"] = facts.get(raw, "key")
        key = ""
        if fact["key_ref"] is None:
            try:
                key = str(raw_key or "").strip()
            except BaseException as exc:  # noqa: BLE001
                fact["key_ref"] = facts.capture(exc)
        fact["key_len"] = len(key)
        fact["key_first_alnum"] = bool(key) and key[0] in _KEY_FIRST
        fact["key_rest_ok"] = all(c in _KEY_REST for c in key[1:])
        fact["key_token"] = token(key_tokens, key)
        row["key"] = key
        raw_name, fact["name_get_ref"] = facts.get(raw, "name")
        name = ""
        if fact["name_get_ref"] is None:
            name, fact["name"] = facts.name_fact(raw_name)
        else:
            _, fact["name"] = facts.name_fact(None)
        fact["name_token"] = token(name_tokens, name.casefold())
        row["name"] = name
        raw_kind, fact["kind_get_ref"] = facts.get(raw, "kind")
        kind = ""
        fact["kind_conv_ref"] = None
        if fact["kind_get_ref"] is None:
            try:
                kind = str(raw_kind or "").strip()
            except BaseException as exc:  # noqa: BLE001
                fact["kind_conv_ref"] = facts.capture(exc)
        fact["kind_value"] = kind if len(kind) <= 32 else None
        row["kind"] = kind
        raw_desc, fact["desc_get_ref"] = facts.get(raw, "description")
        description = ""
        if fact["desc_get_ref"] is None:
            description, fact["description"] = facts.text_fact(raw_desc)
        else:
            _, fact["description"] = facts.text_fact(None)
        row["description"] = description
        children_raw = []
        fact["children_ref"] = None
        try:
            children_raw = raw.get("children") or []
        except BaseException as exc:  # noqa: BLE001
            fact["children_ref"] = facts.capture(exc)
        fact["children_is_list"] = isinstance(children_raw, list)
        node_facts.append(fact)
        node_rows.append(row)
        if fact["children_is_list"]:
            child_group = len(node_facts)
            try:
                iterator = iter(children_raw)
            except BaseException as exc:  # noqa: BLE001
                node_facts.append({"depth": depth + 1, "is_dict": False,
                                   "iter_ref": facts.capture(exc)})
                node_rows.append({"key": "", "name": "", "kind": "",
                                  "description": "", "children": []})
                stopped = True
                return row
            while not stopped:
                try:
                    child = next(iterator)
                except StopIteration:
                    break
                except BaseException as exc:  # noqa: BLE001
                    node_facts.append(
                        {"depth": depth + 1, "is_dict": False,
                         "iter_ref": facts.capture(exc)})
                    node_rows.append({"key": "", "name": "", "kind": "",
                                      "description": "", "children": []})
                    stopped = True
                    break
                row["children"].append(
                    walk(child, depth + 1, child_group))
        return row

    canonical_root: dict[str, Any] = {"key": "", "name": "", "kind": "",
                                      "description": "", "children": []}
    if root_is_dict:
        canonical_root = walk(root, 1, 0)

    tail: dict[str, Any] = {
        "template_key_ref": None, "industry_get_ref": None,
        "industry": {"ref": None, "length": 0, "first_control": -1,
                     "first_surrogate": -1},
        "description_get_ref": None,
        "description": {"ref": None, "length": 0, "first_control": -1,
                        "first_surrogate": -1},
        "version_ref": None, "sort_ref": None,
    }
    template_key = ""
    industry = ""
    template_description = ""
    version = 1
    sort = 100
    if template_is_dict and root_is_dict:
        raw_key, tail["template_key_ref"] = facts.get(template, "key")
        if tail["template_key_ref"] is None:
            try:
                template_key = str(raw_key or "").strip()
            except BaseException as exc:  # noqa: BLE001
                tail["template_key_ref"] = facts.capture(exc)
        raw_industry, tail["industry_get_ref"] = facts.get(
            template, "industry")
        if tail["industry_get_ref"] is None:
            industry, tail["industry"] = facts.text_fact(raw_industry)
        raw_desc, tail["description_get_ref"] = facts.get(
            template, "description")
        if tail["description_get_ref"] is None:
            template_description, tail["description"] = \
                facts.text_fact(raw_desc)
        try:
            # version-check d: exact int template version; int()
            # truncated 1.9/True/"1". Missing/0 keeps default 1.
            from src.common.version_value import judged_counter_version
            raw_version = template.get("version")
            if raw_version is None or raw_version == 0 and \
                    type(raw_version) is int:
                version = 1
            else:
                judged = judged_counter_version(raw_version)
                if judged is None or judged < 1:
                    raise ValueError("template version invalid")
                version = judged
        except BaseException as exc:  # noqa: BLE001
            tail["version_ref"] = facts.capture(exc)
        try:
            sort = int(template.get("sort") or 100)
        except BaseException as exc:  # noqa: BLE001
            tail["sort_ref"] = facts.capture(exc)

    verdict = judge("validate_payload", "", {
        "payload_is_dict": payload_is_dict,
        "kind_ref": kind_ref,
        "kind_ok": kind_ok,
        "schema": schema,
        "template_ref": template_ref,
        "template_is_dict": template_is_dict,
        "template_name_get_ref": template_name_get_ref,
        "template_name": template_name_fact,
        "root_ref": root_ref,
        "root_is_dict": root_is_dict,
        "nodes": node_facts,
        "tail": tail,
    })
    labels = {"template_name": "模板名称", "node_name": "节点名称",
              "industry": "行业", "template_description": "模板说明",
              "node_description": "节点说明"}
    lengths = {"template_name": len(template_name),
               "node_name": len(node_rows[int(verdict["index"])]["name"])
               if isinstance(verdict.get("index"), int)
               and 0 <= int(verdict["index"]) < len(node_rows) else 0}
    limits = {"industry": 80,
              "template_description": org.MAX_DESCRIPTION,
              "node_description": org.MAX_DESCRIPTION}
    facts.raise_verdict(verdict, labels, lengths, limits, node_rows)
    return {
        "kind": TEMPLATE_KIND,
        "schema_version": TEMPLATE_SCHEMA_VERSION,
        "template": {
            "key": template_key,
            "name": template_name,
            "industry": industry,
            "description": template_description,
            "version": version,
            "sort": sort,
            "root": canonical_root,
        },
    }


def _flatten(root: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    def walk(node: Dict[str, Any], parent_key: Optional[str], depth: int) -> None:
        rows.append(
            {
                "key": node["key"],
                "name": node["name"],
                "kind": node["kind"],
                "description": node.get("description") or "",
                "parent_key": parent_key,
                "depth": depth,
                "children": node.get("children") or [],
            }
        )
        for child in node.get("children") or []:
            walk(child, node["key"], depth + 1)

    walk(root, None, 0)
    return rows


def _stats(root: Dict[str, Any]) -> Dict[str, int]:
    rows = _flatten(root)
    return {
        "node_count": len(rows),
        "position_count": sum(1 for row in rows if row["kind"] == "position"),
        "max_depth": max((row["depth"] for row in rows), default=0),
    }


# ── 内置模板 ──────────────────────────────────────────────────


def _builtin_dir_stamp(names: List[str]) -> tuple:
    stamp = []
    for filename in names:
        try:
            stat = os.stat(os.path.join(BUILTIN_DIR, filename))
            stamp.append((filename, stat.st_mtime_ns, stat.st_size))
        except OSError:
            stamp.append((filename, None, None))
    return (BUILTIN_DIR, tuple(stamp))


def _load_builtins() -> List[Dict[str, Any]]:
    global _builtin_cache, _builtin_stamp
    try:
        names = sorted(os.listdir(BUILTIN_DIR))
    except OSError as exc:
        logger.warning("org templates: builtin dir unavailable: %s", exc)
        names = []
    stamp = _builtin_dir_stamp(names)
    if _builtin_cache is not None and _builtin_stamp == stamp:
        return copy.deepcopy(_builtin_cache)
    result: List[Dict[str, Any]] = []
    for filename in names:
        if not filename.endswith(".json"):
            continue
        path = os.path.join(BUILTIN_DIR, filename)
        try:
            with open(path, "r", encoding="utf-8") as handle:
                payload = _validate_payload(json.load(handle))
            template = payload["template"]
            key = template.get("key") or f"builtin.{filename[:-5]}"
            payload["template"]["key"] = key
            result.append(
                {
                    "template_id": key,
                    "source": "builtin",
                    "name": template["name"],
                    "industry": template["industry"],
                    "description": template["description"],
                    "version": template["version"],
                    "revision": None,
                    "sort": template["sort"],
                    "payload": payload,
                    "builtin": True,
                }
            )
        except Exception as exc:  # noqa: BLE001 - 单套内置损坏不拖垮整页
            logger.warning("org templates: skip invalid builtin %s: %s", filename, exc)
    result.sort(key=lambda item: (int(item["sort"]), item["name"]))
    _builtin_cache = result
    _builtin_stamp = stamp
    return copy.deepcopy(result)


# ── 存储访问 ──────────────────────────────────────────────────


def _prefs(connection: sqlite3.Connection, account_id: str) -> Dict[str, Dict[str, Any]]:
    rows = connection.execute(
        "SELECT template_key, hidden, sort_order FROM org_template_prefs WHERE account_id = ?",
        (account_id,),
    ).fetchall()
    return {
        row["template_key"]: {
            "hidden": org_flag(row["hidden"]),
            "sort_order": (org_sort_order(row["sort_order"])
                           if row["sort_order"] is not None else None),
        }
        for row in rows
    }


def _row_template(row: sqlite3.Row) -> Dict[str, Any]:
    payload = _validate_payload(json.loads(row["payload_json"]))
    return {
        "template_id": row["template_id"],
        "source": "custom",
        "name": row["name"],
        "industry": row["industry"],
        "description": row["description"],
        "version": None,
        "revision": org_seq(row["revision"]) or 1,
        "sort": 1000,
        "payload": payload,
        "builtin": False,
        "row": row,
    }


def _resolve_template(
    connection: sqlite3.Connection, account_id: str, template_id: str
) -> Dict[str, Any]:
    for entry in _load_builtins():
        if entry["template_id"] == template_id:
            return entry
    row = connection.execute(
        "SELECT * FROM org_templates WHERE account_id = ? AND template_id = ?",
        (account_id, template_id),
    ).fetchone()
    if row is None:
        raise _not_found()
    return _row_template(row)


def _entry_summary(entry: Dict[str, Any], hidden: bool) -> Dict[str, Any]:
    template = entry["payload"]["template"]
    stats = _stats(template["root"])
    return {
        "template_id": entry["template_id"],
        "name": entry["name"],
        "source": entry["source"],
        "industry": entry["industry"],
        "description": entry["description"],
        "version": entry["version"],
        "revision": entry["revision"],
        "sort": entry["sort"],
        "hidden": hidden,
        "editable": not entry["builtin"],
        "deletable": not entry["builtin"],
        "deletable_reason": (
            "内置模板随包分发，只允许隐藏；升级不会把隐藏项重新显示。"
            if entry["builtin"]
            else ""
        ),
        **stats,
    }


def _fingerprint(entry: Dict[str, Any]) -> str:
    return _canonical_hash(
        {
            "template_id": entry["template_id"],
            "source": entry["source"],
            "version": entry["version"],
            "revision": entry["revision"],
            "payload": entry["payload"],
        }
    )


def _latest_seq(connection: sqlite3.Connection, account_id: str) -> int:
    row = connection.execute(
        "SELECT COALESCE(MAX(seq), 0) AS seq FROM org_versions WHERE account_id = ?",
        (account_id,),
    ).fetchone()
    return org_seq(row["seq"])


def _find_child(nodes: Sequence[Dict[str, Any]], parent_id: str, name: str) -> Optional[Dict[str, Any]]:
    target = name.casefold()
    for node in nodes:
        if (node["parent_id"] or "") != parent_id:
            continue
        if node["name"].casefold() == target:
            return node
    return None


def _children(nodes: Sequence[Dict[str, Any]], parent_id: str) -> List[Dict[str, Any]]:
    return [node for node in nodes if (node["parent_id"] or "") == parent_id]


def _path_label(nodes: Sequence[Dict[str, Any]], node_id: str) -> str:
    by_id = {node["node_id"]: node for node in nodes}
    parts: List[str] = []
    cursor = by_id.get(node_id)
    while cursor is not None:
        parts.append(cursor["name"])
        cursor = by_id.get(cursor["parent_id"] or "")
    return " / ".join(reversed(parts))


# ── 请求模型 ──────────────────────────────────────────────────


class TemplateCreateRequest(BaseModel):
    name: str
    description: str = ""
    industry: str = ""


class TemplateCopyRequest(BaseModel):
    name: Optional[str] = None


class TemplatePatchRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    industry: Optional[str] = None
    root: Optional[Dict[str, Any]] = None
    revision: Optional[int] = None


class ResolutionRequest(BaseModel):
    key: str
    action: str
    new_name: str = ""


class TemplateApplyRequest(BaseModel):
    mode: str
    target_parent_id: Optional[str] = None
    target_node_id: Optional[str] = None
    selected_keys: Optional[List[str]] = None
    resolutions: List[ResolutionRequest] = Field(default_factory=list)
    preview_token: Optional[str] = None


class TemplatePreviewRequest(BaseModel):
    mode: str
    target_parent_id: Optional[str] = None
    target_node_id: Optional[str] = None
    selected_keys: Optional[List[str]] = None
    resolutions: List[ResolutionRequest] = Field(default_factory=list)


# ── 模板库 CRUD ───────────────────────────────────────────────


@router.get("")
def list_templates(
    include_hidden: bool = Query(False),
    viewer=Depends(org._org_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    connection = org._connect()
    try:
        prefs = _prefs(connection, account_id)
        builtins = [
            _entry_summary(entry, bool(prefs.get(entry["template_id"], {}).get("hidden")))
            for entry in _load_builtins()
        ]
        custom_rows = connection.execute(
            "SELECT * FROM org_templates WHERE account_id = ? ORDER BY updated_at DESC",
            (account_id,),
        ).fetchall()
        customs = [
            _entry_summary(_row_template(row), bool(prefs.get(row["template_id"], {}).get("hidden")))
            for row in custom_rows
        ]
        visible = [
            item
            for item in builtins + customs
            if include_hidden or not item["hidden"]
        ]
        visible.sort(
            key=lambda item: (
                0 if item["source"] == "builtin" else 1,
                int(item.get("sort") or 0),
                item["name"],
            )
        )
        hidden = [item for item in builtins + customs if item["hidden"]]
        return {
            "templates": visible,
            "total": len(visible),
            "hidden_count": len(hidden),
            "note": "模板只作参考；选择、预览、套用都必须由人在组织架构页确认。",
        }
    finally:
        connection.close()


@router.get("/{template_id}")
def get_template(template_id: str, viewer=Depends(org._org_viewer)) -> Dict[str, Any]:
    account_id = viewer.principal
    connection = org._connect()
    try:
        entry = _resolve_template(connection, account_id, template_id)
        prefs = _prefs(connection, account_id)
        summary = _entry_summary(entry, bool(prefs.get(template_id, {}).get("hidden")))
        return {
            **summary,
            "payload": entry["payload"],
            "fingerprint": _fingerprint(entry),
        }
    finally:
        connection.close()


@router.post("")
def create_template(
    req: TemplateCreateRequest, viewer=Depends(org._org_viewer)
) -> Dict[str, Any]:
    account_id = viewer.principal
    # R5-1: org templates are shared/global state -- a viewer (read-only
    # scopes only) may not create them.
    if not principal_may_write(account_id):
        raise deny(403, "WRITE_ROLE_REQUIRED", "该操作需要管理员或管理者权限，只读账号不能执行。")
    name = _clean_name(req.name, "模板名称")
    root = {
        "key": "root",
        "name": name,
        "kind": "company",
        "description": "",
        "children": [],
    }
    payload = _validate_payload(
        {
            "kind": TEMPLATE_KIND,
            "schema_version": TEMPLATE_SCHEMA_VERSION,
            "template": {
                "key": "",
                "name": name,
                "industry": req.industry,
                "description": req.description,
                "version": 1,
                "sort": 1000,
                "root": root,
            },
        }
    )
    template_id = "tpl_" + uuid.uuid4().hex[:16]
    payload["template"]["key"] = template_id
    now = time.time()
    with org._tx() as connection:
        try:
            connection.execute(
                "INSERT INTO org_templates "
                "(template_id, account_id, name, description, industry, schema_version, "
                " revision, payload_json, created_at, updated_at, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    template_id,
                    account_id,
                    name,
                    payload["template"]["description"],
                    payload["template"]["industry"],
                    1,
                    1,
                    json.dumps(payload, ensure_ascii=False),
                    now,
                    now,
                    viewer.principal,
                ),
            )
        except sqlite3.IntegrityError:
            raise deny(
                409,
                "ORG_TEMPLATE_DUP_NAME",
                "已有同名模板；模板名称在同一账号下必须唯一（大小写不敏感）。",
            )
    return {
        "template_id": template_id,
        "name": name,
        "source": "custom",
        "revision": 1,
        "note": "已创建空白模板；可以改名，或通过导入覆盖节点树。",
    }


@router.post("/{template_id}/copy")
def copy_template(
    template_id: str,
    req: TemplateCopyRequest,
    viewer=Depends(org._org_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    # R6 Fix-A (R6-2, C-0691): org templates are shared/global state --
    # a viewer may not copy them (same gate as create_template, R5-1).
    if not principal_may_write(account_id):
        raise deny(403, "WRITE_ROLE_REQUIRED", "该操作需要管理员或管理者权限，只读账号不能执行。")
    connection = org._connect()
    try:
        source = _resolve_template(connection, account_id, template_id)
    finally:
        connection.close()
    base_name = _clean_name(req.name or f"{source['name']} 副本", "模板名称")
    payload = json.loads(_canonical(source["payload"]))
    new_id = "tpl_" + uuid.uuid4().hex[:16]
    payload["template"]["key"] = new_id
    payload["template"]["name"] = base_name
    payload["template"]["version"] = 1
    payload["template"]["sort"] = 1000
    payload = _validate_payload(payload)
    now = time.time()
    with org._tx() as connection:
        name = base_name
        for attempt in range(2, 12):
            exists = connection.execute(
                "SELECT 1 FROM org_templates WHERE account_id = ? AND name = ? COLLATE NOCASE",
                (account_id, name),
            ).fetchone()
            if exists is None:
                break
            name = f"{base_name} {attempt}"
        payload["template"]["name"] = name
        try:
            connection.execute(
                "INSERT INTO org_templates "
                "(template_id, account_id, name, description, industry, schema_version, "
                " revision, payload_json, created_at, updated_at, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    new_id,
                    account_id,
                    name,
                    payload["template"]["description"],
                    payload["template"]["industry"],
                    1,
                    1,
                    json.dumps(payload, ensure_ascii=False),
                    now,
                    now,
                    viewer.principal,
                ),
            )
        except sqlite3.IntegrityError:
            raise deny(409, "ORG_TEMPLATE_DUP_NAME", "同名模板已存在，请换一个名称。")
    return {
        "template_id": new_id,
        "name": name,
        "source": "custom",
        "copied_from": template_id,
        "revision": 1,
        "note": "已复制为自定义模板；内置模板本身不会被修改。",
    }


@router.patch("/{template_id}")
def patch_template(
    template_id: str,
    req: TemplatePatchRequest,
    viewer=Depends(org._org_write_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    with org._tx() as connection:
        entry = _resolve_template(connection, account_id, template_id)
        if entry["builtin"]:
            raise deny(
                409,
                "ORG_TEMPLATE_BUILTIN_READONLY",
                "内置模板只读；请先复制为自定义模板再修改。",
            )
        row = entry["row"]
        current_revision = org_seq(row["revision"]) or 1
        if req.revision is not None and int(req.revision) != current_revision:
            raise deny(
                409,
                "ORG_TEMPLATE_STALE_REVISION",
                "模板已被修改，请刷新后再保存。",
                current_revision=current_revision,
            )
        payload = json.loads(row["payload_json"])
        if req.name is not None:
            payload["template"]["name"] = _clean_name(req.name, "模板名称")
        if req.description is not None:
            payload["template"]["description"] = _clean_text(
                req.description, "模板说明", org.MAX_DESCRIPTION
            )
        if req.industry is not None:
            payload["template"]["industry"] = _clean_text(req.industry, "行业", 80)
        if req.root is not None:
            payload["template"]["root"] = req.root
        payload = _validate_payload(payload)
        try:
            connection.execute(
                "UPDATE org_templates SET name = ?, description = ?, industry = ?, "
                "payload_json = ?, revision = ?, updated_at = ? "
                "WHERE account_id = ? AND template_id = ?",
                (
                    payload["template"]["name"],
                    payload["template"]["description"],
                    payload["template"]["industry"],
                    json.dumps(payload, ensure_ascii=False),
                    current_revision + 1,
                    time.time(),
                    account_id,
                    template_id,
                ),
            )
        except sqlite3.IntegrityError:
            raise deny(409, "ORG_TEMPLATE_DUP_NAME", "同名模板已存在，请换一个名称。")
    return {
        "template_id": template_id,
        "revision": current_revision + 1,
        "note": "已保存；下一次套用会使用这一版模板内容。",
    }


@router.delete("/{template_id}")
def delete_template(template_id: str, viewer=Depends(org._org_write_viewer)) -> Dict[str, Any]:
    account_id = viewer.principal
    with org._tx() as connection:
        entry = _resolve_template(connection, account_id, template_id)
        if entry["builtin"]:
            raise deny(
                409,
                "ORG_TEMPLATE_BUILTIN_HIDE_ONLY",
                "内置模板不允许删除，只允许隐藏；隐藏后可随时恢复。",
            )
        connection.execute(
            "DELETE FROM org_templates WHERE account_id = ? AND template_id = ?",
            (account_id, template_id),
        )
        connection.execute(
            "DELETE FROM org_template_prefs WHERE account_id = ? AND template_key = ?",
            (account_id, template_id),
        )
    return {"template_id": template_id, "deleted": True}


@router.post("/{template_id}/hide")
def hide_template(template_id: str, viewer=Depends(org._org_write_viewer)) -> Dict[str, Any]:
    # R6 Fix-A (R6-2, C-0693): shared template prefs -- viewer gets 403.
    if not principal_may_write(viewer.principal):
        raise deny(403, "WRITE_ROLE_REQUIRED", "该操作需要管理员或管理者权限，只读账号不能执行。")
    return _set_hidden(template_id, True, viewer)


@router.post("/{template_id}/unhide")
def unhide_template(template_id: str, viewer=Depends(org._org_write_viewer)) -> Dict[str, Any]:
    # R6 Fix-A (R6-2, C-0695): shared template prefs -- viewer gets 403.
    if not principal_may_write(viewer.principal):
        raise deny(403, "WRITE_ROLE_REQUIRED", "该操作需要管理员或管理者权限，只读账号不能执行。")
    return _set_hidden(template_id, False, viewer)


def _set_hidden(template_id: str, hidden: bool, viewer: Any) -> Dict[str, Any]:
    account_id = viewer.principal
    with org._tx() as connection:
        _resolve_template(connection, account_id, template_id)
        connection.execute(
            "INSERT INTO org_template_prefs(account_id, template_key, hidden, updated_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(account_id, template_key) DO UPDATE SET hidden = excluded.hidden, "
            "updated_at = excluded.updated_at",
            (account_id, template_id, 1 if hidden else 0, time.time()),
        )
    return {
        "template_id": template_id,
        "hidden": hidden,
        "note": "已隐藏；可在同一入口的「已隐藏模板」里恢复。"
        if hidden
        else "已恢复显示。",
    }


@router.get("/{template_id}/export")
def export_template(template_id: str, viewer=Depends(org._org_viewer)) -> Dict[str, Any]:
    account_id = viewer.principal
    connection = org._connect()
    try:
        entry = _resolve_template(connection, account_id, template_id)
        return entry["payload"]
    finally:
        connection.close()


@router.post("/import")
def import_template(
    payload: Dict[str, Any] = Body(...),
    name: Optional[str] = Query(None),
    viewer=Depends(org._org_write_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    raw = payload
    if "template" not in raw and isinstance(raw.get("payload"), dict):
        raw = raw["payload"]
    canonical = _validate_payload(raw)
    if name:
        canonical["template"]["name"] = _clean_name(name, "模板名称")
    template_id = "tpl_" + uuid.uuid4().hex[:16]
    canonical["template"]["key"] = template_id
    canonical["template"]["version"] = 1
    canonical["template"]["sort"] = 1000
    now = time.time()
    with org._tx() as connection:
        try:
            connection.execute(
                "INSERT INTO org_templates "
                "(template_id, account_id, name, description, industry, schema_version, "
                " revision, payload_json, created_at, updated_at, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    template_id,
                    account_id,
                    canonical["template"]["name"],
                    canonical["template"]["description"],
                    canonical["template"]["industry"],
                    1,
                    1,
                    json.dumps(canonical, ensure_ascii=False),
                    now,
                    now,
                    viewer.principal,
                ),
            )
        except sqlite3.IntegrityError:
            raise deny(409, "ORG_TEMPLATE_DUP_NAME", "同名模板已存在，请换一个名称。")
    return {
        "template_id": template_id,
        "name": canonical["template"]["name"],
        "source": "custom",
        "revision": 1,
        "note": "已导入为自定义模板；在预览前不会写入组织树。",
    }


# ── 预览 / 套用 ───────────────────────────────────────────────


def _plan(
    connection: sqlite3.Connection,
    viewer: Any,
    account_id: str,
    entry: Dict[str, Any],
    req: TemplatePreviewRequest,
) -> Dict[str, Any]:
    mode = str(req.mode or "").strip()
    if mode not in MODES:
        raise deny(422, "ORG_TEMPLATE_INVALID", "mode 只能是 subtree / merge / replace。")
    template = entry["payload"]["template"]
    rows = _flatten(template["root"])
    row_by_key = {row["key"]: row for row in rows}
    root_key = rows[0]["key"]

    selected_raw = req.selected_keys
    if selected_raw is None or not isinstance(selected_raw, list) or not selected_raw:
        raise deny(
            422,
            "ORG_TEMPLATE_SELECTION_INVALID",
            "必须显式传入非空的 selected_keys；不传不会被当成“全选”。",
        )
    if len(selected_raw) > MAX_SELECTION:
        raise deny(422, "ORG_TEMPLATE_LIMIT", f"选择集超过 {MAX_SELECTION} 个节点。")
    selected: Set[str] = set()
    for key in selected_raw:
        if key not in row_by_key:
            raise deny(
                422,
                "ORG_TEMPLATE_SELECTION_INVALID",
                f"选择集里的节点「{key}」不在模板中。",
            )
        selected.add(key)
    for row in rows:
        if row["key"] in selected and row["parent_key"] and row["parent_key"] not in selected:
            raise deny(
                422,
                "ORG_TEMPLATE_SELECTION_INVALID",
                f"选中「{row['name']}」时必须同时选中它的上级。",
            )
    if mode == "merge" and root_key not in selected:
        raise deny(
            422,
            "ORG_TEMPLATE_SELECTION_INVALID",
            "合并模式下模板根固定映射到锚点，不能被取消。",
        )

    nodes = org._load_nodes(connection, account_id)
    assignments = org._load_assignments(connection, account_id)
    by_id = {node["node_id"]: node for node in nodes}

    target: Optional[Dict[str, Any]] = None
    target_parent_id = str(req.target_parent_id or "").strip()
    target_node_id = str(req.target_node_id or "").strip()
    if mode == "subtree":
        if target_parent_id and target_parent_id not in by_id:
            raise deny(404, "ORG_TEMPLATE_TARGET_NOT_FOUND", "资源不存在或无权访问")
        if target_parent_id:
            target = {"node_id": target_parent_id, "name": by_id[target_parent_id]["name"], "path": _path_label(nodes, target_parent_id)}
    elif mode == "merge":
        if not target_node_id:
            raise deny(422, "ORG_TEMPLATE_TARGET_REQUIRED", "合并模式必须指定锚点节点。")
        if target_node_id not in by_id:
            raise deny(404, "ORG_TEMPLATE_TARGET_NOT_FOUND", "资源不存在或无权访问")
        target = {"node_id": target_node_id, "name": by_id[target_node_id]["name"], "path": _path_label(nodes, target_node_id)}
    else:
        target = None

    resolutions = {item.key: item for item in req.resolutions if item.key in row_by_key}
    mapping: Dict[str, str] = {}
    blocked: Set[str] = set()
    planned_names: Dict[str, Set[str]] = {}
    statuses: Dict[str, str] = {}
    reason: Dict[str, str] = {}
    existing_for: Dict[str, str] = {}
    final_names: Dict[str, str] = {}
    conflicts: List[Dict[str, Any]] = []
    decisions: List[Dict[str, Any]] = []

    def sibling_names(parent_id: str) -> Set[str]:
        if parent_id not in planned_names:
            planned_names[parent_id] = {node["name"].casefold() for node in _children(nodes, parent_id)}
        return planned_names[parent_id]

    for row in rows:
        key = row["key"]
        parent_key = row["parent_key"]
        if key in blocked:
            statuses[key] = "skip"
            reason[key] = "上级冲突或已跳过，本节点不会写入。"
            blocked.add(key)
            continue
        if key not in selected:
            statuses[key] = "skip"
            reason[key] = "未勾选。"
            continue
        if parent_key and parent_key not in mapping and mode != "subtree":
            statuses[key] = "skip"
            reason[key] = "上级未落入现有树，本节点不会写入。"
            blocked.add(key)
            continue
        resolution = resolutions.get(key)
        if resolution is not None and resolution.action == "skip" and not (mode == "merge" and key == root_key):
            statuses[key] = "skip"
            reason[key] = "按冲突处理跳过。"
            blocked.add(key)
            decisions.append({"key": key, "action": "skip", "new_name": ""})
            continue

        existing: Optional[Dict[str, Any]] = None
        desired_name = row["name"]
        if mode == "merge" and key == root_key:
            existing = by_id.get(target_node_id)
        elif mode == "subtree" and key == root_key:
            existing = _find_child(nodes, target_parent_id, desired_name)
        elif mode == "merge":
            parent_existing = mapping.get(parent_key or "")
            if parent_existing:
                existing = _find_child(nodes, parent_existing, desired_name)
        # replace 没有既有节点可比；subtree 的非根节点都是新建。

        conflict_code = ""
        if existing is not None:
            same_kind = existing["kind"] == row["kind"]
            if mode == "subtree":
                conflict_code = "ORG_TEMPLATE_NAME_CONFLICT"
            elif not same_kind:
                conflict_code = "ORG_TEMPLATE_KIND_CONFLICT"
            else:
                statuses[key] = "merge"
                mapping[key] = existing["node_id"]
                existing_for[key] = existing["node_id"]
                final_names[key] = existing["name"]
                continue

        if conflict_code:
            renamed = resolution is not None and resolution.action == "rename"
            if renamed:
                try:
                    candidate = _clean_name(resolution.new_name, "新名称")  # type: ignore[union-attr]
                except HTTPException as exc:
                    raise deny(
                        422,
                        "ORG_TEMPLATE_RENAME_CONFLICT",
                        "新名称不合法，请重新填写。",
                    ) from exc
                parent_id = target_parent_id if mode == "subtree" and key == root_key else mapping.get(parent_key or "")
                names = sibling_names(parent_id or "")
                if candidate.casefold() in names:
                    raise deny(
                        409,
                        "ORG_TEMPLATE_RENAME_CONFLICT",
                        f"「{candidate}」在目标上级下已存在同名节点，请换一个名称。",
                        key=key,
                    )
                names.add(candidate.casefold())
                desired_name = candidate
                decisions.append({"key": key, "action": "rename", "new_name": candidate})
                final_names[key] = candidate
                statuses[key] = "create"
                conflicts.append(
                    {
                        "key": key,
                        "code": conflict_code,
                        "name": row["name"],
                        "parent_key": parent_key,
                        "existing_node_id": existing["node_id"] if existing else None,
                        "existing_kind": existing["kind"] if existing else None,
                        "template_kind": row["kind"],
                        "resolved": "rename",
                        "options": ["rename", "skip"],
                    }
                )
                continue
            statuses[key] = "conflict"
            reason[key] = (
                "同名节点类型不同，需要改名或跳过。"
                if conflict_code == "ORG_TEMPLATE_KIND_CONFLICT"
                else "目标上级下已有同名节点，需要改名或跳过。"
            )
            conflicts.append(
                {
                    "key": key,
                    "code": conflict_code,
                    "name": row["name"],
                    "parent_key": parent_key,
                    "existing_node_id": existing["node_id"] if existing else None,
                    "existing_kind": existing["kind"] if existing else None,
                    "template_kind": row["kind"],
                    "resolved": None,
                    "options": ["rename", "skip"],
                }
            )
            blocked.add(key)
            continue

        # 无冲突：新建（或在 merge 根上映射锚点）。
        if mode == "merge" and key == root_key:
            statuses[key] = "merge"
            mapping[key] = target_node_id
            existing_for[key] = target_node_id
            final_names[key] = by_id[target_node_id]["name"]
            continue
        statuses[key] = "create"
        final_names[key] = desired_name
        # 预览阶段用占位 id 占住父子关系，让后代继续参与匹配；真正落库时由 apply 重建。
        mapping[key] = f"@new:{key}"

    # 先序插入需要父映射；merge 根的映射已就绪。这里不再补第二遍，插入时按行顺序取。

    counts = {"total": len(rows), "selected": len(selected), "create": 0, "merge": 0, "skip": 0, "conflict": 0}
    for key, status in statuses.items():
        counts[status] = counts.get(status, 0) + 1
    # 未出现（被上级未选中/阻断）的行也按 skip 计。
    counts["skip"] += len(rows) - len(statuses)

    base_seq = _latest_seq(connection, account_id)
    token = _canonical_hash(
        {
            "account": account_id,
            "template": _fingerprint(entry),
            "base_seq": base_seq,
            "mode": mode,
            "target_parent_id": target_parent_id,
            "target_node_id": target_node_id,
            "selected_keys": sorted(selected),
            "resolutions": sorted(
                (
                    {"key": item.key, "action": item.action, "new_name": item.new_name}
                    for item in req.resolutions
                ),
                key=lambda item: (item["key"], item["action"], item["new_name"]),
            ),
        }
    )

    warnings: Dict[str, Any]
    removals: Optional[Dict[str, Any]] = None
    if mode == "replace":
        removed_employees = {
            item["subject_id"]
            for item in assignments
            if item.get("subject_type") == "employee" and item.get("subject_id")
        }
        task_state = org._active_tasks(viewer, removed_employees)
        authority_items = [
            {
                "assignment_id": item["assignment_id"],
                "node_name": by_id.get(item["node_id"], {}).get("name", ""),
                "subject_id": item["subject_id"],
                "role": "lead" if item.get("is_lead") else "member",
            }
            for item in assignments[: org.MAX_IMPACT_ITEMS]
        ]
        removals = {
            "nodes": len(nodes),
            "assignments": len(assignments),
            "unattended_tasks": task_state,
            "authority_items": authority_items,
        }
        warnings = {
            "unattended_tasks": task_state,
            "authority_note": "组织内任职失效；组织数据当前不参与权限判定，不代表账号权限被收回。",
        }
    else:
        checked = {
            "checked": True,
            "count": 0,
            "items": [],
            "note": "本次套用不删除现有节点或任职，无需检查任务接管。",
        }
        warnings = {
            "unattended_tasks": checked,
            "authority_note": "组织数据当前不参与权限判定，不代表账号权限被收回。",
        }

    return {
        "template": {
            "template_id": entry["template_id"],
            "name": entry["name"],
            "source": entry["source"],
            "version": entry["version"],
            "revision": entry["revision"],
        },
        "mode": mode,
        "target": target,
        "base_seq": base_seq,
        "preview_token": token,
        "selected_keys": sorted(selected),
        "summary": counts,
        "nodes": [
            {
                "key": row["key"],
                "name": final_names.get(row["key"], row["name"]),
                "kind": row["kind"],
                "parent_key": row["parent_key"],
                "depth": row["depth"],
                "status": statuses.get(row["key"], "skip"),
                "existing_node_id": existing_for.get(row["key"]),
                "reason": reason.get(row["key"]),
            }
            for row in rows
        ],
        "conflicts": conflicts,
        "decisions": decisions,
        "removals": removals,
        "warnings": warnings,
        "rollback": {
            "available": base_seq > 0,
            "previous_seq": base_seq if base_seq > 0 else None,
        },
        "note": "只读预演，不写入任何数据。",
    }


@router.post("/{template_id}/preview")
def preview_template(
    template_id: str,
    req: TemplatePreviewRequest,
    viewer=Depends(org._org_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    connection = org._connect()
    try:
        entry = _resolve_template(connection, account_id, template_id)
        return _plan(connection, viewer, account_id, entry, req)
    finally:
        connection.close()


@router.post("/{template_id}/apply")
def apply_template(
    template_id: str,
    req: TemplateApplyRequest,
    viewer=Depends(org._org_write_viewer),
) -> Dict[str, Any]:
    account_id = viewer.principal
    actor = viewer.principal
    if not req.preview_token:
        raise deny(
            409,
            "ORG_TEMPLATE_STALE_PREVIEW",
            "套用前必须先预览；请重新预览后再确认。",
        )
    version: Dict[str, Any]
    created_nodes: List[Dict[str, Any]] = []
    with org._tx() as connection:
        entry = _resolve_template(connection, account_id, template_id)
        plan = _plan(connection, viewer, account_id, entry, TemplatePreviewRequest(**req.model_dump()))
        if plan["preview_token"] != req.preview_token:
            raise deny(
                409,
                "ORG_TEMPLATE_STALE_PREVIEW",
                "预览后组织或模板已被改动，请重新预览再确认。",
                base_seq=plan["base_seq"],
            )
        unresolved = [item for item in plan["conflicts"] if item.get("resolved") is None]
        if unresolved:
            raise deny(
                409,
                "ORG_TEMPLATE_CONFLICT",
                "还有冲突未处理，未写入任何数据。",
                conflicts=unresolved,
            )

        rows = _flatten(entry["payload"]["template"]["root"])
        row_by_key = {row["key"]: row for row in rows}
        statuses = {item["key"]: item["status"] for item in plan["nodes"]}
        names = {item["key"]: item["name"] for item in plan["nodes"]}
        mapping: Dict[str, str] = {}
        removed_nodes = 0
        removed_assignments = 0

        if plan["mode"] == "replace":
            # 十八批：replace 会整删任职，含调用者无权 Space 的
            # space-bound 任职时中性 404 零副作用（org 单权威）。
            for _item in org._load_assignments(connection, account_id):
                org._require_assignment_space(viewer, _item)
            removed_nodes = len(org._load_nodes(connection, account_id))
            removed_assignments = len(org._load_assignments(connection, account_id))
            connection.execute("DELETE FROM org_assignments WHERE account_id = ?", (account_id,))
            connection.execute("DELETE FROM org_nodes WHERE account_id = ?", (account_id,))

        for item in plan["nodes"]:
            key = item["key"]
            status = statuses.get(key, "skip")
            if status == "skip":
                continue
            if status == "merge":
                if item.get("existing_node_id"):
                    mapping[key] = str(item["existing_node_id"])
                continue
            row = row_by_key[key]
            if plan["mode"] == "subtree" and row["parent_key"] is None:
                parent_id = str(req.target_parent_id or "").strip()
            elif plan["mode"] == "replace" and row["parent_key"] is None:
                parent_id = ""
            else:
                parent_id = mapping.get(row["parent_key"] or "")
                if row["parent_key"] and not parent_id:
                    raise deny(
                        409,
                        "ORG_TEMPLATE_CONFLICT",
                        "上级节点没有落库，已整体取消，不留半棵树。",
                    )
            node = org._insert_node(
                connection,
                account_id,
                actor,
                name=names.get(key, row["name"]),
                kind=row["kind"],
                parent_id=parent_id or None,
                description=row.get("description") or "",
            )
            mapping[key] = node["node_id"]
            created_nodes.append(node)

        decisions = plan["decisions"]
        summary = {
            "template_id": entry["template_id"],
            "template_key": entry["template_id"],
            "template_name": entry["name"],
            "template_version": entry["version"],
            "template_source": entry["source"],
            "mode": plan["mode"],
            "target_node_id": (plan["target"] or {}).get("node_id") or "",
            "selected_count": plan["summary"]["selected"],
            "created_nodes": len(created_nodes),
            "merged_nodes": sum(1 for item in plan["nodes"] if item["status"] == "merge"),
            "renamed_nodes": sum(1 for item in decisions if item["action"] == "rename"),
            "skipped_nodes": sum(1 for item in plan["nodes"] if item["status"] == "skip"),
            "removed_nodes": removed_nodes,
            "removed_assignments": removed_assignments,
            "resolutions": decisions,
        }
        version = org._record_version(
            connection,
            account_id,
            actor=actor,
            action="template_apply",
            target_node_id=(plan["target"] or {}).get("node_id") or "",
            summary=summary,
        )
    audited = org._audit(
        "org.template_apply",
        account_id,
        actor,
        template_id,
        {
            "mode": plan["mode"],
            "seq": version["seq"],
            "created_nodes": len(created_nodes),
            "merged_nodes": summary["merged_nodes"],
        },
    )
    return {
        "template": plan["template"],
        "mode": plan["mode"],
        "target": plan["target"],
        "version": version,
        "summary": summary,
        "created_nodes": created_nodes,
        "rollback": {
            "available": version["seq"] > 1,
            "previous_seq": version["seq"] - 1 if version["seq"] > 1 else None,
            "note": (
                "套用已追加一版；可在版本历史回滚到上一版。"
                if version["seq"] > 1
                else "这是组织的第一版，没有更早的快照可回滚；继续调整后才可回滚到套用前。"
            ),
        },
        "audit_written": audited,
        "note": f"已套用《{entry['name']}》，写入第 {version['seq']} 版。",
    }
