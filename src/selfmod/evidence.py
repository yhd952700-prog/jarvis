"""自进化证据件：每次尝试产一份可复读、可校验、防篡改的 JSON。

落盘位置 ``<state_dir>/evidence/<proposal_id>.json``（``.selfmod-state/`` 已在
``.gitignore``）。证据件不是日志：它必须能回答「改了什么、门禁逐条过没过、测试真实
通过多少、回滚点在哪、谁批的」，并且下一次启动能直接读回来做校验。

``validate_evidence`` 是 G10 的判定函数，也是 ``finalize`` 的准入条件；字段缺失、
schema 不符、或 ``diff`` / 正文哈希对不上，一律判 FAIL。判定唯一权威在 TS 核心
``sidecar/src/selfmod-evidence.ts``（双引擎 94A），本模块只提取 typed facts
（缺失字段名枚举/枚举 kind/在位匹配布尔，diff 原文/proposal_id/approver/
reason/路径/时间戳不过 IPC）、本地回填旧文案；核心不可用抛 RuntimeError
fail-closed，绝不编造通过。哈希计算与 build/write/read 落盘留 Python。
"""

from __future__ import annotations

import hashlib
import json
import re
import shlex
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Sequence

from functools import partial
from src.common.hash_chain import sha256_text
from src.common.hash_chain import canonical_bytes
from src._time import utc_now_iso_aware_seconds as _utc_now
from src.common.atomic_write import atomic_write_text
from src.common.selfmod_value import (
    edits_or_none, extra_or_empty, hashes_or_empty, text_or_none)

SCHEMA = "jarvis.selfevolution.evidence/1"

REQUIRED_FIELDS: Sequence[str] = (
    "schema",
    "proposal_id",
    "tier",
    "stage",
    "result",
    "created_at",
    "base_version",
    "base_hashes",
    "edits",
    "changed_files",
    "diff",
    "diff_sha256",
    "diff_stat",
    "gates",
    "test",
    "approvals",
    "approver",
    "snapshot",
    "rollback_command",
    "content_sha256",
)

GATE_IDS: Sequence[str] = tuple(f"G{i}" for i in range(15))


_sha256_text = partial(sha256_text, errors="replace")
_canonical = partial(canonical_bytes, ensure_ascii=False)


def content_digest(doc: Dict[str, Any]) -> str:
    """对除 ``content_sha256`` 之外的全部字段取哈希（字段增删/改动都会暴露）。"""
    if not isinstance(doc, dict):
        raise ValueError("证据件形状无效")
    payload = {k: v for k, v in doc.items() if k != "content_sha256"}
    return hashlib.sha256(_canonical(payload)).hexdigest()


def rollback_command(proposal_id: str) -> str:
    # Caller text is shell-quoted (c batch): an id containing
    # "; rm ..." can never become a second command when copied.
    raw = proposal_id if isinstance(proposal_id, str) else ""
    return f"python -m src.selfmod rollback --proposal-id {shlex.quote(raw)}"


