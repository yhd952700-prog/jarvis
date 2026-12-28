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
    metadata_appended_or_none, metadata_merged_or_none,
    metadata_or_empty,
)
from src.common.skill_value import (
    clean_skill_record, record_verdict_or_none,
    skill_body_or_none, skill_flag_or_none,
    skill_id_or_none, skill_label_or_none, skill_source_or_none,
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

    # skill-check-c: verdict backfill was unjudged (keep=[-1]
    # wrapped, keep=[999] crashed, garbage outcome read ok).
    # Only the exact TS shape consistent with the staged
    # facts passes; anything else fails closed, no record
    # is fabricated and nothing is stored.
    verdict = record_verdict_or_none(
        op, contract.judge(op, contract.GLOBAL_SPACE, params),
        params)
    if verdict is None:
        raise SkillStoreError("技能判定结果形状无效。")
    return verdict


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
            ref = verdict.get("ref")
            if type(ref) is not int \
                    or not 0 <= ref < len(self.errors):
                raise SkillStoreError("技能判定结果形状无效。")
            raise self.errors[ref]


def _list_facts(
    values: Any, facts: _SkillStoreFacts,
) -> tuple[dict[str, Any], list[str]]:
    """Typed facts + locally cleaned items for a string list."""
    if values is None:
        return {"kind": "none", "iter_ref": None, "items": []}, []
    if type(values) is str:
        raw_items: Any = [values]
        kind = "str"
    elif type(values) in (list, tuple, set, frozenset):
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
        if len(items) >= 10_000:
            # Bounded facts: unbounded iteration crashed the
            # sidecar body limit instead of a clean refusal.
            iter_ref = facts.ref(ValueError("列表条目过多。"))
            break
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            iter_ref = facts.ref(exc)
            break
        try:
            if item is not None and type(item) is not str:
                raise ValueError("列表条目必须是文本。")
            judged = skill_label_or_none(item, 512)
            if judged is None:
                raise ValueError("列表条目形状无效。")
            text = judged
            fact = {
                "conv_ref": None, "empty": not text,
                "code": facts.token(text),
            }
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            text = ""
            fact = {
                "conv_ref": facts.ref(exc), "empty": True, "code": -1,
            }
        items.append(fact)
        cleaned.append(text)
    return {"kind": kind, "iter_ref": iter_ref, "items": items}, cleaned


def _deps_facts(
    values: Any, facts: _SkillStoreFacts,
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """Typed facts + locally cleaned rows for storage dependencies."""
    if type(values) not in (list, tuple):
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
        if len(items) >= 1_000:
            iter_ref = facts.ref(ValueError("依赖条目过多。"))
            break
        try:
            item = next(iterator)
        except StopIteration:
            break
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            iter_ref = facts.ref(exc)
            break
        if type(item) is not dict:
            items.append({
                "is_dict": False, "conv_ref": None,
                "version_ref": None, "empty": True, "code": -1,
            })
            local.append({"name": "", "version": ""})
            continue
        try:
            judged_name = skill_label_or_none(
                dict.get(item, "name"), 512)
            if judged_name is None:
                raise ValueError("依赖名形状无效。")
            dep_name = judged_name
            fact = {
                "is_dict": True, "conv_ref": None,
                "version_ref": None, "empty": not dep_name,
                "code": facts.token(dep_name.casefold()),
            }
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            dep_name = ""
            fact = {
                "is_dict": True, "conv_ref": facts.ref(exc),
                "version_ref": None, "empty": True, "code": -1,
            }
        version = ""
        if fact["conv_ref"] is None and dep_name:
            try:
                judged_version = skill_label_or_none(
                    dict.get(item, "version"), 512)
                if judged_version is None:
                    raise ValueError("依赖版本形状无效。")
                version = judged_version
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


def _judged_label(value: Any, limit: int = 512) -> str:
    label = skill_label_or_none(value, limit)
    if label is None:
        raise ValueError("技能字段形状无效。")
    return label


def _return_record(record: Any) -> dict[str, Any]:
    cleaned = clean_skill_record(record)
    if cleaned is not None:
        return cleaned
    raw_id = dict.get(record, "id") if type(record) is dict else None
    return {"id": skill_id_or_none(raw_id) or ""}


def normalize_name(value: Any) -> str:
    """收敛技能名：去首尾空白、合并连续空白，并校验长度。"""
    facts = _SkillStoreFacts()
    fact, cleaned = _text_fact(
        lambda: _WS_RE.sub(
            " ", _judged_label(value, 100_000)).strip(), facts)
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

    def _desc() -> str:
        body = skill_body_or_none(value, 100_000)
        if value is not None and body is None:
            raise ValueError("技能说明形状无效。")
        return (body or "").strip()
    fact, cleaned = _text_fact(_desc, facts)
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


def _check_source(source: Any) -> str:
    # Exact canonical source only: an evil-eq object passed
    # every comparison, then crashed late at document write.
    canonical = skill_source_or_none(source)
    if canonical is None:
        raise ValueError("未知来源。")
    facts = _SkillStoreFacts()
    eq = [canonical == allowed for allowed in _ALLOWED_SOURCES]
    verdict = _judge("source", {"conv_ref": None, "eq": eq})
    facts.replay(verdict)
    if verdict.get("outcome") == "invalid":
        raise ValueError("未知来源。")
    return canonical


def _folded_name(value: Any) -> str:
    label = skill_label_or_none(value, 100_000)
    if not label:
        return ""
    return " ".join(label.split()).casefold()


def _check_conflict(
    entries: list[tuple[bool, Any, Any]],
    clean_name: str, message: Any,
) -> None:
    """Same-name conflict scan; entries are (skip, key, record).

    Only identity-reconciled rows count, and names fold with
    whitespace collapsed (stock "a  b" blocked creating
    "a b" -- before, the variant escaped and duplicated).
    """
    facts = _SkillStoreFacts()
    target = facts.token(_folded_name(clean_name))
    existing: list[dict[str, Any]] = []
    for skip, key, record in entries:
        cleaned = clean_skill_record(record)
        if cleaned is None or cleaned["id"] != key:
            existing.append({
                "is_dict": False, "skip": skip,
                "conv_ref": None, "code": -1,
            })
            continue
        if skip:
            existing.append({
                "is_dict": True, "skip": True,
                "conv_ref": None, "code": -1,
            })
            continue
        existing.append({
            "is_dict": True, "skip": False, "conv_ref": None,
            "code": facts.token(_folded_name(cleaned["name"])),
        })
    verdict = _judge("conflict", {
        "target_code": target, "existing": existing,
    })
    facts.replay(verdict)
    if verdict.get("outcome") == "conflict":
        record = entries[int(verdict["index"])][2]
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
        if path is not None and (type(path) is not str or not path):
            raise SkillStoreError("技能库路径形状无效。")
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
        # Identity reconciled: a row whose key disagrees with
        # its id listed under an id get() could not find (and
        # duplicated another row's id); such stock rows are
        # skipped on read, never deleted here.
        records = [
            cleaned
            for key, rec in document["skills"].items()
            if (cleaned := clean_skill_record(rec)) is not None
            and cleaned["id"] == key
        ]
        records.sort(key=lambda rec: rec.get("created_at") or "")
        return records

    def get(self, skill_id: str) -> dict[str, Any]:
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        document = self._load_document()
        cleaned = clean_skill_record(
            document["skills"].get(judged_id))
        if cleaned is None or cleaned["id"] != judged_id:
            raise SkillNotFound(judged_id)
        return cleaned

    @staticmethod
    def _record_or_raise(
            document: dict[str, Any], skill_id: str) -> dict[str, Any]:
        """Mutable stock row, or NotFound for bad/mismatched rows.

        Before, mutations trusted any dict row: set_enabled on
        a tampered row fake-succeeded and update resurrected it.
        """
        record = document["skills"].get(skill_id)
        cleaned = clean_skill_record(record)
        if cleaned is None or cleaned["id"] != skill_id:
            raise SkillNotFound(skill_id)
        return record

    def find_by_name(self, name: str) -> Optional[dict[str, Any]]:
        clean_name = normalize_name(name)
        records = self.list_records()
        facts = _SkillStoreFacts()
        target = facts.token(_folded_name(clean_name))
        rows: list[dict[str, Any]] = []
        for record in records:
            try:
                rows.append({
                    "conv_ref": None,
                    "code": facts.token(
                        _folded_name(record.get("name"))),
                })
            except BaseException as exc:  # noqa: BLE001 - 按旧序重放
                rows.append({
                    "conv_ref": facts.ref(exc), "code": -1,
                })
        verdict = _judge("find", {
            "target_code": target, "records": rows,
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
        source = _check_source(source)
        clean_content = skill_body_or_none(content)
        if content is not None and clean_content is None:
            raise ValueError("技能内容形状无效或过长。")
        clean_origin = skill_label_or_none(origin)
        if clean_origin is None:
            raise ValueError("技能来源形状无效。")
        clean_name = normalize_name(name)
        clean_description = normalize_description(description)
        clean_caps = normalize_capabilities(capabilities)
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                _check_conflict(
                    [(False, key, record) for key, record
                     in document["skills"].items()],
                    clean_name,
                    lambda record: (
                        f"已经存在同名技能「{skill_label_or_none(record.get('name'), 80) or '已有技能'}」，"
                        "请换个名字或直接编辑它。"
                    ),
                )
                stamp = _now()
                skill_id = f"skill_{uuid.uuid4().hex[:12]}"
                facts = _SkillStoreFacts()
                params: dict[str, Any] = {}
                local: dict[str, Any] = {}
                params["version"], local["version"] = _text_fact(
                    lambda: _judged_label(version), facts)
                params["author"], local["author"] = _text_fact(
                    lambda: _judged_label(author, 100_000), facts)
                params["dependencies"], local["dependencies"] = (
                    _deps_facts(dependencies, facts))
                (params["declared_permissions"],
                 local["declared_permissions"]) = _list_facts(
                    declared_permissions, facts)
                manifest_fact: dict[str, Any] = {
                    "conv_ref": None,
                    "is_dict": type(permission_manifest) is dict,
                }
                local["permission_manifest"] = {}
                if manifest_fact["is_dict"]:
                    try:
                        local["permission_manifest"] = (
                            metadata_or_empty(permission_manifest))
                    except BaseException as exc:  # noqa: BLE001
                        manifest_fact["conv_ref"] = facts.ref(exc)
                params["permission_manifest"] = manifest_fact
                params["declared_risk"], local["declared_risk"] = (
                    _text_fact(
                        lambda: _judged_label(declared_risk).lower(), facts))
                try:
                    flag = skill_flag_or_none(enabled)
                    if flag is None:
                        raise ValueError("enabled 形状无效。")
                    local["enabled"] = flag
                    params["enabled"] = {"conv_ref": None}
                except BaseException as exc:  # noqa: BLE001
                    local["enabled"] = False
                    params["enabled"] = {"conv_ref": facts.ref(exc)}
                try:
                    fmt_value = fmt or _MANUAL_FORMAT
                    local["fmt"] = _judged_label(fmt_value, 64)
                    if not local["fmt"]:
                        raise ValueError("format 形状无效。")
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
                    lambda: _judged_label(license), facts)
                params["allowed_tools"], local["allowed_tools"] = (
                    _list_facts(allowed_tools, facts))
                params["metadata"] = {
                    "is_dict": type(metadata) is dict}
                params["raw_frontmatter"] = {
                    "is_dict": type(raw_frontmatter) is dict}
                try:
                    flag = skill_flag_or_none(has_scripts)
                    if flag is None:
                        raise ValueError("has_scripts 形状无效。")
                    local["has_scripts"] = flag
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
                        lambda: _judged_label(name_source), facts))
                params["import_report"] = {
                    "is_list": type(import_report) is list,
                    "rows": [
                        type(row) is dict
                        for row in import_report[:_IMPORT_REPORT_LIMIT]
                    ] if type(import_report) is list else [],
                }
                params["source_tier"], local["source_tier"] = (
                    _text_fact(
                        lambda: _judged_label(source_tier).lower(), facts))
                params["category"], local["category"] = _text_fact(
                    lambda: _judged_label(category, 100_000), facts)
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
                    "content": clean_content,
                    "origin": clean_origin or None,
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
                        metadata_or_empty(import_report[i])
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
                return _return_record(record)

    def update(
        self,
        skill_id: str,
        *,
        name: Any = None,
        description: Any = None,
    ) -> dict[str, Any]:
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
                if name is not None:
                    clean_name = normalize_name(name)
                    _check_conflict(
                        [
                            (other_id == skill_id, other_id, other)
                            for other_id, other
                            in document["skills"].items()
                        ],
                        clean_name,
                        lambda other: (
                            f"已经存在同名技能「{skill_label_or_none(other.get('name'), 80) or '已有技能'}」，"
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
                return _return_record(record)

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
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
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
                    lambda: _judged_label(version))
                _present(
                    "author", author,
                    lambda: _judged_label(author, 100_000))
                if dependencies is None:
                    params["dependencies"] = {"present": False}
                    local["dependencies"] = []
                else:
                    fact, rows = _deps_facts(dependencies, facts)
                    fact["present"] = True
                    params["dependencies"] = fact
                    local["dependencies"] = rows

                def _pkg_desc() -> str:
                    body = skill_body_or_none(description, 100_000)
                    if body is None:
                        raise ValueError("技能说明形状无效。")
                    return body.strip()
                _present("description", description, _pkg_desc)
                _present(
                    "source_tier", source_tier,
                    lambda: _judged_label(source_tier).lower())
                _present(
                    "category", category,
                    lambda: _judged_label(category, 100_000))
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
                    "is_dict": type(permission_manifest) is dict,
                }
                local["permission_manifest"] = {}
                if manifest_fact["is_dict"]:
                    try:
                        local["permission_manifest"] = (
                            metadata_or_empty(permission_manifest))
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
                return _return_record(record)

    def set_metadata(self, skill_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """合并更新一条技能的 metadata（学习循环改审核状态用）。

        只动 metadata 一个键，不碰名字/开关/内容；key 必须是非空字符串。
        """
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        if type(updates) is not dict:
            raise ValueError("metadata 更新形状无效")
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
                metadata = metadata_merged_or_none(
                    record.get("metadata"), updates)
                if metadata is None:
                    raise ValueError("metadata 更新形状无效")
                record["metadata"] = metadata
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return _return_record(record)

    def append_metadata_list(
        self, skill_id: str, key: str, item: Dict[str, Any], *, keep: int = 100,
    ) -> Dict[str, Any]:
        """锁内向 metadata 列表追加一条并截尾（并发追加不丢更新）。"""
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        if type(item) is not dict:
            raise ValueError("metadata 追加形状无效")
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
                metadata = metadata_appended_or_none(
                    record.get("metadata"), key, item, keep)
                if metadata is None:
                    raise ValueError("metadata 追加形状无效")
                record["metadata"] = metadata
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return _return_record(record)

    def delete(self, skill_id: str) -> Dict[str, Any]:
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
                del document["skills"][skill_id]
                self._write_document(document)
                return _return_record(record)

    def set_enabled(self, skill_id: str, enabled: bool) -> Dict[str, Any]:
        judged_id = skill_id_or_none(skill_id)
        if judged_id is None:
            raise SkillNotFound("unknown")
        skill_id = judged_id
        with _PROCESS_WRITE_LOCK:
            with self._lock:
                document = self._load_document()
                record = self._record_or_raise(document, skill_id)
                flag = skill_flag_or_none(enabled)
                if flag is None:
                    raise ValueError("enabled 形状无效。")
                record["enabled"] = flag
                record["updated_at"] = _now()
                document["skills"][skill_id] = record
                self._write_document(document)
                return _return_record(record)
