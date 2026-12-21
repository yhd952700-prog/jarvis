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
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional

from src.common.redaction import redact_log_text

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
            level = str(obj.get("level") or obj.get("severity") or "INFO").upper()
            msg = str(obj.get("message") or obj.get("msg") or "")
            return {"level": level, "message": msg,
                    "space_id": obj.get("space_id"),
                    "ts": obj.get("ts") or obj.get("timestamp")}
    ts_match = _TS_RE.match(text)
    ts = ts_match.group(0).strip() if ts_match else None
    rest = text[ts_match.end():] if ts_match else text
    lvl_match = _LEVEL_RE.search(rest[:40])
    level = lvl_match.group(1) if lvl_match else "INFO"
    message = rest[lvl_match.end():].strip(" :-") if lvl_match else rest
    return {"level": level, "message": message, "space_id": None, "ts": ts}


def analyze(space_id: str, lines: Iterable[str]) -> Dict[str, Any]:
    """对一个 Space 的日志行做等级频次 + 错误聚类。"""
    if not (space_id or "").strip():
        raise LogAnalysisError("space_id 必填（日志分析按 Space 隔离）")
    raw = list(lines or [])
    truncated = len(raw) > MAX_LINES
    raw = raw[:MAX_LINES]

    levels: Counter = Counter()
    clusters: Dict[str, Dict[str, Any]] = {}
    total = 0
    dropped_cross_space = 0
    for line in raw:
        rec = _parse(str(line))
        if rec is None:
            continue
        rec_space = rec.get("space_id")
        if rec_space not in (None, "", space_id):
            dropped_cross_space += 1
            continue
        total += 1
        level = rec["level"] if rec["level"] in _LEVELS else "INFO"
        if level == "WARN":
            level = "WARNING"
        levels[level] += 1
        sig = _signature(redact_log_text(rec["message"]))
        entry = clusters.setdefault(sig, {
            "signature": sig, "count": 0, "levels": Counter(),
            "first_ts": rec.get("ts"), "last_ts": rec.get("ts"),
            "sample": redact_log_text(rec["message"])[:300],
        })
        entry["count"] += 1
        entry["levels"][level] += 1
        if rec.get("ts"):
            entry["last_ts"] = rec["ts"]
            if not entry["first_ts"]:
                entry["first_ts"] = rec["ts"]

    ordered = sorted(clusters.values(),
                       key=lambda e: (-e["count"], e["signature"]))
    out_clusters: List[Dict[str, Any]] = []
    for e in ordered[:MAX_CLUSTERS]:
        out_clusters.append({
            "signature": e["signature"], "count": e["count"],
            "levels": dict(e["levels"]),
            "first_ts": e["first_ts"], "last_ts": e["last_ts"],
            "sample": e["sample"],
        })
    errors = levels.get("ERROR", 0) + levels.get("CRITICAL", 0) + levels.get("FATAL", 0)
    return {
        "space_id": space_id,
        "total": total,
        "levels": dict(levels),
        "error_count": errors,
        "error_rate": (errors / total) if total else 0.0,
        "clusters": out_clusters,
        "cluster_total": len(clusters),
        "dropped_cross_space": dropped_cross_space,
        "truncated": truncated,
    }
