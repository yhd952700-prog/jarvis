"""代码知识图谱单一权威（Graphify 集成，2026-12-20 热门审查 POC 通过）。

成熟开源优先：建图/解析全由 Graphify（graphifyy，Apache-2.0+MIT）
CLI 完成，本模块只做 Space 隔离编排与 graph.json 查询适配，不手写
AST/调用图解析（实查 src 无手写代码图谱重复可删）。与文档知识库
划界：代码图谱按 Space 分目录落盘，不写入知识库、不双写。

依赖裁剪：graphifyy 核心依赖含 25 个 tree-sitter 语言包不可拆，
故只进 pyproject ``codegraph`` optional extra，不进运行期默认安装；
未装时诚实 ``available=False``，绝不冒充已建图。
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

_TIMEOUT = 600


class CodeGraphError(ValueError):
    """代码图谱契约非法（fail-closed）。"""


def _base_dir(base: Optional[Path] = None) -> Path:
    if base is not None:
        return Path(base)
    env = os.environ.get("JARVIS_CODE_GRAPH_DIR")
    if env:
        return Path(env)
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path("code-graph.json")).parent / "code-graph"


def space_dir(space_id: str, base: Optional[Path] = None) -> Path:
    if not space_id or not str(space_id).strip():
        raise CodeGraphError("space_id required")
    digest = hashlib.sha256(str(space_id).encode()).hexdigest()[:32]
    return _base_dir(base) / digest


def graph_path(space_id: str, base: Optional[Path] = None) -> Path:
    return space_dir(space_id, base) / "graphify-out" / "graph.json"


def status(space_id: str, base: Optional[Path] = None) -> Dict[str, Any]:
    gp = graph_path(space_id, base)
    out: Dict[str, Any] = {
        "space_id": space_id,
        "available": shutil.which("graphify") is not None,
        "engine": "graphify",
        "built": gp.is_file(),
    }
    if gp.is_file():
        data = _load(space_id, base)
        out["nodes"] = len(data.get("nodes", []))
        out["links"] = len(data.get("links", []))
    return out


def build(space_id: str, root: str,
          base: Optional[Path] = None) -> Dict[str, Any]:
    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise CodeGraphError(f"root not a directory: {root}")
    exe = shutil.which("graphify")
    if exe is None:
        raise CodeGraphError(
            "graphify not installed; install the codegraph extra")
    out_dir = space_dir(space_id, base)
    out_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GRAPHIFY_OUT=str(out_dir / "graphify-out"))
    proc = subprocess.run(
        [exe, "update", str(root_path), "--no-cluster"],
        cwd=str(root_path), env=env, capture_output=True, text=True,
        timeout=_TIMEOUT)
    gp = graph_path(space_id, base)
    if proc.returncode != 0 or not gp.is_file():
        # 回落：部分版本忽略 GRAPHIFY_OUT 绝对路径，产物在 root 下，
        # 搬入 Space 目录保持隔离，不留在用户仓库。
        fallback = root_path / "graphify-out" / "graph.json"
        if fallback.is_file():
            gp.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(fallback), str(gp))
        else:
            raise CodeGraphError(
                f"graphify build failed: {(proc.stderr or proc.stdout)[-500:]}")
    meta = {"space_id": space_id, "root": str(root_path)}
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return status(space_id, base)


def _load(space_id: str, base: Optional[Path] = None) -> Dict[str, Any]:
    gp = graph_path(space_id, base)
    if not gp.is_file():
        raise CodeGraphError("code graph not built for this space")
    return json.loads(gp.read_text(encoding="utf-8"))


def explain(space_id: str, concept: str,
            base: Optional[Path] = None) -> Dict[str, Any]:
    data = _load(space_id, base)
    needle = concept.strip().lower().rstrip("()")
    if not needle:
        raise CodeGraphError("concept required")
    nodes = {n.get("id"): n for n in data.get("nodes", [])}
    matched = [n for n in nodes.values()
               if needle in str(n.get("label", "")).lower().rstrip("()")
               or needle in str(n.get("id", "")).lower()]
    ids = {n.get("id") for n in matched}
    links = [link for link in data.get("links", [])
             if link.get("source") in ids or link.get("target") in ids]
    return {"space_id": space_id, "concept": concept,
            "nodes": matched, "links": links,
            "found": bool(matched)}


def callers(space_id: str, concept: str,
            base: Optional[Path] = None) -> Dict[str, Any]:
    result = explain(space_id, concept, base)
    ids = {n.get("id") for n in result["nodes"]}
    result["links"] = [link for link in result["links"]
                       if link.get("target") in ids
                       and link.get("relation") == "calls"]
    return result
