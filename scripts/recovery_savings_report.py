#!/usr/bin/env python3
"""恢复自动化省人工度量（E28）：日志统计 → 度量报告。

口径：supervisor 自愈、检查点续跑、看护恢复替掉的人工次数与时间，
以日志为准——每个数字都带日志文件与行号可查；没有日志依据的不写。
不改任何恢复逻辑，只读日志。

事件分类（按 supervisor/网关日志实际措辞匹配）：
- self_heal_restart：supervisor 自动重启子进程（respawn/restarting）
- death：子进程死亡/死信（exited/dead-letter/death report）
- checkpoint_resume：检查点续跑（checkpoint resume/resumed）
- watchdog_recovery：看护恢复（watchdog ... recover/restart）
- manual_intervention：人工介入（operator restarts/manual intervention）

MTTR：同一日志内 death 事件到其后第一个 self_heal_restart/
watchdog_recovery 的时间差（需两行都有 ISO 时间戳）；无时间戳的
配对只计数、不算时长。畸形行（无法解码/空行）计数呈现，不崩溃；
日志文件缺失 exit 2 并明示。

用法：
    python scripts/recovery_savings_report.py LOG [LOG...] [--output REPORT.md]
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

_PATTERNS: Dict[str, re.Pattern] = {
    "self_heal_restart": re.compile(
        r"supervisor .*?(respawn|restarting|restart_count)|self[- ]heal", re.I
    ),
    "death": re.compile(
        r"supervisor .*?(exited|dead-letter|death report|giving up)|child .*?died", re.I
    ),
    "checkpoint_resume": re.compile(r"checkpoint .*?(resume|resumed|restore)", re.I),
    "watchdog_recovery": re.compile(r"watchdog .*?(recover|restart|recovered)", re.I),
    "manual_intervention": re.compile(
        r"operator restarts|manual intervention|人工介入|手动恢复", re.I
    ),
}
_TS = re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)")


def _parse_ts(line: str) -> Optional[datetime]:
    match = _TS.search(line)
    if not match:
        return None
    raw = match.group(1).replace(" ", "T").replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def classify_line(line: str) -> Optional[str]:
    for kind, pattern in _PATTERNS.items():
        if pattern.search(line):
            return kind
    return None


def analyze(paths: List[Path]) -> Dict[str, Any]:
    events: List[Dict[str, Any]] = []
    malformed = 0
    total_lines = 0
    for path in paths:
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), start=1):
            total_lines += 1
            if not line.strip() or "�" in line:
                malformed += 1
                continue
            kind = classify_line(line)
            if kind:
                ts = _parse_ts(line)
                events.append(
                    {
                        "kind": kind,
                        "file": str(path),
                        "line": lineno,
                        "ts": ts.isoformat() if ts else None,
                        "text": line.strip()[:200],
                    }
                )
    counts: Dict[str, int] = {kind: 0 for kind in _PATTERNS}
    for event in events:
        counts[event["kind"]] += 1
    # MTTR 配对：death → 其后第一个恢复类事件（同文件、行号在后）
    recoveries: List[Dict[str, Any]] = []
    pending: List[Dict[str, Any]] = []
    for event in events:
        if event["kind"] == "death":
            pending.append(event)
        elif event["kind"] in ("self_heal_restart", "watchdog_recovery") and pending:
            death = pending.pop(0)
            seconds = None
            if death["ts"] and event["ts"]:
                delta = datetime.fromisoformat(event["ts"]) - datetime.fromisoformat(
                    death["ts"]
                )
                seconds = delta.total_seconds()
            recoveries.append(
                {"death": death, "recovery": event, "mttr_seconds": seconds}
            )
    mttrs = [r["mttr_seconds"] for r in recoveries if r["mttr_seconds"] is not None]
    automated = counts["self_heal_restart"] + counts["watchdog_recovery"] + counts["checkpoint_resume"]
    return {
        "files": [str(p) for p in paths],
        "total_lines": total_lines,
        "malformed_lines": malformed,
        "counts": counts,
        "automated_recoveries": automated,
        "manual_interventions": counts["manual_intervention"],
        "unrecovered_deaths": len(pending),
        "mttr_samples": len(mttrs),
        "mttr_seconds_avg": round(sum(mttrs) / len(mttrs), 3) if mttrs else None,
        "recoveries": recoveries,
        "events": events,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    counts = report["counts"]
    lines = [
        "# 恢复自动化省人工度量报告（E28）",
        "",
        "> 数字全部来自下列日志，逐项带文件:行号；无日志依据的不写。",
        "> 口径：自动化恢复次数 = supervisor 自愈重启 + 看护恢复 + 检查点续跑；",
        "> 每一次自动化恢复即一次被替掉的人工重启（时间节省以 MTTR 实测为准，",
        "> 无时间戳配对只计数不估时长）。",
        "",
        f"- 日志文件：{', '.join(report['files'])}",
        f"- 总行数：{report['total_lines']}（畸形/空行 {report['malformed_lines']}）",
        f"- supervisor 自愈重启：{counts['self_heal_restart']}",
        f"- 看护恢复：{counts['watchdog_recovery']}",
        f"- 检查点续跑：{counts['checkpoint_resume']}",
        f"- 死亡/死信事件：{counts['death']}（未恢复 {report['unrecovered_deaths']}）",
        f"- 人工介入：{report['manual_interventions']}",
        f"- 自动化恢复合计（替掉的人工次数）：{report['automated_recoveries']}",
        f"- MTTR 样本：{report['mttr_samples']}，平均秒数："
        f"{report['mttr_seconds_avg'] if report['mttr_seconds_avg'] is not None else '无带时间戳配对，不估算'}",
        "",
        "## 事件明细（文件:行号）",
        "",
    ]
    for event in report["events"]:
        lines.append(
            f"- [{event['kind']}] {event['file']}:{event['line']} {event['text']}"
        )
    if not report["events"]:
        lines.append("- （日志中无匹配事件——如实记 0，不编造）")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", nargs="+", help="日志文件路径")
    parser.add_argument("--output", help="报告输出路径（缺省打印到 stdout）")
    args = parser.parse_args(argv)
    paths = [Path(p) for p in args.logs]
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        print(f"日志文件缺失：{', '.join(missing)}", file=sys.stderr)
        return 2
    report = analyze(paths)
    markdown = render_markdown(report)
    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
        print(f"已写 {args.output}（自动化恢复 {report['automated_recoveries']} 次，"
              f"人工介入 {report['manual_interventions']} 次）")
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
