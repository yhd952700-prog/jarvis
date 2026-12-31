"""代码知识图谱单一权威（Graphify 集成，2026-12-20 热门审查 POC 通过）。

成熟开源优先：建图/解析全由 Graphify（graphifyy，Apache-2.0+MIT）
CLI 完成，本模块只做 Space 隔离编排与 graph.json 查询适配，不手写
AST/调用图解析（实查 src 无手写代码图谱重复可删）。与文档知识库
划界：代码图谱按 Space 分目录落盘，不写入知识库、不双写。

依赖裁剪：graphifyy 核心依赖含 25 个 tree-sitter 语言包不可拆，
声明面只进 pyproject ``codegraph`` optional extra；2026-12-22 起
纳入发行锁默认随包。CLI 发现：PATH 的 ``graphify`` 优先，缺失回退
``sys.executable -m graphify``（安装版 payload 无 Scripts/graphify.exe、
PATH 不含 runtime 时仍可用，graphifyy 0.9.131 实测有 __main__）；
未装时诚实 ``available=False``，绝不冒充已建图。

判定唯一权威：``sidecar/src/code-graph-judgement.ts``（双引擎
第一百五十八批 A 真移植，Python 判定已删；适配只送 typed facts，
concept/节点 label-id/链接/root/路径原文不进 IPC，核心不可用
fail-closed 不编图谱结论）。Graphify CLI 建图与子进程、graph.json
读写与 JSON 解析、Space 目录哈希、meta 落盘、fallback 搬移留
Python 数据面。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
)

_TIMEOUT = 600


def _graphify_cmd() -> Optional[List[str]]:
    """Graphify CLI 命令：PATH 入口优先，缺失回退解释器 -m 入口。

    安装版 payload 只复制 site-packages 发行包、不复制 venv 的
    Scripts/graphify.exe，且运行期 PATH 不保证含 runtime 目录；
    graphifyy 包自带 __main__，``sys.executable -m graphify`` 与
    console script 同一 CLI。两者皆无才诚实不可用。
    """
    exe = shutil.which("graphify")
    if exe:
        return [exe]
    if importlib.util.find_spec("graphify") is not None:
        return [sys.executable, "-m", "graphify"]
    return None


class CodeGraphError(ValueError):
    """代码图谱契约非法（fail-closed）。"""


def _judge(method, space_id, params):
    from src.dual_engine import code_graph_judgement as contract

    return contract.judge(method, _envelope(space_id), params)


def _envelope(space_id):
    # dedupe-check: container space stringified (secret
    # included); garbage reads global for core rejection.
    from src.common.graph_value import judged_graph_space

    return judged_graph_space(space_id) or "global_legacy"


def _probe(fn, errors, key):
    """Run one fact probe; capture its exception for refill."""
    try:
        return fn(), None
    except BaseException as exc:  # noqa: BLE001 - 按旧序重放
        errors[key] = exc
        return None, key


def _raise_verdict(verdict, errors, messages, method, facts):
    """Judge verdict backfill (dedupe-check): only the TS
    core's emitted shape consistent with facts; select
    methods return judged indices, others the verdict."""
    from src.common.graph_value import graph_verdict_or_none

    judged = graph_verdict_or_none(method, verdict, facts)
    if judged is None:
        raise CodeGraphError("code graph verdict malformed")
    if judged.get("error"):
        raise errors[judged["error"]]
    code = judged.get("code")
    if code:
        raise CodeGraphError(messages.get(code, code))
    if "indices" in judged:
        return judged["indices"]
    return judged


def _space_probe(space_id, errors, key="space_error"):
    def probe():
        from src.common.graph_value import judged_graph_space

        return judged_graph_space(space_id) is not None

    nonempty, error = _probe(probe, errors, key)
    return bool(nonempty), error


def _judge_space(space_id):
    """Judge the Space gate; return the canonical identity
    (graph-check-d: padded/fullwidth spellings addressed a
    second graph directory beside the bare Space)."""
    from src.common.graph_value import judged_graph_space

    errors: dict = {}
    nonempty, error = _space_probe(space_id, errors)
    facts = {"space_error": error, "space_nonempty": nonempty}
    verdict = _judge("space_gate", space_id, facts)
    _raise_verdict(verdict, errors,
                   {"space_required": "space_id required"},
                   "space_gate", facts)
    return judged_graph_space(space_id)


def _base_dir(base: Optional[Path] = None) -> Path:
    if base is not None:
        if type(base) is not str and type(base).__module__ \
                != "pathlib":
            raise CodeGraphError("base must be a path")
        return Path(base)
    env = os.environ.get("JARVIS_CODE_GRAPH_DIR")
    if env:
        return Path(env)
    from src.common.data_paths import workspace_store_path
    return Path(workspace_store_path("code-graph.json")).parent / "code-graph"


def _dir_for(space_id, base=None) -> Path:
    from src.common.graph_value import judged_graph_space

    canonical = judged_graph_space(space_id) or str(space_id)
    digest = hashlib.sha256(canonical.encode()).hexdigest()[:32]
    return _base_dir(base) / digest


def space_dir(space_id: str, base: Optional[Path] = None) -> Path:
    return _dir_for(_judge_space(space_id), base)


def _graph_file(space_id, base=None) -> Path:
    return _dir_for(space_id, base) / "graphify-out" / "graph.json"


def graph_path(space_id: str, base: Optional[Path] = None) -> Path:
    return _graph_file(_judge_space(space_id), base)


def _read_graph_file(gp: Path):
    """Strict bounded graph.json read (graph-check-d:
    duplicate keys last-won, NaN rode, a symlinked graph
    file read outside the Space directory, unbounded read).
    Returns the judged document."""
    from src.common.graph_value import judged_graph_json

    if gp.is_symlink() or not gp.is_file():
        raise CodeGraphError("code graph file malformed")
    with gp.open("rb") as handle:
        raw = handle.read(128 * 1024 * 1024 + 1)
    if len(raw) > 128 * 1024 * 1024:
        raise CodeGraphError("code graph file malformed")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CodeGraphError("code graph file malformed") from exc
    data = judged_graph_json(text)
    if data is None:
        raise CodeGraphError("code graph file malformed")
    return data


def _load_facts(gp, errors):
    """File-existence + read outcome facts for load/status ops."""
    is_file, file_error = _probe(gp.is_file, errors, "is_file_error")
    data = None
    read_error = None
    if is_file:
        data, read_error = _probe(
            lambda: _read_graph_file(gp), errors, "read_error")
    return bool(is_file), file_error, data, read_error


def status(space_id: str, base: Optional[Path] = None) -> Dict[str, Any]:
    space_id = _judge_space(space_id)
    gp = _graph_file(space_id, base)
    errors: dict = {}
    available, available_error = _probe(
        lambda: _graphify_cmd() is not None,
        errors, "available_error")
    built, built_error = _probe(gp.is_file, errors, "built_error")
    facts = {
        "available_error": available_error,
        "built_error": built_error,
        "built": bool(built),
        "is_file": False, "is_file_error": None,
        "read_error": None,
        "nodes_error": None, "nodes_len": 0,
        "links_error": None, "links_len": 0,
    }
    if built:
        is_file, file_error, data, read_error = _load_facts(gp, errors)
        facts.update(is_file=is_file, is_file_error=file_error,
                     read_error=read_error)
        if is_file and read_error is None:
            nodes_len, nodes_error = _probe(
                lambda: len(data["nodes"]),
                errors, "nodes_error")
            facts.update(nodes_error=nodes_error,
                         nodes_len=nodes_len or 0)
            if nodes_error is None:
                links_len, links_error = _probe(
                    lambda: len(data["links"]),
                    errors, "links_error")
                facts.update(links_error=links_error,
                             links_len=links_len or 0)
    verdict = _judge("status_finalize", space_id, facts)
    verdict = _raise_verdict(verdict, errors, {
        "not_built": "code graph not built for this space"},
        "status_finalize", facts)
    out: Dict[str, Any] = {
        "space_id": space_id,
        "available": bool(available),
        "engine": "graphify",
        "built": bool(built),
    }
    if verdict.get("include_counts"):
        out["nodes"] = verdict["nodes"]
        out["links"] = verdict["links"]
    return out


def build(space_id: str, root: str,
          base: Optional[Path] = None) -> Dict[str, Any]:
    errors: dict = {}
    root_path = None

    def root_probe():
        nonlocal root_path
        if type(root) is not str and type(root).__module__ \
                != "pathlib":
            raise CodeGraphError("root not a directory")
        root_path = Path(root).expanduser().resolve()
        return root_path.is_dir()

    root_is_dir, root_error = _probe(root_probe, errors, "root_error")
    exe = None
    exe_error = None
    space_nonempty = False
    space_error = None
    if root_is_dir:
        exe, exe_error = _probe(_graphify_cmd, errors, "exe_error")
        if exe is not None:
            space_nonempty, space_error = _space_probe(space_id, errors)
    facts = {
        "root_error": root_error,
        "root_is_dir": bool(root_is_dir),
        "exe_error": exe_error,
        "exe_present": exe is not None,
        "space_error": space_error,
        "space_nonempty": space_nonempty,
    }
    verdict = _judge("build_preflight", space_id, facts)
    _raise_verdict(verdict, errors, {
        "root_not_dir": "root not a directory",
        "not_installed":
            "graphify not installed; install the codegraph extra",
        "space_required": "space_id required",
    }, "build_preflight", facts)
    from src.common.graph_value import judged_graph_space
    space_id = judged_graph_space(space_id)
    out_dir = _dir_for(space_id, base)
    out_dir.mkdir(parents=True, exist_ok=True)
    # 同一 Space 并发 build 共用 graphify-out 与 meta.json：
    # 串行化整段构建（等待上限覆盖单次构建超时），meta 原子写。
    with exclusive_file_lock(
            f"{out_dir / 'meta.json'}.lock", timeout=_TIMEOUT + 60,
            description="代码图构建"):
        return _build_locked(space_id, root_path, exe, base, out_dir)


def _build_locked(space_id, root_path, exe, base, out_dir):
    errors: dict = {}
    env = dict(os.environ, GRAPHIFY_OUT=str(out_dir / "graphify-out"))
    proc = subprocess.run(
        [*exe, "update", str(root_path), "--no-cluster"],
        cwd=str(root_path), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=_TIMEOUT)
    gp = _graph_file(space_id, base)
    rc_zero, rc_error = _probe(
        lambda: proc.returncode == 0, errors, "returncode_error")
    graph_is_file = False
    graph_file_error = None
    if rc_error is None:
        graph_is_file, graph_file_error = _probe(
            gp.is_file, errors, "graph_file_error")
    fallback = root_path / "graphify-out" / "graph.json"
    fallback_is_file = False
    fallback_error = None
    if not (rc_zero and graph_is_file) \
            and rc_error is None and graph_file_error is None:
        fallback_is_file, fallback_error = _probe(
            fallback.is_file, errors, "fallback_error")
    facts = {
        "returncode_error": rc_error,
        "returncode_zero": bool(rc_zero),
        "graph_file_error": graph_file_error,
        "graph_is_file": bool(graph_is_file),
        "fallback_error": fallback_error,
        "fallback_is_file": bool(fallback_is_file),
    }
    verdict = _judge("build_outcome", space_id, facts)
    verdict = _raise_verdict(verdict, errors, {},
                             "build_outcome", facts)
    if verdict.get("outcome") == "fallback":
        if fallback.is_symlink() or gp.is_symlink():
            raise CodeGraphError("code graph file malformed")
        gp.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(fallback), str(gp))
    elif verdict.get("outcome") != "success":
        from src.common.graph_value import judged_graph_text
        tail = judged_graph_text(
            (proc.stderr or proc.stdout or "")[-500:], 500)
        raise CodeGraphError(
            f"graphify build failed: {tail or 'see graphify output'}")
    from src.common.graph_value import judged_graph_text
    meta = {"space_id": space_id}
    if judged_graph_text(str(root_path), 4096) is not None:
        meta["root"] = str(root_path)
    atomic_write_text(out_dir / "meta.json",
                      json.dumps(meta, ensure_ascii=False))
    return status(space_id, base)


def _load(space_id: str, base: Optional[Path] = None) -> Dict[str, Any]:
    space_id = _judge_space(space_id)
    gp = _graph_file(space_id, base)
    errors: dict = {}
    is_file, file_error, data, read_error = _load_facts(gp, errors)
    facts = {"is_file": is_file, "is_file_error": file_error,
             "read_error": read_error}
    verdict = _judge("load_gate", space_id, facts)
    _raise_verdict(verdict, errors, {
        "not_built": "code graph not built for this space"},
        "load_gate", facts)
    return data


def _iterate(raw, errors, tail_key):
    """Yield items capturing iteration errors as a tail fact."""
    iterator, iter_error = _probe(lambda: iter(raw), errors, tail_key)
    items = []
    tail_error = iter_error
    if iter_error is None:
        while True:
            try:
                items.append(next(iterator))
            except StopIteration:
                break
            except BaseException as exc:  # noqa: BLE001
                errors[tail_key] = exc
                tail_error = tail_key
                break
    return items, tail_error


def explain(space_id: str, concept: str,
            base: Optional[Path] = None) -> Dict[str, Any]:
    from src.common.graph_value import (
        judged_concept_fold, judged_graph_id_key,
        judged_graph_text)

    space_id = _judge_space(space_id)
    errors: dict = {}
    judged_concept = judged_graph_text(concept, 4096)
    needle, concept_error = _probe(
        lambda: judged_concept_fold(judged_concept),
        errors, "concept_error")
    facts = {"concept_error": concept_error,
             "concept_nonempty": bool(needle)}
    verdict = _judge("concept_gate", space_id, facts)
    _raise_verdict(verdict, errors,
                   {"concept_required": "concept required"},
                   "concept_gate", facts)
    data = _load(space_id, base)

    nodes_raw, nodes_head_error = _probe(
        lambda: data["nodes"], errors, "nodes_error")
    rows = []
    node_list = []
    id_codes: dict = {}
    nodes_error = nodes_head_error
    if nodes_head_error is None:
        node_list, nodes_error = _iterate(nodes_raw, errors, "nodes_error")
        for index, node in enumerate(node_list):
            key = f"node_{index}"
            node_id, row_error = _probe(
                lambda node=node: node.get("id"), errors, key)
            code = None
            if row_error is None:
                def code_probe(node_id=node_id, index=index):
                    if type(node_id) not in (str, int, float, bool) \
                            and node_id is not None:
                        raise CodeGraphError("node id malformed")
                    # concept-check: typed id identity (True/1/
                    # 1.0 and -0.0/0.0 never conflate); a
                    # missing id is its own node, never one
                    # collapsed None node hiding the rest.
                    key = judged_graph_id_key(node_id)
                    if key is None:
                        key = ("row", index)
                    if key not in id_codes:
                        id_codes[key] = len(id_codes)
                    return id_codes[key]

                code, row_error = _probe(code_probe, errors, key)
            rows.append({"index": index, "id_code": code,
                         "error": row_error})
            if row_error is not None:
                node_list = node_list[:index + 1]
                break
    facts = {"nodes_error": nodes_error, "rows": rows}
    verdict = _judge("nodes_dedupe", space_id, facts)
    indices = _raise_verdict(verdict, errors, {},
                             "nodes_dedupe", facts)
    deduped = [node_list[i] for i in indices]

    rows = []
    for index, node in enumerate(deduped):
        key = f"match_{index}"
        # concept-check: exact string label/id only; a
        # numeric/dict/list label matched through its repr.
        label_match, row_error = _probe(
            lambda node=node: needle in judged_concept_fold(
                node.get("label")),
            errors, key)
        id_match = None
        if row_error is None and not label_match:
            id_match, row_error = _probe(
                lambda node=node: needle in judged_concept_fold(
                    node.get("id")),
                errors, key)
        rows.append({"index": index, "error": row_error,
                     "label_match": bool(label_match),
                     "id_match": bool(id_match)})
        if row_error is not None:
            break
    facts = {"rows": rows}
    verdict = _judge("match_select", space_id, facts)
    indices = _raise_verdict(verdict, errors, {},
                             "match_select", facts)
    matched = [deduped[i] for i in indices]

    ids, ids_error = _probe(
        lambda: {key for n in matched
                 if (key := judged_graph_id_key(
                     n.get("id"))) is not None},
        errors, "ids_error")
    links_head_error = None
    rows = []
    link_list = []
    tail_error = None
    if ids_error is None:
        links_raw, links_head_error = _probe(
            lambda: data["links"], errors, "links_head_error")
        if links_head_error is None:
            link_list, tail_error = _iterate(
                links_raw, errors, "tail_error")
            for index, link in enumerate(link_list):
                key = f"link_{index}"
                source_in, row_error = _probe(
                    lambda link=link: judged_graph_id_key(
                        link.get("source")) in ids,
                    errors, key)
                target_in = None
                if row_error is None and not source_in:
                    target_in, row_error = _probe(
                        lambda link=link: judged_graph_id_key(
                            link.get("target")) in ids,
                        errors, key)
                rows.append({"index": index, "error": row_error,
                             "source_in": bool(source_in),
                             "target_in": bool(target_in)})
                if row_error is not None:
                    link_list = link_list[:index + 1]
                    break
    facts = {"ids_error": ids_error,
             "links_head_error": links_head_error,
             "tail_error": tail_error, "rows": rows}
    verdict = _judge("link_select", space_id, facts)
    indices = _raise_verdict(verdict, errors, {},
                             "link_select", facts)
    links = [link_list[i] for i in indices]
    return {"space_id": space_id, "concept": judged_concept,
            "nodes": matched, "links": links,
            "found": bool(matched)}


def callers(space_id: str, concept: str,
            base: Optional[Path] = None) -> Dict[str, Any]:
    result = explain(space_id, concept, base)
    from src.common.graph_value import (
        judged_concept_fold, judged_graph_id_key)
    errors: dict = {}
    ids, ids_error = _probe(
        lambda: {key for n in result["nodes"]
                 if (key := judged_graph_id_key(
                     n.get("id"))) is not None},
        errors, "ids_error")
    rows = []
    if ids_error is None:
        for index, link in enumerate(result["links"]):
            key = f"caller_{index}"
            target_in, row_error = _probe(
                lambda link=link: judged_graph_id_key(
                    link.get("target")) in ids,
                errors, key)
            relation_calls = None
            if row_error is None and target_in:
                relation_calls, row_error = _probe(
                    lambda link=link: judged_concept_fold(
                        link.get("relation")) == "calls",
                    errors, key)
            rows.append({"index": index, "error": row_error,
                         "target_in": bool(target_in),
                         "relation_calls": bool(relation_calls)})
            if row_error is not None:
                break
    facts = {"ids_error": ids_error, "rows": rows}
    verdict = _judge("callers_filter", space_id, facts)
    indices = _raise_verdict(verdict, errors, {},
                             "callers_filter", facts)
    result["links"] = [result["links"][i] for i in indices]
    return result
