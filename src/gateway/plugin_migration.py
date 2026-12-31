"""旧插件（plugins/）→ V7 技能包迁移工具（S3-3）。

旧插件是 ``plugins/<name>/<name>_plugin.py`` + ``plugin_base.BasePlugin``
的类式格式；V7 技能包是 SKILL.md 清单 + 脚本入口。本模块只做两件事：

1. **盘点**（``inventory``）：纯 AST 静态分析，逐个登记每个旧插件的
   元数据（名/版本/作者/分类/能力）、导入面与风险标记（联网、文件写、
   子进程、第三方依赖、实例状态），并给出可迁性分类与原因。不执行
   任何插件代码。
2. **转换**（``convert_plugin``）：把一个可迁插件转成 V7 技能包目录：
   原插件源码近乎原样进包（只把 ``from ..plugin_base import`` 改写为
   包内 ``plugin_base``），另配一个通用分发脚本 ``run.py`` 作为唯一
   入口（按 ``op`` 调能力方法），SKILL.md 里如实声明来源分级
   ``official``（旧插件均为 Jarvis AI OS Team 出品）、分类与能力。

分类口径（``classify``，S3-5 复核版，逐项源码实证）：
- 真实联网调用点或 requires_internet 声明 → 可迁但入口声明
  ``network: true``（沙箱声明∧审批双闸）；声明联网且核心能力被
  initialize(config) 凭据键把守的 → ``blocked_network``（无配置通道）
- 模块级硬依赖非标准库模块 → ``blocked_third_party_deps``；
  守卫式可选导入不阻塞（插件自带降级即原始语义）
- 写向插件自算固定位置、或子进程调用 → ``blocked_file_io``；
  写目标源自调用方参数的由审计钩子关进运行目录，不阻塞
- ``__init__`` 实例状态按写入点分类：跨调用累积数据（data）→
  ``blocked_stateful``；缓存/派生/配置类不阻塞
- 以上都没有 → ``migratable``（简单无状态工具类，本期迁移对象）

迁不动的不是丢弃：盘点结果全量进迁移清单，逐个带原因。
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import sys
from typing import Any, Dict, List, Optional

from src.common.migration_value import (
    analysis_or_empty,
    flag as _flag,
    meta_label as _meta_label,
    meta_text as _meta_text,
    name_list as _name_list,
    presence as _presence,
    verdict_or_none as _verdict_or_none,
)

_NETWORK_MODULES = {"requests", "urllib", "socket", "http", "ftplib", "smtplib"}
_WRITE_CALLS = {"os.remove", "os.unlink", "os.rename", "os.makedirs", "shutil.rmtree",
                "shutil.move", "shutil.copy", "shutil.copy2"}


def _literal(node: ast.AST) -> Any:
    try:
        return ast.literal_eval(node)
    except (ValueError, SyntaxError):
        return None


def _metadata_kwargs(tree: ast.Module) -> Dict[str, Any]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = ""
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            if name == "PluginMetadata":
                out: Dict[str, Any] = {}
                for kw in node.keywords:
                    if kw.arg:
                        out[kw.arg] = _literal(kw.value)
                return out
    return {}


def _plugin_class(tree: ast.Module) -> str:
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                base_name = base.id if isinstance(base, ast.Name) else (
                    base.attr if isinstance(base, ast.Attribute) else ""
                )
                if base_name == "BasePlugin":
                    return node.name
    return ""


def _capabilities(tree: ast.Module) -> List[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "get_capabilities":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return):
                    value = _literal(sub.value)
                    if isinstance(value, list):
                        return _name_list(value)
    return []


def _public_methods(tree: ast.Module, class_name: str) -> List[str]:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return [
                item.name
                for item in node.body
                if isinstance(item, ast.FunctionDef)
                and not item.name.startswith("_")
                and item.name not in (
                    "initialize", "activate", "deactivate", "shutdown",
                    "get_capabilities", "get_metadata", "get_status",
                )
            ]
    return []


_LIFECYCLE_METHODS = {"__init__", "initialize", "activate", "deactivate", "shutdown"}
# socket 的纯本地地址换算函数：不产生任何网络流量（不触发 connect/
# getaddrinfo 审计事件），不能仅凭 import socket 就判联网。
_SOCKET_LOCAL_FUNCS = {
    "inet_pton", "inet_ntop", "inet_aton", "inet_ntoa",
    "htonl", "htons", "ntohl", "ntohs",
}
_SOCKET_NET_FUNCS = {"create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex"}
_STATE_MUTATORS = {"append", "extend", "pop", "clear", "update", "add", "discard", "remove", "setdefault", "insert"}


def _parent_map(tree: ast.AST) -> Dict[int, ast.AST]:
    parents: Dict[int, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[id(child)] = node
    return parents


def _enclosing_function(parents: Dict[int, ast.AST], node: ast.AST) -> Optional[ast.FunctionDef]:
    cur = parents.get(id(node))
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return cur  # type: ignore[return-value]
        cur = parents.get(id(cur))
    return None


def _is_guarded_import(parents: Dict[int, ast.AST], node: ast.AST) -> bool:
    """导入是否被守卫：位于函数/类体内或 try 块内 = 运行时可选依赖，
    导入失败不会让模块加载失败（插件自带 _has_* 降级路径）。"""
    cur = parents.get(id(node))
    while cur is not None:
        if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Try)):
            return True
        cur = parents.get(id(cur))
    return False


def _dotted_name(node: ast.AST) -> str:
    parts: List[str] = []
    cur: Optional[ast.AST] = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _expr_names(expr: ast.AST) -> set:
    return {n.id for n in ast.walk(expr) if isinstance(n, ast.Name)}


def _write_target_kind(
    call: ast.Call,
    func: ast.FunctionDef,
) -> str:
    """写调用的目标路径来源：caller（源自调用方传入的参数，沙箱审计钩子
    会把实际落点强制关进运行目录）/ fixed（插件自算的固定位置）。"""
    if not call.args:
        return "fixed"
    target = call.args[0]
    params = {
        a.arg for a in (
            list(func.args.posonlyargs) + list(func.args.args) + list(func.args.kwonlyargs)
        )
    }
    params.discard("self")
    params.discard("cls")
    # 收集本函数内 变量 -> 赋值表达式 的映射，做有限深度的来源回溯。
    local_defs: Dict[str, ast.AST] = {}
    for sub in ast.walk(func):
        if isinstance(sub, ast.Assign) and len(sub.targets) == 1 and isinstance(sub.targets[0], ast.Name):
            local_defs[sub.targets[0].id] = sub.value
        elif isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name) and sub.value is not None:
            local_defs[sub.target.id] = sub.value
    seen: set = set()
    frontier = list(_expr_names(target))
    depth = 0
    while frontier and depth < 4:
        depth += 1
        nxt: List[str] = []
        for name in frontier:
            if name in seen:
                continue
            seen.add(name)
            if name in params:
                return "caller"
            if name in local_defs:
                nxt.extend(_expr_names(local_defs[name]))
        frontier = nxt
    return "fixed"


_MAX_PLUGIN_SOURCE_CHARS = 8 * 1024 * 1024


def _read_plugin_source(path: str) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        source = handle.read(_MAX_PLUGIN_SOURCE_CHARS + 1)
    if len(source) > _MAX_PLUGIN_SOURCE_CHARS:
        raise ValueError(
            f"插件源码超过 {_MAX_PLUGIN_SOURCE_CHARS // (1024 * 1024)} MB，拒绝解析")
    return source


def _analyze(path: str) -> Dict[str, Any]:
    source = _read_plugin_source(path)
    tree = ast.parse(source)
    parents = _parent_map(tree)
    meta = _metadata_kwargs(tree)
    class_name = _plugin_class(tree)
    imports: List[str] = []
    hard_imports: set = set()
    for node in ast.walk(tree):
        mods: List[str] = []
        if isinstance(node, ast.Import):
            mods = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            # 相对导入（from ..plugin_base import）是包内模块，不算外部依赖。
            mods = [node.module.split(".")[0]]
        for mod in mods:
            imports.append(mod)
            if not _is_guarded_import(parents, node):
                hard_imports.add(mod)
    stdlib = getattr(sys, "stdlib_module_names", set())
    third_party = sorted(
        {m for m in hard_imports if m not in stdlib and m not in ("plugins", "plugin_base", "src")}
    )
    optional_imports = sorted(
        {m for m in imports if m not in stdlib and m not in ("plugins", "plugin_base", "src")}
        - set(third_party)
    )
    network = sorted({m for m in imports if m in _NETWORK_MODULES})
    # 真实联网调用点：仅 import socket/urllib 不算（inet_pton、urllib.parse
    # 都是纯本地换算）；requests.* / urlopen / http.client / socket 连接族
    # 与任意对象的 .connect() 才算。
    network_calls: set = set()
    dotted_calls = set()
    write_targets: List[Dict[str, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        dotted = _dotted_name(func) if isinstance(func, ast.Attribute) else (
            func.id if isinstance(func, ast.Name) else ""
        )
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            dotted_calls.add(f"{func.value.id}.{func.attr}")
        root = dotted.split(".")[0] if dotted else ""
        if root == "requests" or dotted.startswith("urllib.request.") or dotted == "urlopen" \
                or dotted.startswith("http.client."):
            network_calls.add(dotted)
        elif root == "socket" and dotted.split(".")[-1] in _SOCKET_NET_FUNCS:
            network_calls.add(dotted)
        elif isinstance(func, ast.Attribute) and func.attr in ("connect", "connect_ex") \
                and not (isinstance(func.value, ast.Name) and func.value.id in ("self", "cls")):
            network_calls.add(dotted)
        # 写目标判定（open 写模式 / 写删类调用）。
        is_write = False
        label = ""
        if isinstance(func, ast.Name) and func.id == "open":
            mode = ""
            if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
                mode = str(node.args[1].value)
            for kw in node.keywords:
                if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                    mode = str(kw.value.value)
            if any(ch in mode for ch in "wax+"):
                is_write, label = True, "open(write)"
        elif dotted in _WRITE_CALLS:
            is_write, label = True, dotted
        if is_write:
            enclosing = _enclosing_function(parents, node)
            kind = _write_target_kind(node, enclosing) if enclosing is not None else "fixed"
            write_targets.append({"call": label, "target": kind})
    write_calls = sorted({t["call"] for t in write_targets})
    has_open_write = any(t["call"] == "open(write)" for t in write_targets)
    fixed_write_calls = sorted({t["call"] for t in write_targets if t["target"] == "fixed"})
    has_subprocess = "subprocess" in imports or bool(dotted_calls & {"os.system", "os.popen"})
    # __init__ 里给 self 建可变容器 = 有实例状态；再按写入点给每个属性分类：
    # cache（名字含 cache，值是入参的确定性备忘）/ derived（只在生命周期
    # 方法或 __init__ 调用的初始化助手里写，源自常量/默认）/ config（在
    # initialize 里由 config 写入，是配置面，逐调用传参有等价物）/
    # data（能力方法跨调用累积的用户数据/结果， 一次性进程保不住）。
    stateful_attrs: List[str] = []
    class_node: Optional[ast.ClassDef] = None
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            class_node = node
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == "__init__":
                    for sub in ast.walk(item):
                        targets: List[ast.AST] = []
                        if isinstance(sub, ast.Assign) and isinstance(
                            sub.value, (ast.List, ast.Dict, ast.Set)
                        ):
                            targets = list(sub.targets)
                        elif isinstance(sub, ast.AnnAssign) and isinstance(
                            sub.value, (ast.List, ast.Dict, ast.Set)
                        ):
                            targets = [sub.target]
                        for target in targets:
                            if (
                                isinstance(target, ast.Attribute)
                                and isinstance(target.value, ast.Name)
                                and target.value.id == "self"
                            ):
                                stateful_attrs.append(target.attr)
    stateful_detail: Dict[str, str] = {}
    if class_node is not None and stateful_attrs:
        methods = {
            item.name: item
            for item in class_node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        init_helpers = set()
        init_fn = methods.get("__init__")
        if init_fn is not None:
            for sub in ast.walk(init_fn):
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                    init_helpers.add(sub.func.attr)
        lifecycle = _LIFECYCLE_METHODS | init_helpers
        for attr in sorted(set(stateful_attrs)):
            write_funcs: set = set()
            config_written = False
            for fname, fn in methods.items():
                for sub in ast.walk(fn):
                    hit = False
                    if isinstance(sub, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                        tgts = list(sub.targets) if isinstance(sub, ast.Assign) else [sub.target]
                        for tgt in tgts:
                            base = tgt.value if isinstance(tgt, ast.Subscript) else tgt
                            if (
                                isinstance(base, ast.Attribute)
                                and base.attr == attr
                                and isinstance(base.value, ast.Name)
                                and base.value.id == "self"
                            ):
                                hit = True
                    elif isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) \
                            and sub.func.attr in _STATE_MUTATORS \
                            and isinstance(sub.func.value, ast.Attribute) \
                            and sub.func.value.attr == attr \
                            and isinstance(sub.func.value.value, ast.Name) \
                            and sub.func.value.value.id == "self":
                        hit = True
                    if hit:
                        write_funcs.add(fname)
                        if fname == "initialize" and "config" in _expr_names(sub):
                            config_written = True
            if "cache" in attr:
                category = "cache"
            elif write_funcs and write_funcs <= lifecycle:
                category = "derived"
            elif config_written:
                category = "config"
            elif not write_funcs:
                category = "derived"
            else:
                category = "data"
            stateful_detail[attr] = category
    # initialize 是否从 config 读凭据类键（api_key/token/secret）：技能入口
    # 无配置通道（run.py 只调 initialize() 无参），这类插件的核心能力在
    # 技能形态下永远拿不到凭据。
    credential_gated = False
    if class_node is not None:
        for item in class_node.body:
            if isinstance(item, ast.FunctionDef) and item.name == "initialize":
                for sub in ast.walk(item):
                    keys: List[str] = []
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) \
                            and sub.func.attr == "get" and sub.args \
                            and isinstance(sub.args[0], ast.Constant):
                        keys.append(str(sub.args[0].value))
                    elif isinstance(sub, ast.Subscript) and isinstance(sub.slice, ast.Constant):
                        keys.append(str(sub.slice.value))
                    for key in keys:
                        low = key.lower()
                        if "api_key" in low or "apikey" in low or "token" in low or "secret" in low:
                            credential_gated = True
    return {
        "meta": meta,
        "class_name": class_name,
        "capabilities": _capabilities(tree) or _public_methods(tree, class_name),
        "imports": sorted(set(imports)),
        "third_party_imports": third_party,
        "optional_imports": optional_imports,
        "network_imports": network,
        "network_calls": sorted(network_calls),
        "credential_gated": credential_gated,
        "write_calls": write_calls,
        "open_write": has_open_write,
        "fixed_write_calls": fixed_write_calls,
        "subprocess": has_subprocess,
        "stateful_attrs": sorted(set(stateful_attrs)),
        "stateful_detail": stateful_detail,
    }


def _classify_facts(analysis: dict[str, Any]) -> dict[str, bool]:
    """Presence facts for the TS core; names/texts stay local.

    Fact extraction only -- the blocker order and notes
    selection are the TS core's judgement, not reimplemented
    here.
    """
    analysis = analysis_or_empty(analysis)
    meta = analysis_or_empty(analysis.get("meta"))
    detail = analysis_or_empty(analysis.get("stateful_detail"))
    return {
        "requires_internet": _flag(meta.get("requires_internet")),
        "has_network_calls": _presence(analysis.get("network_calls")),
        "credential_gated": _presence(analysis.get("credential_gated")),
        "has_third_party": _presence(analysis.get("third_party_imports")),
        "has_optional": _presence(analysis.get("optional_imports")),
        "subprocess": _presence(analysis.get("subprocess")),
        "has_fixed_write": _presence(analysis.get("fixed_write_calls")),
        "has_param_write": _presence(analysis.get("write_calls"))
        or _presence(analysis.get("open_write")),
        "has_data_state": any(c == "data" for c in detail.values()),
        "has_soft_state": any(
            c in ("cache", "derived", "config") for c in detail.values()),
    }


def _classify_reason(
    analysis: dict[str, Any], verdict: dict[str, Any],
) -> str:
    """Refill the exact reason text locally from the verdict kind.

    Wording only: which blocker/note applies was decided by
    the TS core; the joined names never crossed IPC.
    """
    analysis = analysis_or_empty(analysis)
    verdict = _verdict_or_none(verdict) or {}
    kind = verdict.get("reason_kind")
    if kind == "blocked_network":
        return (
            "声明联网且核心能力需 initialize(config) 注入凭据"
            "（api_key/token 类键）；技能入口无配置通道（run.py 无参调用 "
            "initialize），凭据永远注入不了，迁后核心能力仍不可用。"
            "待技能配置通道落地后与 network:true 转换一并解。"
        )
    if kind == "blocked_third_party_deps":
        return (
            "模块级硬依赖非标准库模块 "
            + ", ".join(_name_list(analysis.get("third_party_imports")))
            + "；导入失败即整包不可用，沙箱环境不保证这些包存在，需先解决依赖打包。"
        )
    if kind == "blocked_subprocess":
        return (
            "有子进程调用（subprocess/os.system）；子进程写盘不经 "
            "Python 审计钩子，运行目录文件狱对它不生效，迁后「沙箱已验」"
            "名不副实。待沙箱补子进程级文件狱或改走进程内实现后再迁。"
        )
    if kind == "blocked_fixed_write":
        return (
            "有写向插件自算固定位置的文件调用（"
            + ", ".join(_name_list(analysis.get("fixed_write_calls")))
            + "）；超出运行目录写权的沙箱口径，需改造成只写运行目录后再迁。"
        )
    detail = analysis_or_empty(analysis.get("stateful_detail"))
    if kind == "blocked_stateful":
        data_attrs = sorted(a for a, c in detail.items() if c == "data")
        return (
            "__init__ 建有跨调用累积数据 "
            + ", ".join(data_attrs)
            + "（由能力方法逐调用写入、后续调用读取）；技能包入口是一次性"
            "进程且沙箱无 per-skill 持久数据面，状态无处外置，迁后语义必变。"
            "待持久数据面落地后再迁。"
        )
    notes: list[str] = []
    for note in verdict.get("notes") or []:
        if note == "network":
            notes.append(
                "联网经入口声明 network:true + 带 network 标记的审批放行"
                "（沙箱 effective_network 强制，fail-closed 不变）"
            )
        elif note == "optional":
            notes.append(
                "可选依赖 "
                + ", ".join(_name_list(analysis.get("optional_imports")))
                + " 为守卫式导入，缺席时走插件自带降级路径（原始语义）"
            )
        elif note == "param_write":
            notes.append(
                "文件写目标源自调用方参数，沙箱审计钩子强制关进运行目录"
            )
        elif note == "soft_state":
            soft = sorted(
                f"{a}({c})" for a, c in detail.items()
                if c in ("cache", "derived", "config")
            )
            notes.append(
                "实例状态经写入点复核为缓存/派生/配置类（"
                + ", ".join(soft)
                + "），逐进程重建结果一致"
            )
    reason = "可机械转换为一次性脚本入口"
    if notes:
        reason += "；" + "；".join(notes)
    return reason + "。"


def classify(
    analysis: dict[str, Any], *, client: Any = None,
    space_id: str | None = None,
) -> dict[str, Any]:
    """返回 {status, reason, needs_network}；status=migratable 时 reason 说明迁法。

    S3-5 复核后的口径（逐项有源码实证，见 S3-5 终账清单）：
    - 联网只认真实联网调用点 / requires_internet 声明；socket 本地换算
      （inet_pton 等）与 urllib.parse 纯解析不算联网。真联网插件可迁：
      转换时入口声明 network: true，沙箱只在审批记录带 network 标记时
      放行（effective_network，声明∧审批缺一不可，fail-closed 不变）。
      例外：声明联网且核心能力被 initialize(config) 的凭据键把守的，
      技能入口无配置通道（run.py 无参调 initialize），凭据永远注入
      不了 → 仍 blocked_network。
    - 第三方依赖只认模块级未守卫导入；函数内/try 内的守卫式导入是
      插件自带的可选依赖（_has_* 降级是其原始语义），不阻塞。
    - 文件写只认插件自算固定位置的写与子进程（子进程写盘不经审计
      钩子，文件狱管不住）；目标源自调用方参数的写由沙箱审计钩子
      强制关进运行目录，与平台口径一致，不阻塞。
    - 实例状态按写入点分类：cache/derived/config 不阻塞（值是入参的
      确定性备忘、源自常量/配置，逐进程重建结果一致）；data（能力
      方法跨调用累积的用户数据/结果）仍阻塞——沙箱运行目录逐次
      新建、无 per-skill 持久数据面，外置无处可放。

    判定唯一权威是 TS 核心 sidecar/src/plugin-migration.ts
    （IPC plugin.migration，global_legacy 桶）；本函数只提取
    存在性事实、本地回填 reason 文案。核心不可用 fail-closed
    抛错，绝不编造可迁结论（inventory/convert 随之抛错）。
    """
    from src.dual_engine import plugin_migration as contract

    core = client or contract.default_client()
    raw = core.call(
        "classify",
        contract.envelope_space_id(space_id),
        _classify_facts(analysis),
    )
    verdict = _verdict_or_none(raw)
    if verdict is None:
        raise ValueError("plugin migration core returned a malformed verdict")
    return {
        "status": verdict["status"],
        "needs_network": verdict["needs_network"],
        "reason": _classify_reason(analysis, verdict),
    }


def inventory(plugins_dir: str) -> List[Dict[str, Any]]:
    """全量盘点：plugins_dir 下每个插件目录一行，含可迁性与原因。"""
    if not isinstance(plugins_dir, (str, os.PathLike)):
        raise ValueError("plugins_dir must be a path")
    rows: List[Dict[str, Any]] = []
    for name in sorted(os.listdir(plugins_dir)):
        subdir = os.path.join(plugins_dir, name)
        if not os.path.isdir(subdir):
            continue
        if name == "__pycache__" or name.startswith("."):
            continue  # 导入缓存/隐藏目录不是插件
        files = [f for f in sorted(os.listdir(subdir)) if f.endswith("_plugin.py")]
        if not files:
            rows.append(
                {
                    "plugin": name,
                    "file": "",
                    "status": "blocked_no_plugin_file",
                    "reason": "目录里没有 *_plugin.py 主文件。",
                }
            )
            continue
        path = os.path.join(subdir, files[0])
        try:
            analysis = _analyze(path)
        except (SyntaxError, ValueError) as exc:
            rows.append(
                {
                    "plugin": name,
                    "file": files[0],
                    "status": "blocked_unparseable",
                    "reason": f"源码无法解析：{exc}",
                }
            )
            continue
        verdict = classify(analysis)
        meta = analysis_or_empty(analysis.get("meta"))
        rows.append(
            {
                "plugin": name,
                "file": files[0],
                "class": analysis["class_name"],
                "version": _meta_label(meta.get("version")),
                "description": _meta_text(meta.get("description")),
                "author": _meta_label(meta.get("author"), 200),
                "categories": _name_list(meta.get("categories")),
                "keywords": _name_list(meta.get("keywords")),
                "requires_internet": _flag(meta.get("requires_internet")),
                "dependencies": _name_list(meta.get("dependencies")),
                "capabilities": analysis["capabilities"],
                "imports": analysis["imports"],
                "status": verdict["status"],
                "needs_network": bool(verdict.get("needs_network")),
                "reason": verdict["reason"],
            }
        )
    return rows


_RUNNER = '''"""V7 技能包分发入口（由 plugin_migration 从旧插件机械生成）。

