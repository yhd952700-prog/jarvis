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
   ``official``（旧插件均为 LiuHao AI OS Team 出品）、分类与能力。

分类口径（``classify``，从严）：
- 用到网络模块或元数据声明 requires_internet → ``blocked_network``
- 依赖非标准库模块 → ``blocked_third_party_deps``
- 有文件写/删/子进程调用 → ``blocked_file_io``
- ``__init__`` 里建了可变实例状态（历史/缓存/队列）→ ``blocked_stateful``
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
                        return [str(v) for v in value]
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


def _analyze(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        source = handle.read()
    tree = ast.parse(source)
    meta = _metadata_kwargs(tree)
    class_name = _plugin_class(tree)
    imports: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            # 相对导入（from ..plugin_base import）是包内模块，不算外部依赖。
            imports.append(node.module.split(".")[0])
    stdlib = getattr(sys, "stdlib_module_names", set())
    third_party = sorted(
        {m for m in imports if m not in stdlib and m not in ("plugins", "plugin_base")}
    )
    network = sorted({m for m in imports if m in _NETWORK_MODULES})
    dotted_calls = set()
    has_open_write = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
                dotted_calls.add(f"{func.value.id}.{func.attr}")
            if isinstance(func, ast.Name) and func.id == "open":
                for kw in node.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                        if any(ch in str(kw.value.value) for ch in "wax+"):
                            has_open_write = True
                if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
                    if any(ch in str(node.args[1].value) for ch in "wax+"):
                        has_open_write = True
    write_calls = sorted(dotted_calls & _WRITE_CALLS)
    has_subprocess = "subprocess" in imports or bool(dotted_calls & {"os.system", "os.popen"})
    # __init__ 里给 self 建可变容器 = 有实例状态（历史/缓存类）。
    stateful_attrs: List[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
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
    return {
        "meta": meta,
        "class_name": class_name,
        "capabilities": _capabilities(tree) or _public_methods(tree, class_name),
        "imports": sorted(set(imports)),
        "third_party_imports": third_party,
        "network_imports": network,
        "write_calls": write_calls,
        "open_write": has_open_write,
        "subprocess": has_subprocess,
        "stateful_attrs": sorted(set(stateful_attrs)),
    }


def classify(analysis: Dict[str, Any]) -> Dict[str, str]:
    """返回 {status, reason}；status=migratable 时 reason 说明迁法。"""
    meta = analysis["meta"]
    if meta.get("requires_internet") or analysis["network_imports"]:
        return {
            "status": "blocked_network",
            "reason": "依赖网络（requires_internet 或导入 "
            + "/".join(analysis["network_imports"] or ["(声明)"])
            + "）；技能包入口默认无网络，迁后核心能力不可用，需单独设计联网审批口径。",
        }
    if analysis["third_party_imports"]:
        return {
            "status": "blocked_third_party_deps",
            "reason": "依赖非标准库模块 "
            + ", ".join(analysis["third_party_imports"])
            + "；沙箱环境不保证这些包存在，需先解决依赖打包。",
        }
    if analysis["write_calls"] or analysis["open_write"] or analysis["subprocess"]:
        bits = analysis["write_calls"] + (
            ["open(write)"] if analysis["open_write"] else []
        ) + (["subprocess/os.system"] if analysis["subprocess"] else [])
        return {
            "status": "blocked_file_io",
            "reason": "有文件写/删或子进程调用（"
            + ", ".join(bits)
            + "）；超出运行目录写权的沙箱口径，需逐个改造成只读/只写运行目录后再迁。",
        }
    if analysis["stateful_attrs"]:
        return {
            "status": "blocked_stateful",
            "reason": "__init__ 建有实例状态 "
            + ", ".join(analysis["stateful_attrs"])
            + "；技能包入口是一次性进程，跨调用状态不保留，迁后语义会变，需先无状态化。",
        }
    return {
        "status": "migratable",
        "reason": "纯标准库、无网络、无文件写、无实例状态：可机械转换为一次性脚本入口。",
    }


def inventory(plugins_dir: str) -> List[Dict[str, Any]]:
    """全量盘点：plugins_dir 下每个插件目录一行，含可迁性与原因。"""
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
        except SyntaxError as exc:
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
        meta = analysis["meta"]
        rows.append(
            {
                "plugin": name,
                "file": files[0],
                "class": analysis["class_name"],
                "version": meta.get("version") or "",
                "description": meta.get("description") or "",
                "author": meta.get("author") or "",
                "categories": meta.get("categories") or [],
                "keywords": meta.get("keywords") or [],
                "requires_internet": bool(meta.get("requires_internet")),
                "dependencies": meta.get("dependencies") or [],
                "capabilities": analysis["capabilities"],
                "imports": analysis["imports"],
                "status": verdict["status"],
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
    params = json.loads(os.environ.get("LIUHAO_SKILL_PARAMS") or "{}")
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
    row = rows[plugin_name]
    if row["status"] != "migratable":
        raise ValueError(f"插件 {plugin_name} 不可迁：{row['reason']}")
    src_path = os.path.join(plugins_dir, plugin_name, row["file"])
    with open(src_path, "r", encoding="utf-8") as handle:
        source = handle.read()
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
    categories = row["categories"] or []
    category = categories[0] if categories else "utility"
    caps = row["capabilities"]
    frontmatter = [
        "---",
        f"name: {plugin_name}",
        f"description: {json.dumps(row['description'] or plugin_name, ensure_ascii=False)}",
        f"version: {row['version'] or '1.0.0'}",
        f"author: {json.dumps(row['author'] or 'LiuHao AI OS Team', ensure_ascii=False)}",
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
        "      network: false",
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
