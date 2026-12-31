"""技能包解析：把外来格式收敛成 ``SkillStore`` 能存的一份字段。

支持两种输入：

1. **Agent Skills**（``SKILL.md`` + YAML frontmatter）。按规范读取
   ``name`` / ``description`` / ``license`` / ``allowed-tools`` / ``metadata``，
   其余未知键**原样保留**并写进 ``import_report``，绝不假装支持。
2. **本机 JSON 技能清单**（``name`` / ``description`` / ``capabilities`` 等）。

明确**不**支持、并在错误里说清楚的：

* MCP server 配置（``mcpServers``）—— 那是工具源，不是技能，正确入口是工具中心；
* 常驻技能进程（``runtime.mode: service``）—— 0.3.0 只做一次性脚本，常驻
  需要另一套生命周期设计，这里明确拒绝，不偷偷放行。

诚实边界
--------
* 本模块只做"读懂"，不执行脚本；真正的执行在 ``skill_runtime``，首次运行必须
  Boss 授权，且只是"受限执行"，不是沙箱。
* ``execution_allowed`` 表示"声明了可执行入口"，不等于"已授权"；授权状态由
  ``skill_runtime.SkillApprovalStore`` 单独维护。
* zip / 目录包由 ``skill_install`` 负责安全解包与校验，本模块只解析单个
  ``SKILL.md`` / JSON 清单的语义。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import Version

from src.common.markdown_structure import first_heading, first_paragraph
from src.common.sanitize_value import judged_text
from src.common.version_value import judged_strict_version_text

from .skill_manifest import SkillManifestError, normalize_permission_manifest
from src.common.policy_value import EMPTY_DOT_SEGMENTS, TRUTHY_WORDS


class SkillImportError(ValueError):
    """导入内容不可解析。消息面向用户，必须能直接展示。"""


class McpConfigDetected(SkillImportError):
    """导入的是 MCP server 配置（工具源），不是技能。"""


#: 正文里出现这些形态就记为"引用了脚本"（只登记，不执行）。
_SCRIPT_REF_RE = re.compile(
    r"(?i)(?:\./)?(scripts?/[A-Za-z0-9_.\-/]+\.[A-Za-z0-9]+)"
)

#: frontmatter 里**已映射**到内部字段的键；其余键一律进 import_report。
_MAPPED_KEYS = (
    "name", "description", "license", "allowed-tools", "metadata", "runtime",
    "author", "dependencies", "version", "capabilities", "source_tier",
    "category", "categories", "permissions",
)

#: 来源分级（S3-3 外部技能包安全）：包来自哪里决定执行策略。
#: ``own`` 机主自有 / ``official`` 官方出品 / ``third_party`` 第三方。
#: 未声明时导入一律按最保守的 ``third_party`` 落盘（见 resolve_source_tier）。
SOURCE_TIERS = ("own", "official", "third_party")


def normalize_source_tier(raw: Any) -> str:
    """收敛包声明的来源分级；声明了非法值直接报错，不静默降级。"""
    text = _as_text(raw).strip().lower()
    if not text:
        return ""
    if text not in SOURCE_TIERS:
        raise SkillImportError(
            f"source_tier「{text}」不合法，只能是 own / official / third_party。"
        )
    return text


def resolve_source_tier(declared: str, *, record_source: str) -> str:
    """安装落盘时的最终分级：包声明优先；没声明按记录来源保守推导。

    导入的包没声明 → ``third_party``（外部包安全口径：先当外人）；
    机主手写/学到的技能（source=user/learned）没声明 → ``own``。
    """
    if declared:
        return declared
    if record_source in ("user", "learned"):
        return "own"
    return "third_party"


#: 技能包最多声明多少条依赖（V7 包格式）；超出多半是把能力清单误填进依赖。
MAX_DEPENDENCIES = 20

#: 技能版本严格门：只认数字点分（``1.2.0``），预发布/本地段/v 前缀不猜。
#: 解析与比较本身委托 packaging.Version（src 唯一版本权威），本门只收紧
#: 接受面，不再手写 split/int/补零比较。
_STRICT_VERSION_RE = re.compile(r"^[0-9]+(?:\.[0-9]+)*$")

#: 依赖约束的唯一判定权威是 ``packaging.specifiers.SpecifierSet``
#: （PEP 440；packaging 已是直接依赖，Apache-2.0 OR BSD-2-Clause）。
#: 分享包可声明完整区间（``>=1.0,<2.0`` / ``~=1.4`` / ``==1.2.*`` /
#: ``!=1.5``），不再只有手写正则的 ``>=最低版本``。本层只收紧接受面：
#: 约束内每个版本仍须过上面的严格门（``==x.*`` 的前缀除外），
#: ``===`` 任意字符串相等与环境 marker 不接受——技能版本面没有这些语义。
_DEP_OPERATORS = (">=", "<=", "~=", "==", "!=", ">", "<")
_CONSTRAINT_HINT = "（支持 >=、<、==、~= 等版本区间，如 >=1.0,<2.0）"


def parse_constraint(constraint: str) -> Optional[SpecifierSet]:
    """把约束串解析为 ``SpecifierSet``；空串为任意版本，解析不了返回 None。

    只认真文本（version-check 续批 b）：容器/float/bool 绝不
    str() 强转成约束，读 None（未知，不装作满足）。
    """
    if constraint is None:
        text = ""
    elif isinstance(constraint, str):
        text = constraint.strip()
    else:
        return None
    if not text:
        return SpecifierSet()
    if any(not segment.strip() for segment in text.split(",")):
        return None
    try:
        specifiers = SpecifierSet(text)
    except InvalidSpecifier:
        return None
    if not len(specifiers):
        return None
    for specifier in specifiers:
        if specifier.operator not in _DEP_OPERATORS:
            return None
        version = specifier.version
        if version.endswith(".*"):
            if specifier.operator not in ("==", "!="):
                return None
            version = version[:-2]
        if not _STRICT_VERSION_RE.match(version):
            return None
    return specifiers


def parse_strict_version(value: str) -> Optional[Version]:
    """严格门内解析为 ``packaging.Version``；门外/解析不了返回 None（不猜）。

    判定委托 version_value：只认数字点分真文本，float 1.20
    绝不强转成 1.2、容器绝不 repr 强转。
    """
    text = judged_strict_version_text(value)
    if text is None:
        return None
    return Version(text)


def parse_version_parts(value: str) -> Optional[Tuple[int, ...]]:
    """把 ``1.2.0`` 解析成可比较的元组；解析不了返回 None（不猜）。"""
    parsed = parse_strict_version(value)
    return parsed.release if parsed is not None else None


def version_satisfies(installed: str, constraint: str) -> Optional[bool]:
    """已装版本是否满足约束区间。任一侧解析不了返回 None（未知，不装作满足）。"""
    if constraint is None or (isinstance(constraint, str)
                              and not constraint.strip()):
        return True
    specifiers = parse_constraint(constraint)
    have = parse_strict_version(installed)
    if specifiers is None or have is None:
        return None
    return specifiers.contains(have, prereleases=False)


def normalize_dependencies(raw: Any) -> list[dict[str, str]]:
    """把清单里的依赖声明收敛成 ``[{name, version}]``（version 为约束串或空）。

    接受三种写法：``"技能名"``、``"技能名>=1.2,<2.0"``、
    ``{"name": "技能名", "version": ">=1.2,<2.0"}``（version 也可写
    min_version，裸版本号按 ``>=`` 最低版本收敛，旧语义不变）。
    约束串落盘为 SpecifierSet 规范形（单个 ``>=x`` 与旧版逐字一致）。
    形状不对直接报错：依赖解析不了就等于没法核对，绝不静默丢弃或放行。

    判定唯一权威在 TS 核心（dual-engine 143A，
    sidecar/src/skill-dependency-judgement.ts，IPC
    skill.dependency，global_legacy 信封）；本适配器只提取
    typed facts（形状/存在布尔、casefold 等值 token、
    packaging 约束探针结果）并本地回填技能名/约束原文与
    错误文案——原文不进 IPC。核心不可用 fail-closed 抛错，
    不编造依赖判定。packaging 仍是版本约束权威探针。
    """
    from src.dual_engine import skill_dependency as contract

    errors: list[BaseException] = []

    def _ref(exc: BaseException) -> int:
        errors.append(exc)
        return len(errors) - 1

    tokens: dict[str, int] = {}

    def _token(folded: str) -> int:
        if folded not in tokens:
            tokens[folded] = len(tokens)
        return tokens[folded]

    items: list[dict[str, Any]] = []
    local: list[dict[str, Any]] = []
    iter_ref = None
    if raw is None:
        raw_kind = "none"
    elif isinstance(raw, (list, tuple)):
        raw_kind = "list"
        iterator = None
        try:
            iterator = iter(raw)
        except BaseException as exc:  # noqa: BLE001 - 按旧序重放
            iter_ref = _ref(exc)
        while iterator is not None:
            try:
                item = next(iterator)
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001 - 按旧序重放
                iter_ref = _ref(exc)
                break
            fact: dict[str, Any] = {
                "kind": "other", "conv_ref": None, "sep_error": False,
                "version_error": False, "name_present": False,
                "constraint_present": False, "constraint_ok": True,
                "constraint_ref": None, "name_token": -1,
                "casefold_ref": None,
            }
            entry: dict[str, Any] = {
                "item": item, "name": "", "constraint": "",
                "canonical": "", "raw_version": "",
            }
            if isinstance(item, str):
                fact["kind"] = "str"
                try:
                    text = item.strip()
                    cut = min(
                        (text.find(op) for op in ("<", ">", "=", "!", "~")
                         if op in text),
                        default=-1,
                    )
                    if cut >= 0:
                        name = text[:cut].strip()
                        constraint = text[cut:].strip()
                    else:
                        name, constraint = text, ""
                    sep_error = any(ch in name for ch in ",;")
                except BaseException as exc:  # noqa: BLE001
                    fact["conv_ref"] = _ref(exc)
                    items.append(fact)
                    local.append(entry)
                    continue
                entry["name"] = name
                entry["constraint"] = constraint
                fact["sep_error"] = sep_error
                fact["name_present"] = bool(name)
                fact["constraint_present"] = bool(constraint)
            elif isinstance(item, dict):
                fact["kind"] = "dict"
                try:
                    name = _as_text(item.get("name"))
                    raw_version = (
                        _as_text(item.get("version"))
                        or _as_text(item.get("min_version"))
                    )
                except BaseException as exc:  # noqa: BLE001
                    fact["conv_ref"] = _ref(exc)
                    items.append(fact)
                    local.append(entry)
                    continue
                entry["name"] = name
                entry["raw_version"] = raw_version
                fact["name_present"] = bool(name)
                if raw_version:
                    if raw_version[0] in "<>=!~":
                        entry["constraint"] = raw_version
                    elif parse_version_parts(raw_version) is not None:
                        entry["constraint"] = f">={raw_version}"
                    else:
                        fact["version_error"] = True
                    fact["constraint_present"] = bool(entry["constraint"])
            else:
                items.append(fact)
                local.append(entry)
                continue
            blocked = (
                fact["sep_error"] or fact["version_error"]
                or not fact["name_present"]
            )
            if not blocked and fact["constraint_present"]:
                try:
                    specifiers = parse_constraint(entry["constraint"])
                    fact["constraint_ok"] = specifiers is not None
                    if specifiers is not None:
                        entry["canonical"] = str(specifiers)
                except BaseException as exc:  # noqa: BLE001
                    fact["constraint_ref"] = _ref(exc)
                    blocked = True
            if not blocked and fact["constraint_ok"]:
                try:
                    fact["name_token"] = _token(entry["name"].casefold())
                except BaseException as exc:  # noqa: BLE001
                    fact["casefold_ref"] = _ref(exc)
            items.append(fact)
            local.append(entry)
    else:
        raw_kind = "other"

    verdict = contract.judge("normalize", contract.GLOBAL_SPACE, {
        "raw_kind": raw_kind, "iter_ref": iter_ref, "items": items,
    })
    # dependency-check-b: verdict backfill judged against the
    # staged facts; garbage fails closed, never drops deps.
    from src.common.dependency_value import normalize_verdict_or_none

    verdict = normalize_verdict_or_none(
        verdict, raw_kind, items, iter_ref, MAX_DEPENDENCIES)
    if verdict is None:
        raise contract.SkillDependencyContractError(
            "skill dependency verdict unavailable")
    outcome = verdict.get("outcome")
    if outcome == "replay":
        raise errors[verdict["ref"]]
    if outcome == "invalid":
        code = verdict.get("code")
        index = verdict.get("index", 0)
        entry = local[index] if index < len(local) else {}
        if code == "not_list":
            raise SkillImportError("技能清单的 dependencies 必须是列表。")
        if code == "unparsable_item":
            raise SkillImportError(
                f"依赖声明无法解析：「{entry.get('item')}」。")
        if code == "unparsable_other":
            raise SkillImportError(
                f"依赖声明无法解析：{entry.get('item')!r}。")
        if code == "version_unparsable":
            raise SkillImportError(
                f"依赖「{entry.get('name')}」的版本约束无法解析："
                f"「{entry.get('raw_version')}」{_CONSTRAINT_HINT}。")
        if code == "missing_name":
            raise SkillImportError("依赖声明缺少技能名。")
        if code == "constraint_unparsable":
            raise SkillImportError(
                f"依赖「{entry.get('name')}」的版本约束无法解析："
                f"「{entry.get('constraint')}」{_CONSTRAINT_HINT}。")
        if code == "too_many":
            raise SkillImportError(
                f"依赖声明过多（{verdict.get('count', 0)} 条，"
                f"上限 {MAX_DEPENDENCIES} 条）。")
        raise SkillImportError("依赖声明无法解析。")
    return [
        {"name": local[i]["name"], "version": local[i]["canonical"]}
        for i in verdict.get("keep") or []
    ]


#: 脚本运行默认上限。执行时以 ``runtime.limits`` 覆盖，但不会超过上限。
DEFAULT_LIMITS: Dict[str, int] = {
    "memory_mb": 256,
    "job_memory_mb": 512,
    "cpu_seconds": 30,
    "timeout_seconds": 60,
    "max_processes": 4,
    "max_output_bytes": 65536,
}

_LIMIT_BOUNDS: Dict[str, Tuple[int, int]] = {
    "memory_mb": (32, 2048),
    "job_memory_mb": (64, 4096),
    "cpu_seconds": (1, 300),
    "timeout_seconds": (1, 300),
    "max_processes": (1, 8),
    "max_output_bytes": (1024, 256 * 1024),
}

INTERPRETER_SUFFIX: Dict[str, Tuple[str, ...]] = {
    "python": (".py",),
    "node": (".js", ".mjs", ".cjs"),
    "powershell": (".ps1",),
}

_ENTRY_ID_RE = re.compile(r"^[a-z0-9_-]{1,32}$")
_ENV_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
_FORBIDDEN_ENV = frozenset(
    {"PATH", "PYTHONPATH", "PYTHONHOME", "NODE_OPTIONS", "PSModulePath", "COMSPEC", "PATHEXT"}
)

#: 兜底名称：规范里 name 是必填，但缺了也不能叫 "SKILL"。
_PLACEHOLDER_NAME = "未命名技能（导入时缺少 name）"

#: 文件名主干落在这些值上时不能当名称用（否则会出现叫「SKILL」的技能）。
_FILENAME_STEMS_NOT_NAMES = frozenset({"skill", "index", "readme", "main"})


@dataclass
class ImportedSkill:
    """解析结果：能落盘的一组字段 + 一份如实的映射报告。"""

    name: str
    description: str = ""
    version: str = ""
    author: str = ""
    dependencies: List[Dict[str, str]] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)
    permissions: List[str] = field(default_factory=list)
    permission_manifest: Dict[str, Any] = field(default_factory=dict)
    declared_risk: str = ""
    content: Optional[str] = None
    format: str = "agent-skill"
    origin: str = ""
    license: str = ""
    allowed_tools: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    raw_frontmatter: Dict[str, Any] = field(default_factory=dict)
    has_scripts: bool = False
    script_refs: List[str] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    name_source: str = "frontmatter"
    import_report: List[Dict[str, Any]] = field(default_factory=list)
    runtime: Dict[str, Any] = field(default_factory=dict)
    # S3-3：来源分级（own/official/third_party，空=未声明，安装时保守推导）
    # 与技能库分类（单个主分类字符串，展示/筛选面用）。
    source_tier: str = ""
    category: str = ""

    @property
    def execution_allowed(self) -> bool:
        # 只表示"声明了可执行入口"；是否已授权由运行时授权表决定。
        return bool((self.runtime or {}).get("entrypoints"))


def _runtime_error(message: str) -> SkillImportError:
    return SkillImportError(f"runtime 声明不合法：{message}")


def _runtime_bool(value: Any, field: str) -> bool:
    """frontmatter loader 保留 yes/no 等 slug 字面，true/false 也以
    字符串到达；布尔字段必须显式解析，绝不能 bool("false") 放行联网。"""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in TRUTHY_WORDS:
            return True
        if normalized in ("false", "no", "off", "0", ""):
            return False
    raise _runtime_error(f"{field} 必须是 true/false。")


def _normalize_script_path(value: Any) -> str:
    text = _as_text(value)
    if not text:
        raise _runtime_error("entrypoints[].script 不能为空。")
    normalized = text.replace("\\", "/")
    if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise _runtime_error(f"脚本路径「{text}」必须是包内相对路径，不能是绝对路径。")
    parts = normalized.split("/")
    if any(part in EMPTY_DOT_SEGMENTS for part in parts):
        raise _runtime_error(f"脚本路径「{text}」不能包含 .. 或空路径段。")
    if len(normalized) > 240:
        raise _runtime_error("脚本路径超过 240 字符。")
    return "/".join(parts)


def normalize_runtime(raw: Any) -> Dict[str, Any]:
    """把 SKILL.md 的 ``runtime`` 块收敛成可执行声明；未声明返回 ``{}``。

    任何不合法都抛 ``SkillImportError``（安装失败），不做"猜一个默认值"的兜底。
    """
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise _runtime_error("必须是键值对象（YAML mapping）。")
    mode = raw.get("mode")
    if mode not in (None, "", "oneshot", "script"):
        if str(mode).strip().lower() == "service":
            raise SkillImportError(
                "本版不支持常驻技能进程（runtime.mode=service）。"
                "常驻需要独立生命周期设计，0.3.0 只支持一次性脚本。"
            )
        raise _runtime_error(f"不认识的 mode「{mode}」。")

    raw_limits = raw.get("limits") or {}
    if not isinstance(raw_limits, dict):
        raise _runtime_error("limits 必须是键值对象。")
    limits = dict(DEFAULT_LIMITS)
    for key, value in raw_limits.items():
        if key not in DEFAULT_LIMITS:
            raise _runtime_error(f"不认识的资源上限「{key}」。")
        if isinstance(value, bool) or not isinstance(value, int):
            raise _runtime_error(f"limits.{key} 必须是整数。")
        low, high = _LIMIT_BOUNDS[key]
        if not (low <= value <= high):
            raise _runtime_error(
                f"limits.{key}={value} 超出允许范围 {low}..{high}。"
            )
        limits[key] = value

    raw_entries = raw.get("entrypoints")
    if not isinstance(raw_entries, list) or not raw_entries:
        raise _runtime_error("entrypoints 必须是非空列表。")
    if len(raw_entries) > 16:
        raise _runtime_error("一个技能最多声明 16 个 entrypoint。")
    entrypoints: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_entries):
        if not isinstance(item, dict):
            raise _runtime_error(f"entrypoints[{index}] 必须是键值对象。")
        entry_id = _as_text(item.get("id"))
        if not _ENTRY_ID_RE.match(entry_id):
            raise _runtime_error(
                f"entrypoints[{index}].id「{entry_id}」只能是小写字母、数字、_、-，长度 1..32。"
            )
        if entry_id in seen:
            raise _runtime_error(f"entrypoint id「{entry_id}」重复。")
        seen.add(entry_id)
        interpreter = _as_text(item.get("interpreter")).lower()
        if interpreter not in INTERPRETER_SUFFIX:
            raise _runtime_error(
                f"entrypoints[{entry_id}].interpreter 必须是 python / node / powershell。"
            )
        script = _normalize_script_path(item.get("script"))
        if not script.lower().endswith(INTERPRETER_SUFFIX[interpreter]):
            allowed = "、".join(INTERPRETER_SUFFIX[interpreter])
            raise _runtime_error(
                f"entrypoints[{entry_id}] 的脚本「{script}」与解释器 {interpreter} 不匹配（允许 {allowed}）。"
            )
        stdin_mode = _as_text(item.get("stdin") or "json").lower()
        if stdin_mode not in ("json", "text", "none"):
            raise _runtime_error(f"entrypoints[{entry_id}].stdin 必须是 json / text / none。")
        result_mode = _as_text(item.get("result") or "json").lower()
        if result_mode not in ("json", "text"):
            raise _runtime_error(f"entrypoints[{entry_id}].result 必须是 json / text。")
        cwd = _as_text(item.get("cwd") or "workspace").lower()
        if cwd not in ("workspace", "skill"):
            raise _runtime_error(f"entrypoints[{entry_id}].cwd 必须是 workspace / skill。")
        args_raw = item.get("args") or []
        if not isinstance(args_raw, list) or len(args_raw) > 16:
            raise _runtime_error(f"entrypoints[{entry_id}].args 必须是最多 16 项的列表。")
        args: List[str] = []
        for arg in args_raw:
            text = _as_text(arg)
            if len(text) > 256:
                raise _runtime_error(f"entrypoints[{entry_id}] 的静态参数过长。")
            args.append(text)
        env_raw = item.get("env") or {}
        if not isinstance(env_raw, dict) or len(env_raw) > 16:
            raise _runtime_error(f"entrypoints[{entry_id}].env 必须是最多 16 项的键值对象。")
        env: Dict[str, str] = {}
        for key, value in env_raw.items():
            key_text = str(key)
            if not _ENV_KEY_RE.match(key_text):
                raise _runtime_error(f"环境变量名「{key_text}」不合法。")
            if key_text.upper() in _FORBIDDEN_ENV:
                raise _runtime_error(f"不允许覆盖环境变量「{key_text}」。")
            value_text = _as_text(value)
            if len(value_text) > 1024:
                raise _runtime_error(f"环境变量「{key_text}」的值超过 1024 字符。")
            env[key_text] = value_text
        entrypoints.append(
            {
                "id": entry_id,
                "label": _as_text(item.get("label")) or entry_id,
                "interpreter": interpreter,
                "script": script,
                "args": args,
                "stdin": stdin_mode,
                "result": result_mode,
                "network": _runtime_bool(item.get("network"), f"entrypoints[{entry_id}].network"),
                "cwd": cwd,
                "env": env,
            }
        )
    return {"limits": limits, "entrypoints": entrypoints}


def _report(
    target: List[Dict[str, Any]],
    *,
    field_name: str,
    value: Any,
    status: str,
    note: str,
) -> None:
    target.append(
        {"field": field_name, "value": value, "status": status, "note": note}
    )


def split_frontmatter(text: str) -> Tuple[Dict[str, Any], str, bool]:
    """拆出 YAML frontmatter（委托 python-frontmatter 单出口）。

    返回 ``(frontmatter, body, found)``。``found=False`` 表示没有
    frontmatter 或不可解析 —— 调用方据此走"普通 Markdown"路径，
    并把这个事实写进 import_report，而不是把整篇正文当成 YAML 猜。
    分界+解析唯一权威见 ``src/common/skill_frontmatter.py``。
    """
    from src.common.skill_frontmatter import parse_skill_frontmatter

    result = parse_skill_frontmatter(text)
    if result.status != "ok" or result.data is None:
        return {}, text, False
    return result.data, result.body, True


def _as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _as_str_list(value: Any) -> List[str]:
    """``allowed-tools`` 规范里是空格分隔字符串，也兼容 YAML 列表。"""
    if value is None:
        return []
    if isinstance(value, str):
        return [part for part in re.split(r"[\s,]+", value) if part]
    if isinstance(value, (list, tuple, set)):
        out: List[str] = []
        for item in value:
            text = _as_text(item)
            if text and text not in out:
                out.append(text)
        return out
    return []


def _directory_of(filename: str) -> str:
    normalized = (judged_text(filename) or "").replace("\\", "/").strip("/")
    if "/" not in normalized:
        return ""
    return normalized.rsplit("/", 1)[0].strip("/")


def _filename_stem(filename: str) -> str:
    base = (judged_text(filename) or "").replace("\\", "/").rsplit("/", 1)[-1]
    if "." in base:
        base = base.rsplit(".", 1)[0]
    return base.strip().strip(". ")


def _detect_scripts(text: str) -> Tuple[bool, List[str]]:
    refs: List[str] = []
    for match in _SCRIPT_REF_RE.finditer(text or ""):
        ref = match.group(1).strip()
        if ref and ref not in refs:
            refs.append(ref)
    return bool(refs), refs


def is_mcp_config(document: Any) -> bool:
    if not isinstance(document, dict):
        return False
    for key in ("mcpServers", "mcp_servers", "mcp"):
        if key in document:
            value = document.get(key)
            if isinstance(value, (dict, list)) and value:
                return True
    return False


def parse_upload(filename: str, text: str) -> ImportedSkill:
    """按扩展名分派；不认识的格式直接报错，不做"猜一个格式"的兜底。"""
    name = judged_text(filename) or ""
    suffix = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if suffix == "json":
        return parse_json_manifest(name, text)
    if suffix == "md":
        return parse_agent_skill(name, text)
    shown = "".join(
        ch if ch.isprintable() else " " for ch in name)[:80].strip()
    raise SkillImportError(
        f"本版只支持 .md（Agent Skills）与 .json（本机技能清单）"
        f"（收到「{shown or '未命名文件'}」）。"
    )


def _resolve_name(
    *,
    frontmatter_name: str,
    filename: str,
    body: str,
    report: List[Dict[str, Any]],
) -> Tuple[str, str]:
    """名称优先级：frontmatter.name → 目录名 → 首个标题 → 文件名主干 → 占位。

    绝不让 ``SKILL.md`` 的文件名主干变成技能名（规范里 name 必填；缺了要如实
    说明，而不是造一个叫「SKILL」的技能）。
    """
    if frontmatter_name:
        return frontmatter_name, "frontmatter"
    directory = _directory_of(filename)
    if directory:
        _report(
            report,
            field_name="name",
            value=None,
            status="defaulted",
            note=f"frontmatter 未提供 name，已按目录名「{directory}」兜底。",
        )
        return directory, "directory"
    heading = first_heading(body)
    if heading:
        _report(
            report,
            field_name="name",
            value=None,
            status="defaulted",
            note=f"frontmatter 未提供 name，已按正文首个标题「{heading}」兜底。",
        )
        return heading, "heading"
    stem = _filename_stem(filename)
    if stem and stem.casefold() not in _FILENAME_STEMS_NOT_NAMES:
        _report(
            report,
            field_name="name",
            value=None,
            status="defaulted",
            note=f"frontmatter 未提供 name，已按文件名「{stem}」兜底。",
        )
        return stem, "filename"
    _report(
        report,
        field_name="name",
        value=None,
        status="defaulted",
        note=(
            "frontmatter 未提供 name，文件名（如 SKILL.md）不能当技能名，"
            "已使用占位名；建议补充 name 后重新导入。"
        ),
    )
    return _PLACEHOLDER_NAME, "placeholder"


def parse_agent_skill(filename: str, text: str) -> ImportedSkill:
    """解析 Agent Skills 的 ``SKILL.md``（有 frontmatter）或普通 Markdown。"""
    report: List[Dict[str, Any]] = []
    frontmatter, body, found = split_frontmatter(text)
    if not found:
        _report(
            report,
            field_name="frontmatter",
            value=None,
            status="absent",
            note="未检测到可解析的 YAML frontmatter，已按普通 Markdown 读取标题与首段。",
        )
    raw_name = _as_text(frontmatter.get("name"))
    name, name_source = _resolve_name(
        frontmatter_name=raw_name, filename=filename, body=body, report=report
    )
    description = _as_text(frontmatter.get("description")) or first_paragraph(body)
    if not description:
        _report(
            report,
            field_name="description",
            value=None,
            status="empty",
            note="frontmatter 与正文都没有说明；技能列表里会显示为空。",
        )

    license_text = _as_text(frontmatter.get("license"))
    allowed_tools = _as_str_list(frontmatter.get("allowed-tools"))
    metadata_raw = frontmatter.get("metadata")
    if metadata_raw is not None and not isinstance(metadata_raw, dict):
        _report(
            report,
            field_name="metadata",
            value=metadata_raw,
            status="stored_raw",
            note="metadata 不是键值对象，已按原值保存，未参与任何判定。",
        )
        metadata_raw = {"_raw": metadata_raw}
    metadata = dict(metadata_raw or {})

    if license_text:
        _report(
            report,
            field_name="license",
            value=license_text,
            status="stored_raw",
            note="已保存展示；本机不做许可证合规校验。",
        )
    if allowed_tools:
        _report(
            report,
            field_name="allowed-tools",
            value=allowed_tools,
            status="stored_raw",
            note=(
                "已保存展示；本版不执行脚本，allowed-tools 不产生任何实际权限，"
                "也不会被当成所需能力。"
            ),
        )
    if metadata:
        _report(
            report,
            field_name="metadata",
            value=metadata,
            status="stored_raw",
            note="原样保存，未参与风险/能力判定。",
        )

    for key, value in frontmatter.items():
        if key in _MAPPED_KEYS:
            continue
        _report(
            report,
            field_name=key,
            value=value,
            status="unsupported",
            note="Agent Skills 扩展字段：本机只存原文，不理解其语义。",
        )

    # V7 包格式：作者与依赖。顶层键优先，其次 metadata 里的同名键。
    author = _as_text(frontmatter.get("author")) or _as_text(metadata.get("author"))
    deps_raw = frontmatter.get("dependencies")
    if deps_raw is None:
        deps_raw = metadata.get("dependencies")
    dependencies = normalize_dependencies(deps_raw)
    if author:
        _report(
            report,
            field_name="author",
            value=author,
            status="mapped",
            note="作者声明，已保存展示；不做身份核验。",
        )
    if dependencies:
        _report(
            report,
            field_name="dependencies",
            value=dependencies,
            status="mapped",
            note=(
                f"声明依赖 {len(dependencies)} 个已装技能；安装时逐条核对，"
                "缺失或版本不足会拒绝安装。"
            ),
        )

    # S3-3：来源分级与分类（顶层键优先，其次 metadata 同名键）。
    source_tier = normalize_source_tier(
        frontmatter.get("source_tier") or metadata.get("source_tier")
    )
    category = _as_text(frontmatter.get("category")) or _as_text(
        metadata.get("category")
    )
    if not category:
        cats = _as_str_list(frontmatter.get("categories"))
        category = cats[0] if cats else ""
    capabilities = _as_str_list(frontmatter.get("capabilities"))
    if source_tier:
        _report(
            report,
            field_name="source_tier",
            value=source_tier,
            status="mapped",
            note=(
                "包自报的来源分级，已保存并在安装面如实呈现；"
                "分级只影响执行策略（第三方默认沙箱+首跑必审），不做身份核验。"
            ),
        )
    else:
        _report(
            report,
            field_name="source_tier",
            value=None,
            status="defaulted",
            note="包未声明来源分级，安装时按第三方（third_party）保守处理。",
        )

    try:
        permission_manifest = normalize_permission_manifest(
            frontmatter.get("permissions")
            if frontmatter.get("permissions") is not None
            else metadata.get("permissions")
        )
    except SkillManifestError as exc:
        raise SkillImportError(str(exc)) from exc
    if permission_manifest["permissions"]:
        _report(
            report,
            field_name="permissions",
            value=permission_manifest["permissions"],
            status="mapped",
            note="权限清单已按权限中心词表校验；高风险声明装前须显式确认，声明不等于授权。",
        )
    runtime = normalize_runtime(frontmatter.get("runtime"))
    if runtime:
        entrypoints = runtime.get("entrypoints") or []
        _report(
            report,
            field_name="runtime",
            value=[entry["id"] for entry in entrypoints],
            status="mapped",
            note=(
                f"已识别 {len(entrypoints)} 个可执行入口；"
                "首次运行需要 Boss 确认，之后可记住该入口。"
            ),
        )

    has_scripts, script_refs = _detect_scripts(text)
    if runtime:
        has_scripts = True
        for entry in runtime.get("entrypoints") or []:
            if entry["script"] not in script_refs:
                script_refs.append(entry["script"])
    if has_scripts and not runtime:
        _report(
            report,
            field_name="scripts",
            value=script_refs,
            status="stored_raw",
            note=(
                "正文提到脚本，但 frontmatter 没有 runtime.entrypoints，"
                "本机不会执行这些脚本；只能当作资料。"
            ),
        )
    if any(tool.casefold() in ("bash", "shell", "python") for tool in allowed_tools):
        _report(
            report,
            field_name="allowed-tools.execution",
            value=allowed_tools,
            status="stored_raw",
            note=(
                "allowed-tools 只存原文，不产生执行权限；"
                "真正能跑的脚本必须在 runtime.entrypoints 里逐个声明。"
            ),
        )

    return ImportedSkill(
        name=name,
        description=description,
        version=_as_text(frontmatter.get("version")),
        author=author,
        dependencies=dependencies,
        content=text,
        format="agent-skill",
        origin=filename,
        license=license_text,
        allowed_tools=allowed_tools,
        metadata=metadata,
        raw_frontmatter=dict(frontmatter),
        has_scripts=has_scripts,
        script_refs=script_refs,
        files=[filename],
        name_source=name_source,
        import_report=report,
        runtime=runtime,
        capabilities=capabilities,
        permissions=list(permission_manifest["permissions"]),
        permission_manifest=permission_manifest,
        source_tier=source_tier,
        category=category,
    )


def parse_json_manifest(filename: str, text: str) -> ImportedSkill:
    """解析本机 JSON 技能清单；MCP 配置在这里被识别并拒绝。"""
    try:
        document = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SkillImportError(
            f"技能 JSON 解析失败：{exc.msg}（第 {exc.lineno} 行）。"
        ) from exc
    if not isinstance(document, dict):
        raise SkillImportError("技能 JSON 顶层必须是对象。")
    if is_mcp_config(document):
        raise McpConfigDetected(
            "这是 MCP server 配置，不是技能。MCP 请到工具中心配置；"
            "技能中心只接收 .md（Agent Skills）或 .json 技能清单。"
        )

    report: List[Dict[str, Any]] = []
    name = _as_text(document.get("name"))
    if not name:
        stem = _filename_stem(filename)
        directory = _directory_of(filename)
        if directory:
            name = directory
            source = "directory"
        elif stem and stem.casefold() not in _FILENAME_STEMS_NOT_NAMES:
            name = stem
            source = "filename"
        else:
            name = _PLACEHOLDER_NAME
            source = "placeholder"
        _report(
            report,
            field_name="name",
            value=None,
            status="defaulted",
            note=f"JSON 缺少 name，已按 {source} 兜底。",
        )
    else:
        source = "frontmatter"

    description = document.get("description") or ""
    if not isinstance(description, str):
        raise SkillImportError("技能 JSON 的 description 必须是字符串。")
    version = document.get("version") or ""
    if not isinstance(version, (str, int, float)):
        raise SkillImportError("技能 JSON 的 version 必须是字符串。")
    capabilities = document.get("capabilities") or []
    try:
        permission_manifest = normalize_permission_manifest(
            document.get("permissions")
        )
    except SkillManifestError as exc:
        raise SkillImportError(str(exc)) from exc
    permissions = list(permission_manifest["permissions"])
    declared_risk = document.get("risk") or ""
    if not isinstance(declared_risk, str):
        raise SkillImportError("技能 JSON 的 risk 必须是字符串。")

    known = {
        "name", "description", "version", "capabilities", "permissions", "risk",
        "license", "allowed-tools", "allowed_tools", "metadata", "runtime",
        "scripts", "mcpServers", "author", "dependencies",
        "source_tier", "category", "categories",
    }
    for key, value in document.items():
        if key in known:
            continue
        _report(
            report,
            field_name=key,
            value=value,
            status="unsupported",
            note="本机 JSON 技能清单不识别该字段，只存原文。",
        )

    license_text = _as_text(document.get("license"))
    allowed_tools = _as_str_list(document.get("allowed-tools") or document.get("allowed_tools"))
    metadata_raw = document.get("metadata")
    metadata = dict(metadata_raw) if isinstance(metadata_raw, dict) else {}
    if license_text:
        _report(
            report,
            field_name="license",
            value=license_text,
            status="stored_raw",
            note="已保存展示；本机不做许可证合规校验。",
        )
    if allowed_tools:
        _report(
            report,
            field_name="allowed-tools",
            value=allowed_tools,
            status="stored_raw",
            note="已保存展示；allowed-tools 不影响执行权限，能跑的脚本见 runtime.entrypoints。",
        )
    if metadata:
        _report(
            report,
            field_name="metadata",
            value=metadata,
            status="stored_raw",
            note="原样保存，未参与风险/能力判定。",
        )

    # V7 包格式：作者与依赖（顶层键，其次 metadata 同名键）。
    author = _as_text(document.get("author")) or _as_text(metadata.get("author"))
    deps_raw = document.get("dependencies")
    if deps_raw is None:
        deps_raw = metadata.get("dependencies")
    dependencies = normalize_dependencies(deps_raw)
    if author:
        _report(
            report,
            field_name="author",
            value=author,
            status="mapped",
            note="作者声明，已保存展示；不做身份核验。",
        )
    if dependencies:
        _report(
            report,
            field_name="dependencies",
            value=dependencies,
            status="mapped",
            note=(
                f"声明依赖 {len(dependencies)} 个已装技能；安装时逐条核对，"
                "缺失或版本不足会拒绝安装。"
            ),
        )

    # S3-3：来源分级与分类（顶层键优先，其次 metadata 同名键）。
    source_tier = normalize_source_tier(
        document.get("source_tier") or metadata.get("source_tier")
    )
    category = _as_text(document.get("category")) or _as_text(
        metadata.get("category")
    )
    if not category:
        cats = _as_str_list(document.get("categories"))
        category = cats[0] if cats else ""

    runtime = normalize_runtime(document.get("runtime"))
    if runtime:
        entrypoints = runtime.get("entrypoints") or []
        _report(
            report,
            field_name="runtime",
            value=[entry["id"] for entry in entrypoints],
            status="mapped",
            note=(
                f"已识别 {len(entrypoints)} 个可执行入口；"
                "首次运行需要 Boss 确认，之后可记住该入口。"
            ),
        )

    return ImportedSkill(
        name=name,
        description=description,
        version=str(version),
        source_tier=source_tier,
        category=category,
        author=author,
        dependencies=dependencies,
        capabilities=list(capabilities) if isinstance(capabilities, (list, tuple)) else [],
        permissions=permissions,
        permission_manifest=permission_manifest,
        declared_risk=declared_risk,
        content=None,
        format="jarvis-json",
        origin=filename,
        license=license_text,
        allowed_tools=allowed_tools,
        metadata=metadata,
        raw_frontmatter=dict(document),
        has_scripts=bool(runtime),
        script_refs=[entry["script"] for entry in (runtime.get("entrypoints") or [])],
        files=[filename],
        name_source=source,
        import_report=report,
        runtime=runtime,
    )