调用约定：参数 JSON 里 ``op`` 是能力名，``args`` 是关键字参数。
插件类在本进程内 initialize + activate 后调用对应方法，结果统一
序列化成 JSON 输出。一次性进程，无跨调用状态。
"""

import dataclasses
import inspect
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import plugin_impl  # noqa: E402
from plugin_base import BasePlugin  # noqa: E402


def _convert(value):
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return _convert(dataclasses.asdict(value))
    if isinstance(value, dict):
        return {str(k): _convert(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_convert(v) for v in value]
    if isinstance(value, bytes):
        import base64

        return {"__bytes_base64__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def main() -> int:
    params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    op = str(params.get("op") or "")
    args = params.get("args") or {}
    if not isinstance(args, dict):
        print(json.dumps({"error": "args 必须是对象"}, ensure_ascii=False))
        return 1
    plugin_cls = None
    for _name, obj in vars(plugin_impl).items():
        if (
            inspect.isclass(obj)
            and issubclass(obj, BasePlugin)
            and obj is not BasePlugin
            and obj.__module__ == plugin_impl.__name__
        ):
            plugin_cls = obj
            break
    if plugin_cls is None:
        print(json.dumps({"error": "包内没有找到插件类"}, ensure_ascii=False))
        return 1
    plugin = plugin_cls()
    plugin.initialize()
    plugin.activate()
    method = getattr(plugin, op, None)
    if op.startswith("_") or not callable(method):
        print(json.dumps({"error": f"没有名为 {op} 的能力"}, ensure_ascii=False))
        return 1
    result = method(**args)
    payload = _convert(result)
    print(
        json.dumps(
            {"summary": f"{op} 已完成", "result": payload},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def convert_plugin(plugins_dir: str, plugin_name: str, out_root: str) -> Dict[str, Any]:
    """把一个旧插件转成 V7 技能包目录，返回 {package_dir, row}。"""
    rows = {row["plugin"]: row for row in inventory(plugins_dir)}
    if not isinstance(plugin_name, str) or plugin_name not in rows:
        raise ValueError("unknown plugin")
    row = rows[plugin_name]
    if row["status"] != "migratable":
        raise ValueError(f"插件 {plugin_name} 不可迁：{row['reason']}")
    src_path = os.path.join(plugins_dir, plugin_name, row["file"])
    source = _read_plugin_source(src_path)
    source = source.replace(
        "from ..plugin_base import", "from plugin_base import"
    ).replace("from .plugin_base import", "from plugin_base import")
    package_dir = os.path.join(out_root, plugin_name)
    os.makedirs(package_dir, exist_ok=True)
    with open(os.path.join(package_dir, "plugin_impl.py"), "w", encoding="utf-8") as fh:
        fh.write(source)
    shutil.copyfile(
        os.path.join(plugins_dir, "plugin_base.py"),
        os.path.join(package_dir, "plugin_base.py"),
    )
    with open(os.path.join(package_dir, "run.py"), "w", encoding="utf-8") as fh:
        fh.write(_RUNNER)
    categories = _name_list(row.get("categories"))
    category = categories[0] if categories else "utility"
    caps = _name_list(row.get("capabilities"))
    frontmatter = [
        "---",
        f"name: {plugin_name}",
        f"description: {json.dumps(row['description'] or plugin_name, ensure_ascii=False)}",
        f"version: {_meta_label(row.get('version')) or '1.0.0'}",
        f"author: {json.dumps(row['author'] or 'Jarvis AI OS Team', ensure_ascii=False)}",
        "source_tier: official",
        "migrated_from: legacy-plugin",
        f"category: {category}",
        "capabilities:",
        *[f"  - {cap}" for cap in caps],
        "runtime:",
        "  entrypoints:",
        "    - id: run",
        "      label: 调用插件能力（op/args）",
        "      interpreter: python",
        "      script: run.py",
        "      stdin: json",
        "      result: json",
        f"      network: {'true' if row.get('needs_network') else 'false'}",
        "---",
        "",
        f"# {plugin_name}",
        "",
        row["description"] or "",
        "",
        "由旧插件机械迁移生成的 V7 技能包。调用参数："
        '{"op": "<能力名>", "args": {<关键字参数>}}。',
        "能力清单：" + "、".join(caps) + "。",
        "",
    ]
    with open(os.path.join(package_dir, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(frontmatter))
    return {"package_dir": package_dir, "row": row}


__all__ = ["classify", "convert_plugin", "inventory"]