def build_evidence(
    *,
    proposal_id: str,
    tier: str = "T1",
    stage: str = "copy",
    result: str = "FAIL",
    base_version: Optional[str] = None,
    base_hashes: Optional[Dict[str, Optional[str]]] = None,
    edits: Iterable[Dict[str, Any]],
    diff: str,
    diff_stat: Dict[str, Any],
    gate_report: Dict[str, Any],
    test: Optional[Dict[str, Any]] = None,
    approvals: Optional[Dict[str, Any]] = None,
    approver: str = "",
    snapshot: Optional[Dict[str, Any]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """组装证据件；``content_sha256`` 最后计算，任何后续改动都会导致校验失败。"""
    judged = edits_or_none(list(edits) if isinstance(edits, (list, tuple)) else edits)
    if judged is None:
        raise ValueError("证据件 edits 形状无效")
    edit_list = judged
    # Whole-shape judgement (c batch): container proposal_id/tier/
    # approver rode, garbage result/stage were recorded as facts,
    # and container diff/diff_stat/gate_report/test crashed .get/dict().
    if (text_or_none(proposal_id, 200) is None or not proposal_id.strip()
            or text_or_none(tier, 50) is None or not tier.strip()
            or stage not in ("copy", "finalize", "post-apply")
            or result not in ("PASS", "FAIL")
            or text_or_none(diff, 4 * 1024 * 1024) is None
            or not isinstance(diff_stat, dict)
            or not isinstance(gate_report, dict)
            or not isinstance(gate_report.get("gates", []), list)
            or not isinstance(gate_report.get("summary", {}), dict)
            or text_or_none(gate_report.get("gate_mode", "repo"), 50) is None
            or (test is not None and not isinstance(test, dict))
            or (approvals is not None and not isinstance(approvals, dict))
            or (snapshot is not None and not isinstance(snapshot, dict))
            or text_or_none(approver, 512) is None
            or (base_version is not None
                and text_or_none(base_version, 200) is None)
            or (base_hashes is not None
                and hashes_or_empty(base_hashes) != dict(base_hashes)
                if isinstance(base_hashes, dict) else base_hashes is not None)):
        raise ValueError("证据件字段形状无效")
    doc: Dict[str, Any] = {
        "schema": SCHEMA,
        "proposal_id": proposal_id,
        "tier": tier,
        "stage": stage,
        "result": result,
        "created_at": _utc_now(),
        "base_version": base_version,
        "base_hashes": dict(base_hashes or {}),
        "edits": edit_list,
        "changed_files": [e["path"] for e in edit_list],
        "diff": diff,
        "diff_sha256": _sha256_text(diff),
        "diff_stat": dict(diff_stat),
        "gates": list(gate_report.get("gates", [])),
        "gate_summary": dict(gate_report.get("summary", {})),
        "gate_mode": gate_report.get("gate_mode", "repo"),
        "test": dict(test or {}),
        "approvals": dict(approvals or {}),
        "approver": approver,
        "snapshot": dict(snapshot or {}),
        "rollback_command": rollback_command(proposal_id),
    }
    doc.update(extra_or_empty(extra))
    doc["content_sha256"] = content_digest(doc)
    return doc


def evidence_path(state_dir: Path, proposal_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", proposal_id if isinstance(proposal_id, str) else "") or "unknown"
    return Path(state_dir) / "evidence" / f"{safe}.json"


def write_evidence(state_dir: Path, doc: Dict[str, Any]) -> Path:
    """原子落盘，返回证据件路径。同一 proposal 重跑会覆盖为最新一次尝试。"""
    if not isinstance(doc, dict) or not isinstance(state_dir, (str, Path)):
        raise ValueError("证据件形状无效")
    path = evidence_path(state_dir, doc.get("proposal_id", ""))
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, json.dumps(doc, ensure_ascii=False, indent=2))
    return path


def read_evidence(state_dir: Path, proposal_id: str) -> Optional[Dict[str, Any]]:
    path = evidence_path(state_dir, proposal_id)
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _approval_fact(approvals: Any, stage_name: str) -> tuple[str, bool]:
    """Typed fact for one approval entry; judgement is the TS core's."""
    entry = approvals.get(stage_name)
    if not entry:
        return "missing", False
    if not isinstance(entry, dict):
        return "truthy_non_dict", False
    return "dict", bool(entry.get("approver"))


def validate_evidence(doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """返回 ``{"ok": bool, "problems": [...], "checked_fields": int}``。

    判定（问题顺序/checked_fields/畸形 approvals 崩溃点）唯一权威是
    TS 核心；这里只提取事实、按回码渲染旧文案。
    """
    from src.dual_engine import selfmod_evidence as _core

    if not isinstance(doc, dict):
        facts: dict[str, Any] = {"is_dict": False}
    else:
        edits = doc.get("edits")
        gates = doc.get("gates")
        test = doc.get("test")
        approvals = doc.get("approvals")
        command = str(doc.get("rollback_command") or "")
        diff = doc.get("diff")
        if isinstance(approvals, dict):
            test_kind, test_approver = _approval_fact(approvals, "test")
            promote_kind, promote_approver = _approval_fact(
                approvals, "promote")
        else:
            test_kind = promote_kind = "missing"
            test_approver = promote_approver = False
        facts = {
            "is_dict": True,
            "missing_fields": [n for n in REQUIRED_FIELDS if n not in doc],
            "schema_ok": doc.get("schema") == SCHEMA,
            "result_kind": "pass" if doc.get("result") == "PASS"
            else "fail" if doc.get("result") == "FAIL" else "other",
            "stage_kind": doc.get("stage") if doc.get("stage") in (
                "copy", "finalize", "post-apply") else "other",
            "edits_shape": "list" if isinstance(edits, list) and edits
            else "empty",
            "edit_ok": [
                isinstance(e, dict) and bool(e.get("path"))
                and "content" in e
                for e in edits
            ] if isinstance(edits, list) and edits else [],
            "gates_shape": "list15" if isinstance(gates, list)
            and len(gates) == len(GATE_IDS) else "bad",
            "gate_ids_match": isinstance(gates, list)
            and [str(g.get("id")) for g in gates
                 if isinstance(g, dict)] == list(GATE_IDS),
            "gate_rows": [
                {
                    "is_dict": isinstance(g, dict),
                    "status_ok": isinstance(g, dict)
                    and g.get("status") in ("pass", "fail", "skip"),
                    "reason_present": isinstance(g, dict)
                    and bool(str(g.get("reason") or "").strip()),
                }
                for g in gates
            ] if isinstance(gates, list) and len(gates) == len(GATE_IDS)
            else [],
            "test_ok": isinstance(test, dict) and "exit_code" in test,
            "approvals_shape": "dict" if isinstance(approvals, dict)
            else "not_dict",
            "approvals_test_kind": test_kind,
            "approvals_test_approver": test_approver,
            "approvals_promote_kind": promote_kind,
            "approvals_promote_approver": promote_approver,
            "rollback_ok": "rollback" in command
            and str(doc.get("proposal_id") or "") in command,
            "diff_hash": (
                "match" if _sha256_text(diff) == doc["diff_sha256"]
                else "mismatch"
            ) if isinstance(diff, str) and doc.get("diff_sha256")
            else "skip",
            "content_hash": (
                "match" if content_digest(doc) == doc["content_sha256"]
                else "mismatch"
            ) if doc.get("content_sha256") else "skip",
        }
    try:
        verdict = _core.default_client().call(
            "validate", _core.GLOBAL_SPACE, facts)
    except Exception as exc:  # fail-closed，不编造通过
        raise RuntimeError(
            f"selfmod evidence core unavailable: {exc}") from exc

    gates = doc.get("gates") if isinstance(doc, dict) else None
    problems: list[str] = []
    for problem in verdict["problems"]:
        code = problem["code"]
        index = problem.get("index")
        if code == "not_object":
            problems.append("证据件缺失或不是对象")
        elif code == "missing_fields":
            problems.append(
                "缺少必填字段：" + "、".join(facts["missing_fields"]))
        elif code == "schema":
            problems.append(f"schema 不符：{doc.get('schema')!r}")
        elif code == "result":
            problems.append(f"result 非法：{doc.get('result')!r}")
        elif code == "stage":
            problems.append(f"stage 非法：{doc.get('stage')!r}")
        elif code == "edits_empty":
            problems.append("edits 为空：证据件必须记录改了什么文件")
        elif code == "edit_bad":
            problems.append(f"edits[{index}] 缺少 path/content")
        elif code == "gates_shape":
            problems.append(f"gates 必须是 {len(GATE_IDS)} 条（G0–G14）")
        elif code == "gates_order":
            seen = [str(g.get("id")) for g in gates
                    if isinstance(g, dict)]
            problems.append(f"门禁顺序/编号不符：{seen}")
        elif code == "gate_status":
            gate = gates[index]
            problems.append(
                f"{gate.get('id')} 状态非法：{gate.get('status')!r}")
        elif code == "gate_reason":
            problems.append(f"{gates[index].get('id')} 缺少中文原因")
        elif code == "test_exit":
            problems.append("test 缺少 exit_code（无法证明测试真实跑过）")
        elif code == "approvals_test":
            problems.append("缺少 test 阶段审批记录")
        elif code == "approvals_promote":
            problems.append("finalize 阶段缺少 promote 审批记录")
        elif code == "rollback":
            problems.append(
                "rollback_command 不可用（必须包含 rollback 与 proposal_id）")
        elif code == "diff_hash":
            problems.append("diff 哈希不符：证据件被改动过")
        elif code == "content_hash":
            problems.append("content_sha256 不符：证据件被改动过")
        elif code in ("crash_approvals_test", "crash_approvals_promote",
                      "crash_approvals_not_dict"):
            # 旧 Python 在此对畸形 approvals 抛 AttributeError，逐字复现。
            approvals = doc.get("approvals")
            bad = approvals if code == "crash_approvals_not_dict" else (
                approvals.get(
                    "test" if code == "crash_approvals_test" else "promote"))
            raise AttributeError(
                f"'{type(bad).__name__}' object has no attribute 'get'")
        else:  # 未知回码 fail-closed，不静默吞
            raise RuntimeError(f"unknown evidence problem code: {code}")
    return {
        "ok": bool(verdict["ok"]),
        "problems": problems,
        "checked_fields": int(verdict["checked_fields"]),
    }
