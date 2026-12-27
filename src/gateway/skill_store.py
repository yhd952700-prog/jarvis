"""技能注册表的落盘实现（JSON + 原子写）。

诚实边界
--------
* 技能是**产品面登记实体**，不是内核插件：插件由 importlib 导入真实 Python
  模块（见 ``src/kernels/plugin``），无法由用户在界面上"填个名字"创建。技能
  记录只声明自己需要哪些**既有**执行器能力（``capabilities``），由
  ``src/gateway/skills.py`` 在读取时与真实能力目录、员工默认能力做核对。
* 本模块只负责"存得下、读得回、不写坏"；风险判定、占用判定一律不在这里，
  避免把同一条规则写两遍后互相漂移。

存储约定与 ``EmployeeStore`` 一致：路径经 ``resolve_store_path`` 解析（优先
``JARVIS_WORKSPACE_ROOT``，其次 ``JARVIS_DATA_DIR``，最后仓库根），写入先写
同目录临时文件再 ``os.replace``，读不出来时**不做空库假象**（``strict=True``
直接抛 ``SkillStoreError``）。
"""

from __future__ import annotations

import logging
import re
import threading
import uuid
from typing import Any, Dict, Iterable, Optional

from src.common.data_paths import workspace_store_path
from src._time import utc_now_iso_z as _now
from src.common.atomic_write import JsonDocumentStoreMixin
from src.common.metadata_value import (
    metadata_keep_or_none, metadata_key_or_none,
    metadata_or_empty, metadata_updates_or_none,
)

logger = logging.getLogger(__name__)

#: 同进程内所有 ``SkillStore`` 实例共享的写锁（每个请求都 new 一个 store）。
_PROCESS_WRITE_LOCK = threading.Lock()

#: 技能名与说明的长度上限（防止有人把整篇文档塞进名字里）。
_NAME_LIMIT = 80
_DESCRIPTION_LIMIT = 2000

#: 一条记录最多声明多少能力（够用即可，超出多半是误用）。
_CAPABILITY_LIMIT = 50

#: 导入报告最多保留多少条（防止一份超大 frontmatter 把记录撑爆）。
_IMPORT_REPORT_LIMIT = 50

_ALLOWED_SOURCES = ("user", "imported", "learned")

_WS_RE = re.compile(r"\s+")

_MANUAL_FORMAT = "manual"


class SkillStoreError(RuntimeError):
    """技能库读/写失败：调用方必须当成"本次操作没有落盘"，不能返回成功。"""


class SkillNotFound(LookupError):
    """技能 id 不存在。"""


class SkillConflict(ValueError):
    """与既有记录冲突（例如同名技能已存在）。"""


# ---------------------------------------------------------------------- #
# 判定唯一权威在 TS 核心（dual-engine 144A，
# sidecar/src/skill-record-judgement.ts，IPC
# skill.record，global_legacy 信封）；本适配器只提取
# typed facts（长度/存在布尔、清洗后文本与 casefold
# 的等值 token）并本地回填记录与错误文案——原文不进
# IPC。核心不可用 fail-closed 抛错，不编造记录判定、
# 不落盘。
# ---------------------------------------------------------------------- #


