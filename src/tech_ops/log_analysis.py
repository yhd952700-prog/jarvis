"""日志分析薄切片：错误聚类 / 频次（候选入列技术组，2026-12-21）。

定位与唯一权威：日志的产生与落盘仍归既有日志面（``src.logging_config``
+ 各模块 logger + 审计链），本模块**只读分析调用方交来的行**，不建
第二日志存储、不采集、不转发。成熟开源对照：Grafana Loki（AGPL-3.0，
整包拒绝）、Fluent Bit（Apache-2.0 采集器）/ Vector（MPL-2.0 管道）
解决的是采集转发而非单机聚类，引入即第二日志系统，故登记不引入；
聚类本身是确定性文本规范化，用标准库实现并以负测钉住。

Space 隔离：结构化行带 ``space_id`` 且与请求 Space 不符即丢弃计数
（fail-closed）；无 space_id 的纯文本行视为调用方（已过 Space 成员门）
自带日志。样本经既有 ``redact_log_text`` 脱敏后才返回。

双引擎唯一权威（115 批 A）：等级归一/计数、错误率、聚类排序与上限、
截断判定只在 TS 核心 ``sidecar/src/log-cluster.ts``；本模块只做本地
解析/脱敏/签名提取 typed facts 并按索引回填签名、样本与时间戳，
日志原文/签名/样本/时间戳/记录 Space 值不过 IPC。核心不可用即抛错
fail-closed，不编造聚类报告、无 Python 回退判定。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterable, Optional

from src.common.log_value import (
    judged_level_name, judged_log_lines, judged_space_id_or_none,
    judged_ts_or_none)
from src.common.redaction import redact_log_text

# 公开上限名保留给既有调用方/测试；判定上限的唯一权威在 TS 核心，
# 本模块不以这两个值做任何判定。
MAX_LINES = 5000
MAX_CLUSTERS = 50

_LEVELS = ("DEBUG", "INFO", "WARNING", "WARN", "ERROR", "CRITICAL", "FATAL")
_LEVEL_RE = re.compile(r"\b(DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL|FATAL)\b")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\s*")
_UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
_HEX_RE = re.compile(r"\b0x[0-9a-fA-F]+\b|\b[0-9a-fA-F]{16,}\b")
_NUM_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
_QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
_WS_RE = re.compile(r"\s+")


class LogAnalysisError(ValueError):
    """输入不合规（缺 Space 等）；消息可直接展示。"""


def _signature(message: str) -> str:
    sig = _UUID_RE.sub("<uuid>", message)
    sig = _HEX_RE.sub("<hex>", sig)
    sig = _QUOTED_RE.sub("<str>", sig)
    sig = _NUM_RE.sub("#", sig)
    return _WS_RE.sub(" ", sig).strip()[:200]


def _parse(line: str) -> Optional[Dict[str, Any]]:
    text = (line or "").strip()
    if not text:
        return None
    if text.startswith("{"):
        try:
            obj = json.loads(text)
        except ValueError:
            obj = None
        if isinstance(obj, dict):
            raw_level = obj.get("level") or obj.get("severity")
            raw_msg = obj.get("message") or obj.get("msg")
            raw_space = obj.get("space_id")
            return {"level": judged_level_name(raw_level),
                    "message": raw_msg if isinstance(raw_msg, str) else "",
                    "space_id": (raw_space if raw_space is None
                                 or judged_space_id_or_none(raw_space)
                                 else object()),
                    "ts": judged_ts_or_none(
                        obj.get("ts") if obj.get("ts") is not None
                        else obj.get("timestamp"))}
    ts_match = _TS_RE.match(text)
    ts = ts_match.group(0).strip() if ts_match else None
    rest = text[ts_match.end():] if ts_match else text
    lvl_match = _LEVEL_RE.search(rest[:40])
    level = lvl_match.group(1) if lvl_match else "INFO"
    message = rest[lvl_match.end():].strip(" :-") if lvl_match else rest
    return {"level": level, "message": message, "space_id": None, "ts": ts}


def analyze(space_id: str, lines: Iterable[str]) -> Dict[str, Any]:
    """对一个 Space 的日志行做等级频次 + 错误聚类。

    聚合判定在 TS 核心（log.cluster）；这里只提取 typed
    facts 并回填本地文本。核心不可用抛错 fail-closed。
    """
    if judged_space_id_or_none(space_id) is None:
        raise LogAnalysisError("space_id 必填（日志分析按 Space 隔离）")
    raw = judged_log_lines(lines)
    if raw is None:
        raise LogAnalysisError("lines 必须是日志行列表")

    from src.dual_engine import log_cluster as contract

    plan = contract.judge_plan(space_id, len(raw))
    take = int(plan["take"])

    records: list[dict[str, Any]] = []
    timestamps: list[Any] = []
    signatures: list[dict[str, str]] = []
    signature_index: dict[str, int] = {}
    for line in raw[:take]:
        rec = _parse(line) if isinstance(line, str) else None
        if rec is None:
            records.append({
                "present": False, "cross_space": False,
                "level_code": -1, "signature_index": -1,
                "signature_rank": -1, "ts_truthy": False,
            })
            timestamps.append(None)
            continue
        rec_space = rec.get("space_id")
        if rec_space not in (None, "", space_id):
            records.append({
                "present": True, "cross_space": True,
                "level_code": -1, "signature_index": -1,
                "signature_rank": -1, "ts_truthy": False,
            })
            timestamps.append(None)
            continue
        sig = _signature(redact_log_text(rec["message"]))
        # 旧判定每条入选记录都求值样本脱敏（setdefault 参数），
        # 保留该求值序；样本只留聚类首条。
        sample = redact_log_text(rec["message"])[:300]
        index = signature_index.get(sig)
        if index is None:
            index = len(signatures)
            signature_index[sig] = index
            signatures.append({"signature": sig, "sample": sample})
        records.append({
            "present": True, "cross_space": False,
            "level_code": (_LEVELS.index(rec["level"])
                           if rec["level"] in _LEVELS else -1),
            "signature_index": index,
            "signature_rank": -1,
            "ts_truthy": bool(rec.get("ts")),
        })
        timestamps.append(rec.get("ts"))
    rank = {
        index: position
        for position, index in enumerate(sorted(
            range(len(signatures)),
            key=lambda i: signatures[i]["signature"]))
    }
    for record in records:
        if record["signature_index"] >= 0:
            record["signature_rank"] = rank[record["signature_index"]]

    verdict = contract.judge_analyze(space_id, len(raw), records)
    out_clusters: list[dict[str, Any]] = []
    for cluster in verdict["clusters"]:
        local = signatures[int(cluster["signature_index"])]
        out_clusters.append({
            "signature": local["signature"],
            "count": cluster["count"],
            "levels": dict(cluster["levels"]),
            "first_ts": timestamps[int(cluster["first_ts_index"])],
            "last_ts": timestamps[int(cluster["last_ts_index"])],
            "sample": local["sample"],
        })
    return {
        "space_id": space_id,
        "total": verdict["total"],
        "levels": dict(verdict["levels"]),
        "error_count": verdict["error_count"],
        "error_rate": float(verdict["error_rate"]),
        "clusters": out_clusters,
        "cluster_total": verdict["cluster_total"],
        "dropped_cross_space": verdict["dropped_cross_space"],
        "truncated": verdict["capped"],
    }