def _judge(op: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import skill_record as contract

    return contract.judge(op, contract.GLOBAL_SPACE, params)


class _SkillStoreFacts:
    """Conversion-error capture + equality tokens for one call."""

    def __init__(self) -> None:
        self.errors: list[BaseException] = []
        self.tokens: dict[str, int] = {}

    def ref(self, exc: BaseException) -> int:
        self.errors.append(exc)
        return len(self.errors) - 1

    def token(self, text: str) -> int:
        if text not in self.tokens:
            self.tokens[text] = len(self.tokens)
        return self.tokens[text]

    def replay(self, verdict: dict[str, Any]) -> None:
        if verdict.get("outcome") == "replay":
            raise self.errors[int(verdict["ref"])]


def _list_facts(
    values: Any, facts: _SkillStoreFacts,
) -> tuple[dict[str, Any], list[str]]:
    """Typed facts + locally cleaned items for a string list."""
    if values is None:
        return {"kind": "none", "iter_ref": None, "items": []}, []
    if isinstance(values, str):
        raw_items: Any = [values]
        kind = "str"
    elif isinstance(values, (list, tuple, set)):
        raw_items = values
        kind = "list"
    else:
        return {"kind": "other", "iter_ref": None, "items": []}, []
    items: list[dict[str, Any]] = []
    cleaned: list[str] = []
    iter_ref = None
    iterator = None
    try:
        iterator = iter(raw_items)
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        iter_ref = facts.ref(exc)
    while iterator is not None:
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            iter_ref = facts.ref(exc)
            break
        try:
            text = str(item or "").strip()
            fact = {
                "conv_ref": None, "empty": not text,
                "token": facts.token(text),
            }
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            text = ""
            fact = {
                "conv_ref": facts.ref(exc), "empty": True, "token": -1,
            }
        items.append(fact)
        cleaned.append(text)
    return {"kind": kind, "iter_ref": iter_ref, "items": items}, cleaned


def _deps_facts(
    values: Any, facts: _SkillStoreFacts,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Typed facts + locally cleaned rows for storage dependencies."""
    if not isinstance(values, (list, tuple)):
        return {"kind": "other", "iter_ref": None, "items": []}, []
    items: list[dict[str, Any]] = []
    local: list[dict[str, str]] = []
    iter_ref = None
    iterator = None
    try:
        iterator = iter(values)
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        iter_ref = facts.ref(exc)
    while iterator is not None:
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            iter_ref = facts.ref(exc)
            break
        if not isinstance(item, dict):
            items.append({
                "is_dict": False, "conv_ref": None,
                "version_ref": None, "empty": True, "token": -1,
            })
            local.append({"name": "", "version": ""})
            continue
        try:
            dep_name = str(item.get("name") or "").strip()
            fact = {
                "is_dict": True, "conv_ref": None,
                "version_ref": None, "empty": not dep_name,
                "token": facts.token(dep_name.casefold()),
            }
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            dep_name = ""
            fact = {
                "is_dict": True, "conv_ref": facts.ref(exc),
                "version_ref": None, "empty": True, "token": -1,
            }
        version = ""
        if fact["conv_ref"] is None and dep_name:
            try:
                version = str(item.get("version") or "").strip()
            except BaseException as exc:  # noqa: BLE001 - 按旧序重放
                fact["version_ref"] = facts.ref(exc)
        items.append(fact)
        local.append({"name": dep_name, "version": version})
    return {"kind": "list", "iter_ref": iter_ref, "items": items}, local


def _text_fact(
    produce: Any, facts: _SkillStoreFacts,
) -> tuple[dict[str, Any], str]:
    """Run one local text extraction, capturing conversion errors."""
    try:
        text = produce()
        return {"conv_ref": None, "length": len(text)}, text
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        return {"conv_ref": facts.ref(exc), "length": 0}, ""


def normalize_name(value: Any) -> str:
    """收敛技能名：去首尾空白、合并连续空白，并校验长度。"""
    facts = _SkillStoreFacts()
    fact, cleaned = _text_fact(
        lambda: _WS_RE.sub(" ", str(value or "")).strip(), facts)
    fact["empty"] = not cleaned
    verdict = _judge("name", fact)
    facts.replay(verdict)
    if verdict.get("outcome") == "invalid":
        if verdict.get("code") == "empty":
            raise ValueError("技能名称不能为空。")
        raise ValueError(f"技能名称最多 {_NAME_LIMIT} 个字符。")
    return cleaned


def normalize_description(value: Any) -> str:
    facts = _SkillStoreFacts()
    fact, cleaned = _text_fact(
        lambda: str(value or "").strip(), facts)
    verdict = _judge("description", fact)
    facts.replay(verdict)
    if verdict.get("outcome") == "invalid":
        raise ValueError(f"技能说明最多 {_DESCRIPTION_LIMIT} 个字符。")
    return cleaned


def normalize_capabilities(values: Any) -> list[str]:
    """能力 id 列表：去空、去重、保序，超过上限直接报错而不是悄悄截断。"""
    facts = _SkillStoreFacts()
    fact, cleaned = _list_facts(values, facts)
    verdict = _judge("capabilities", fact)
    facts.replay(verdict)
    if verdict.get("outcome") == "invalid":
        if verdict.get("code") == "not_list":
            raise ValueError("capabilities 必须是字符串列表。")
        raise ValueError(f"单个技能最多声明 {_CAPABILITY_LIMIT} 项能力。")
    return [cleaned[i] for i in verdict.get("keep") or []]


def _normalize_str_list(values: Any) -> list[str]:
    facts = _SkillStoreFacts()
    fact, cleaned = _list_facts(values, facts)
    verdict = _judge("str_list", fact)
    facts.replay(verdict)
    return [cleaned[i] for i in verdict.get("keep") or []]


def normalize_dependencies(values: Any) -> list[dict[str, str]]:
    """收敛技能的依赖声明（V7 包格式）：``[{name, version}]``，形状不对的条目丢弃。

    解析期的严格校验在 ``skill_import.normalize_dependencies``；这里是落盘前
    的最后一道形状收敛，保证注册表里永远只有干净结构。
    """
    facts = _SkillStoreFacts()
    fact, local = _deps_facts(values, facts)
    verdict = _judge("dependencies", fact)
    facts.replay(verdict)
    return [local[i] for i in verdict.get("keep") or []]


def _check_source(source: Any) -> None:
    facts = _SkillStoreFacts()
    eq: list[bool] = []
    conv_ref = None
    for allowed in _ALLOWED_SOURCES:
        try:
            eq.append(bool(source == allowed))
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            conv_ref = facts.ref(exc)
            break
    verdict = _judge("source", {"conv_ref": conv_ref, "eq": eq})
    facts.replay(verdict)
    if verdict.get("outcome") == "invalid":
        raise ValueError(f"未知来源：{source}")


def _check_conflict(
    entries: list[tuple[bool, Any]], clean_name: str, message: Any,
) -> None:
    """Same-name conflict scan; ``entries`` are (skip, record)."""
    facts = _SkillStoreFacts()
    target = facts.token(clean_name.casefold())
    existing: list[dict[str, Any]] = []
    for skip, record in entries:
        if not isinstance(record, dict):
            existing.append({
                "is_dict": False, "skip": skip,
                "conv_ref": None, "token": -1,
            })
            continue
        if skip:
            existing.append({
                "is_dict": True, "skip": True,
                "conv_ref": None, "token": -1,
            })
            continue
        try:
            folded = str(record.get("name") or "").casefold()
            existing.append({
                "is_dict": True, "skip": False, "conv_ref": None,
                "token": facts.token(folded),
            })
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            existing.append({
                "is_dict": True, "skip": False,
                "conv_ref": facts.ref(exc), "token": -1,
            })
    verdict = _judge("conflict", {
        "target_token": target, "existing": existing,
    })
    facts.replay(verdict)
    if verdict.get("outcome") == "conflict":
        record = entries[int(verdict["index"])][1]
        raise SkillConflict(message(record))


class SkillStore(JsonDocumentStoreMixin):
    """技能清单的读写。实例很轻，每个请求 new 一个即可（无进程级缓存）。"""

    VERSION = 1
    _document_key = "skills"
    _document_empty_value = dict
    _document_label = "技能库"
    _document_shape = "version/skills"
    _document_error = SkillStoreError

    def __init__(self, path: Optional[str] = None) -> None:
        self.path = path or self._default_store_path()
        self._lock = threading.RLock()

    @staticmethod
    def _default_store_path() -> str:
        return workspace_store_path("jarvis_skills.json")

    # ------------------------------------------------------------------ #
    # Low-level IO
    # ------------------------------------------------------------------ #
    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    def list_records(self) -> list[dict[str, Any]]:
        document = self._load_document()
        records = [rec for rec in document["skills"].values() if isinstance(rec, dict)]
        records.sort(key=lambda rec: str(rec.get("created_at") or ""))
        return records

    def get(self, skill_id: str) -> dict[str, Any]:
        document = self._load_document()
        record = document["skills"].get(skill_id)
        if not isinstance(record, dict):
            raise SkillNotFound(skill_id)
        return record

    def find_by_name(self, name: str) -> Optional[dict[str, Any]]:
        clean_name = normalize_name(name)
        records = self.list_records()
        facts = _SkillStoreFacts()
        target = facts.token(clean_name.casefold())
        rows: list[dict[str, Any]] = []
        for record in records:
            try:
                folded = str(record.get("name") or "").casefold()
                rows.append({
                    "conv_ref": None, "token": facts.token(folded),
                })
            except BaseException as exc:  # noqa: BLE001 - 按旧序重放
                rows.append({
                    "conv_ref": facts.ref(exc), "token": -1,
                })
        verdict = _judge("find", {
            "target_token": target, "records": rows,
        })
        facts.replay(verdict)
        index = int(verdict.get("index", -1))
        return records[index] if index >= 0 else None

    # ------------------------------------------------------------------ #
    # Mutations
    # ------------------------------------------------------------------ #

    def create(
        self,
        *,
        name: Any,
        description: Any = "",
        source: str = "user",
        version: Any = "",
        author: Any = "",
        dependencies: Any = None,
        capabilities: Any = None,
        declared_permissions: Iterable[str] = (),
        permission_manifest: Any = None,
        declared_risk: Any = "",
        content: Optional[str] = None,
        origin: Optional[str] = None,
        # 技能页透明化 §5.4：新建技能默认**关**（安装后由人显式启用）；
        # 与 _install_parsed(enabled=False) 一致。显式传 enabled=True 的
        # 调用方（测试）不受影响。
        enabled: bool = False,
        fmt: str = "manual",
        license: Any = "",
        allowed_tools: Any = None,
        metadata: Any = None,
        raw_frontmatter: Any = None,
        has_scripts: bool = False,
        script_refs: Any = None,
        files: Any = None,
        name_source: str = "",
        import_report: Any = None,
        execution_allowed: bool = False,
        source_tier: Any = "",
        category: Any = "",
    ) -> dict[str, Any]:
        _check_source(source)
        clean_name = normalize_name(name)
        clean_description = normalize_description(description)
        clean_caps = normalize_capabilities(capabilities)
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                _check_conflict(
                    [(False, record)
                     for record in document["skills"].values()],
                    clean_name,
                    lambda record: (
                        f"已经存在同名技能「{record.get('name')}」，"
                        "请换个名字或直接编辑它。"
                    ),
                )
                stamp = _now()
                skill_id = f"skill_{uuid.uuid4().hex[:12]}"
                facts = _SkillStoreFacts()
                params: dict[str, Any] = {}
                local: dict[str, Any] = {}
                params["version"], local["version"] = _text_fact(
                    lambda: str(version or "").strip(), facts)
                params["author"], local["author"] = _text_fact(
                    lambda: str(author or "").strip(), facts)
                params["dependencies"], local["dependencies"] = (
                    _deps_facts(dependencies, facts))
                (params["declared_permissions"],
                 local["declared_permissions"]) = _list_facts(
                    declared_permissions, facts)
                manifest_fact: dict[str, Any] = {
                    "conv_ref": None,
                    "is_dict": isinstance(permission_manifest, dict),
                }
                local["permission_manifest"] = {}
                if manifest_fact["is_dict"]:
                    try:
                        local["permission_manifest"] = dict(
                            permission_manifest)
                    except BaseException as exc:  # noqa: BLE001
                        manifest_fact["conv_ref"] = facts.ref(exc)
                params["permission_manifest"] = manifest_fact
                params["declared_risk"], local["declared_risk"] = (
                    _text_fact(
                        lambda: str(declared_risk or "")
                        .strip().lower(), facts))
                try:
                    local["enabled"] = bool(enabled)
                    params["enabled"] = {"conv_ref": None}
                except BaseException as exc:  # noqa: BLE001
                    local["enabled"] = False
                    params["enabled"] = {"conv_ref": facts.ref(exc)}
                try:
                    fmt_value = fmt or _MANUAL_FORMAT
                    local["fmt"] = str(fmt_value)
                    params["fmt"] = {
                        "conv_ref": None,
                        "present": fmt_value is not _MANUAL_FORMAT,
                    }
                except BaseException as exc:  # noqa: BLE001
                    local["fmt"] = "manual"
                    params["fmt"] = {
                        "conv_ref": facts.ref(exc), "present": False,
                    }
                params["license"], local["license"] = _text_fact(
                    lambda: str(license or "").strip(), facts)
                params["allowed_tools"], local["allowed_tools"] = (
                    _list_facts(allowed_tools, facts))
                params["metadata"] = {
                    "is_dict": isinstance(metadata, dict)}
                params["raw_frontmatter"] = {
                    "is_dict": isinstance(raw_frontmatter, dict)}
                try:
                    local["has_scripts"] = bool(has_scripts)
                    params["has_scripts"] = {"conv_ref": None}
                except BaseException as exc:  # noqa: BLE001
                    local["has_scripts"] = False
                    params["has_scripts"] = {"conv_ref": facts.ref(exc)}
                params["script_refs"], local["script_refs"] = (
                    _list_facts(script_refs, facts))
                params["files"], local["files"] = _list_facts(
                    files, facts)
                params["name_source"], local["name_source"] = (
                    _text_fact(
                        lambda: str(name_source or ""), facts))
                params["import_report"] = {
                    "is_list": isinstance(import_report, list),
                    "rows": [
                        isinstance(row, dict)
                        for row in import_report[:_IMPORT_REPORT_LIMIT]
                    ] if isinstance(import_report, list) else [],
                }
                params["source_tier"], local["source_tier"] = (
                    _text_fact(
                        lambda: str(source_tier or "")
                        .strip().lower(), facts))
                params["category"], local["category"] = _text_fact(
                    lambda: str(category or "").strip(), facts)
                verdict = _judge("create_fields", params)
                facts.replay(verdict)
                plan = verdict.get("plan") or {}
                record = {
                    "id": skill_id,
                    "name": clean_name,
                    "description": clean_description,
                    "source": source,
                    "version": local["version"],
                    "author": local["author"][:plan["author_keep"]],
                    "dependencies": [
                        local["dependencies"][i]
                        for i in plan["dependencies"]
                    ],
                    "capabilities": clean_caps,
                    "declared_permissions": [
                        local["declared_permissions"][i]
                        for i in plan["declared_permissions"]
                    ],
                    "permission_manifest": (
                        local["permission_manifest"]
                        if plan["permission_manifest"] == "copy"
                        else {}
                    ),
                    "declared_risk": local["declared_risk"],
                    "content": content,
                    "origin": origin,
                    "enabled": local["enabled"],
                    "created_at": stamp,
                    "updated_at": stamp,
                    # ---- 兼容层元数据（旧记录没有这些键，读取时按默认值兜底）----
                    "format": (
                        local["fmt"] if plan["fmt"] == "use"
                        else "manual"
                    ),
                    "license": local["license"],
                    "allowed_tools": [
                        local["allowed_tools"][i]
                        for i in plan["allowed_tools"]
                    ],
                    "metadata": (
                        metadata_or_empty(metadata)
                        if plan["metadata"] == "passthrough" else {}
                    ),
                    "raw_frontmatter": (
                        metadata_or_empty(raw_frontmatter)
                        if plan["raw_frontmatter"] == "passthrough"
                        else {}
                    ),
                    "has_scripts": local["has_scripts"],
                    "script_refs": [
                        local["script_refs"][i]
                        for i in plan["script_refs"]
                    ],
                    "files": [
                        local["files"][i] for i in plan["files"]
                    ],
                    "name_source": local["name_source"],
                    "import_report": [
                        import_report[i]
                        for i in plan["import_report"]
                    ],
                    # 拍板结论：本版任何技能都不执行脚本，这个字段恒为 False。
                    "execution_allowed": False,
                    # S3-3：来源分级与技能库分类。旧记录没有这两键，
                    # 读取面按 resolve 规则兜底（见 skill_library）。
                    "source_tier": local["source_tier"],
                    "category": local["category"][:plan["category_keep"]],
                }
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)

    def update(
        self,
        skill_id: str,
        *,
        name: Any = None,
        description: Any = None,
    ) -> dict[str, Any]:
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                if name is not None:
                    clean_name = normalize_name(name)
                    _check_conflict(
                        [
                            (other_id == skill_id, other)
                            for other_id, other
                            in document["skills"].items()
                        ],
                        clean_name,
                        lambda other: (
                            f"已经存在同名技能「{other.get('name')}」，"
                            "请换个名字。"
                        ),
                    )
                    record["name"] = clean_name
                if description is not None:
                    record["description"] = normalize_description(
                        description)
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)

    def update_package_fields(
        self,
        skill_id: str,
        *,
        version: Any = None,
        author: Any = None,
        dependencies: Any = None,
        description: Any = None,
        source_tier: Any = None,
        category: Any = None,
        declared_permissions: Any = None,
        permission_manifest: Any = None,
    ) -> dict[str, Any]:
        """升级后同步包级字段（版本/作者/依赖/说明）。

        升级换的是包内容，注册表里的版本与依赖声明必须跟着换，否则列表里
        显示的还是旧版本、依赖核对也会对着旧声明做。只动这四个字段，
        名字/开关/绑定一律不碰。
        """
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                facts = _SkillStoreFacts()
                params: dict[str, Any] = {}
                local: dict[str, Any] = {}

                def _present(key: str, value: Any, produce: Any) -> None:
                    if value is None:
                        params[key] = {"present": False}
                        local[key] = None
                        return
                    fact, text = _text_fact(produce, facts)
                    fact["present"] = True
                    params[key] = fact
                    local[key] = text

                _present(
                    "version", version,
                    lambda: str(version or "").strip())
                _present(
                    "author", author,
                    lambda: str(author or "").strip())
                if dependencies is None:
                    params["dependencies"] = {"present": False}
                    local["dependencies"] = []
                else:
                    fact, rows = _deps_facts(dependencies, facts)
                    fact["present"] = True
                    params["dependencies"] = fact
                    local["dependencies"] = rows
                _present(
                    "description", description,
                    lambda: str(description or "").strip())
                _present(
                    "source_tier", source_tier,
                    lambda: str(source_tier or "").strip().lower())
                _present(
                    "category", category,
                    lambda: str(category or "").strip())
                if declared_permissions is None:
                    params["declared_permissions"] = {"present": False}
                    local["declared_permissions"] = []
                else:
                    fact, cleaned = _list_facts(
                        declared_permissions, facts)
                    fact["present"] = True
                    params["declared_permissions"] = fact
                    local["declared_permissions"] = cleaned
                manifest_fact: dict[str, Any] = {
                    "present": True, "conv_ref": None,
                    "is_dict": isinstance(permission_manifest, dict),
                }
                local["permission_manifest"] = {}
                if manifest_fact["is_dict"]:
                    try:
                        local["permission_manifest"] = dict(
                            permission_manifest)
                    except BaseException as exc:  # noqa: BLE001
                        manifest_fact["conv_ref"] = facts.ref(exc)
                params["permission_manifest"] = manifest_fact
                verdict = _judge("package_fields", params)
                facts.replay(verdict)
                if verdict.get("outcome") == "invalid":
                    raise ValueError(
                        f"技能说明最多 {_DESCRIPTION_LIMIT} 个字符。")
                plan = verdict.get("plan") or {}
                if "version" in plan:
                    record["version"] = local["version"]
                if "author" in plan:
                    record["author"] = local["author"][
                        :plan["author_keep"]]
                if "dependencies" in plan:
                    record["dependencies"] = [
                        local["dependencies"][i]
                        for i in plan["dependencies"]
                    ]
                if "description" in plan:
                    record["description"] = local["description"]
                if "source_tier" in plan:
                    record["source_tier"] = local["source_tier"]
                if "category" in plan:
                    record["category"] = local["category"][
                        :plan["category_keep"]]
                if "declared_permissions" in plan:
                    record["declared_permissions"] = [
                        local["declared_permissions"][i]
                        for i in plan["declared_permissions"]
                    ]
                if plan.get("permission_manifest") == "copy":
                    record["permission_manifest"] = (
                        local["permission_manifest"])
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)

    def set_metadata(self, skill_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """合并更新一条技能的 metadata（学习循环改审核状态用）。

        只动 metadata 一个键，不碰名字/开关/内容；key 必须是非空字符串。
        """
        judged_updates = metadata_updates_or_none(updates)
        if judged_updates is None:
            raise ValueError("metadata 更新形状无效")
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                metadata = metadata_or_empty(record.get("metadata"))
                metadata.update(judged_updates)
                record["metadata"] = metadata
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)

    def append_metadata_list(
        self, skill_id: str, key: str, item: Dict[str, Any], *, keep: int = 100,
    ) -> Dict[str, Any]:
        """锁内向 metadata 列表追加一条并截尾（并发追加不丢更新）。"""
        judged_key = metadata_key_or_none(key)
        judged_keep = metadata_keep_or_none(keep)
        if judged_key is None or judged_keep is None \
                or not isinstance(item, dict):
            raise ValueError("metadata 追加形状无效")
        judged_item = metadata_or_empty(item)
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                metadata = metadata_or_empty(record.get("metadata"))
                stored = metadata.get(judged_key)
                rows = [r for r in stored if isinstance(r, dict)] \
                    if isinstance(stored, list) else []
                rows.append(judged_item)
                metadata[judged_key] = rows[-judged_keep:]
                record["metadata"] = metadata
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)

    def delete(self, skill_id: str) -> Dict[str, Any]:
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                del document["skills"][skill_id]
                self._write_document(document)
                return dict(record)

    def set_enabled(self, skill_id: str, enabled: bool) -> Dict[str, Any]:
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = document["skills"].get(skill_id)
                if not isinstance(record, dict):
                    raise SkillNotFound(skill_id)
                record["enabled"] = bool(enabled)
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return dict(record)
