"""只读报告：生成「开源技术雷达周报」到本地文件。

报告只写入 ``data/intel/reports/``（已被 ``.gitignore`` 忽略），不进入代码库。
每条建议都标注「由 AI 生成，未经人工复核」。

判定唯一权威（双引擎 293 批 A）：候选状态计数与标签/回落、
许可证 allowed 显示、公告生态包名与已查询空公告分支、版本
变更回落链、能力缺口 relevant 过滤与四态标签、建议
adoptable/rejected 分区、未获取三源去重序、来源 history
分支、空节分支与报告戳截断全部在 TS 核
sidecar/src/intel-report-judgement.ts（IPC intel.report，
global_legacy 信封）；本模块只留薄适配——按旧序探针并提取
typed facts（真值/状态等值码/dict 取值/去重等值 token），
仓库/名称/URL/文案原文不进 IPC、本地回填。Python 旧判定
已删除，核心不可用 fail-closed：不产报告、不落盘、无
Python 回落判定。写文件 IO 与时钟留 Python。
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from src._time import utc_now
from src.common.scan_value import single_line as _single_line
from src.common.session_value import secret_shaped_text
from src.dual_engine import intel_report_judgement as _contract
from src.intel.models import (
    AdvisoryRecord,
    Candidate,
    ChangeRecord,
    GapRecord,
    LicenseRecord,
    ProposalRecord,
    ProvenanceRecord,
    ScanBudget,
    IntelSnapshot,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DISCLAIMER = "由 AI 生成，未经人工复核"

# Label text refilled locally per TS verdict code;
# code 3 (status) / 4 (gap) means the raw value.
_STATUS_LABELS = ["已获取", "部分未获取", "未获取"]
_GAP_LABELS = [
    "🟢 真接线", "🟡 半成品", "🔴 假实现", "⚫ 完全没有",
]


def _judge(method, params):
    """One judgement call to the TS sole authority; fail closed."""
    return _contract.judge(
        method, _contract.GLOBAL_SPACE, params)


def default_report_path(now: str | None = None) -> Path:
    """默认报告路径；``data/`` 已被 gitignore，不会污染代码库。

    The stamp is alphanumerics only: a ``../`` stamp previously
    traversed out of the reports directory, and a tampered
    ``take`` (-1/999/container) sliced arbitrarily.
    """
    raw = now if type(now) is str and now else utc_now().isoformat()
    stamp = "".join(ch for ch in raw if ch.isalnum())[:64] or "report"
    verdict = _judge("stamp", {"length": len(stamp)})
    take = verdict.get("take") if type(verdict) is dict else None
    if type(take) is not int or take < 1 or take > len(stamp):
        take = min(len(stamp), 15)
    return (
        _PROJECT_ROOT / "data" / "intel" / "reports"
        / f"osi-radar-{stamp[:take]}.md")


def write_report(text: str, path: Path | str) -> Path:
    """Atomic write via the sole authority: a symlinked
    destination is replaced itself, never followed into the
    victim file (report-check-d)."""
    from src.common.atomic_write import atomic_write_text
    if type(text) is not str:
        raise ValueError("report text must be text")
    if type(path) is str:
        if not path.strip() or len(path) > 4096 \
                or secret_shaped_text(path):
            raise ValueError("report path shape rejected")
    elif type(path) not in (Path,) and type(path).__name__ not in (
            "PosixPath", "WindowsPath"):
        raise ValueError("report path shape rejected")
    destination = Path(path)
    atomic_write_text(destination, text)
    return destination


def _table(
    headers: Sequence[str],
    rows: Iterable[Sequence[Any]],
) -> list[str]:
    def cell(value: Any) -> str:
        # Exact scalar text only: containers previously repr-rode
        # (secrets included) and pipes/newlines forged table rows.
        if type(value) is str:
            text = _single_line(value, 500)
            if not text:
                return "-"
        elif type(value) is int and abs(value) <= 10**18:
            text = str(value)
        elif type(value) is float and value == value and \
                abs(value) != float("inf"):
            text = str(value)
        else:
            return "-"
        return text.replace("|", "\\|")[:500]

    safe_headers = [cell(h) for h in headers]
    lines = [
        "| " + " | ".join(safe_headers) + " |",
        "|" + "|".join(["---"] * len(safe_headers)) + "|",
    ]
    for row in rows:
        lines.append(
            "| " + " | ".join(cell(c) for c in row) + " |")
    return lines


def _status_code(value: Any) -> int:
    if type(value) is not str:
        return 3
    if value == "fetched":
        return 0
    if value == "partial":
        return 1
    if value == "not_fetched":
        return 2
    return 3


def _gap_code(value: Any) -> int:
    if type(value) is not str:
        return 4
    if value == "existing":
        return 0
    if value == "partial":
        return 1
    if value == "fake":
        return 2
    if value == "missing":
        return 3
    return 4


def _status_label(code: int, raw: Any) -> Any:
    if type(code) is int and 0 <= code < 3:
        return _STATUS_LABELS[code]
    return _line(raw, 128)


def _gap_label(code: int, raw: Any) -> Any:
    if type(code) is int and 0 <= code < 4:
        return _GAP_LABELS[code]
    return _line(raw, 128)


def _pick(choice: int, first: Any, second: Any, last: Any) -> Any:
    if type(choice) is int and choice in (0, 1):
        return (first, second)[choice]
    return last


def _line(value, limit=500, fallback="-"):
    return _single_line(value, limit) or fallback


def _text_fact(value):
    return type(value) is str and bool(value.strip())


def _bool_fact(value):
    return value is True


def _seq(value, name):
    if type(value) not in (list, tuple) or len(value) > 10000:
        raise ValueError(f"intel report {name} shape rejected")
    return list(value)


_ROW_SPECS = {
    "candidate_rows": ({"lang_dash": bool, "stars_dash": bool,
                        "commit_dash": bool, "label": (0, 3),
                        "error_suffix": bool}, "candidates"),
    "license_rows": ({"allowed_code": (0, 1)}, "licenses"),
    "advisory_rows": ({"eco_pkg_dash": bool, "advisory_dash": bool,
                       "affected_dash": bool, "severity_dash": bool,
                       "status_kind": (0, 1), "label": (0, 3),
                       "error_note": (0, 2)}, "advisories"),
    "change_rows": ({"prev": (0, 2), "curr": (0, 2)}, "changes"),
    "gap_rows": ({"label": (0, 4), "files_dash": bool}, "gaps"),
    "provenance_rows": ({"version_dash": bool, "license_dash": bool,
                         "history": (0, 3), "prev": (0, 2),
                         "curr": (0, 2),
                         "detected_suffix": bool}, "provenance"),
}


def _judged_plan(plan, staged, facts):
    """Verdict refill reconciliation (intel-check-c).

    Row shapes/codes were previously unjudged: allowed_code=-1
    wrapped to the opposite licence display, 99 crashed, short
    row lists silently dropped staged rows, and counts/flags
    could contradict the staged records.
    """
    if type(plan) is not dict:
        raise ValueError("intel report verdict invalid")
    for key, (spec, staged_key) in _ROW_SPECS.items():
        rows = plan.get(key)
        if type(rows) is not list or len(rows) != len(staged[staged_key]):
            raise ValueError("intel report verdict invalid")
        for row in rows:
            if type(row) is not dict or set(row) != set(spec):
                raise ValueError("intel report verdict invalid")
            for field, want in spec.items():
                value = row[field]
                if want is bool:
                    if type(value) is not bool:
                        raise ValueError("intel report verdict invalid")
                elif type(value) is not int or not want[0] <= value <= want[1]:
                    raise ValueError("intel report verdict invalid")
    for key, staged_key in (
            ("has_candidates", "candidates"),
            ("has_licenses", "licenses"),
            ("has_advisories", "advisories"),
            ("has_changes", "changes"), ("gaps_has", "gaps"),
            ("has_provenance", "provenance")):
        if plan.get(key) is not bool(staged[staged_key]):
            raise ValueError("intel report verdict invalid")
    if plan.get("quota_has_notes") is not bool(staged["quota_notes"]):
        raise ValueError("intel report verdict invalid")
    if plan.get("capability_custom") is not facts["capability_custom"]:
        raise ValueError("intel report verdict invalid")
    if plan.get("counts") != facts["counts"]:
        raise ValueError("intel report verdict invalid")
    if plan.get("relevant") != facts["relevant"]:
        raise ValueError("intel report verdict invalid")
    if plan.get("adoptable") != facts["adoptable"] \
            or plan.get("rejected") != facts["rejected"]:
        raise ValueError("intel report verdict invalid")
    want_note = bool(staged["gaps"]) and not facts["relevant"]
    if plan.get("relevant_empty_note") is not want_note:
        raise ValueError("intel report verdict invalid")
    return plan


def render_report(
    *,
    candidates: Sequence[Candidate],
    snapshots: Sequence[IntelSnapshot],
    licenses: Sequence[LicenseRecord],
    advisories: Sequence[AdvisoryRecord],
    gaps: Sequence[GapRecord],
    proposals: Sequence[ProposalRecord],
    provenance: Sequence[ProvenanceRecord],
    changes: Sequence[ChangeRecord] = (),
    budget: ScanBudget,
    category: str,
    repo_urls: Sequence[str],
    quota_notes: Sequence[str] = (),
    capability_map_source: str | None = None,
    generated_at: str | None = None,
) -> str:
    generated = _line(generated_at, 64, "") or utc_now().isoformat()
    category = _line(category, 64, "runtime")
    capability_map_source = _line(capability_map_source, 500, "") or None
    candidates = _seq(candidates, "candidates")
    snapshots = _seq(snapshots, "snapshots")
    licenses = _seq(licenses, "licenses")
    advisories = _seq(advisories, "advisories")
    gaps = _seq(gaps, "gaps")
    proposals = _seq(proposals, "proposals")
    provenance = _seq(provenance, "provenance")
    changes = _seq(changes, "changes")
    quota_notes = [_line(note, 500, "") for note in _seq(
        quota_notes, "quota_notes")]
    quota_notes = [note for note in quota_notes if note]
    repo_urls = _seq(repo_urls, "repo_urls")
    if type(budget) is not ScanBudget or any(
            type(getattr(budget, field, None)) is not int
            or not 0 <= getattr(budget, field) <= 10**12
            for field in ("max_repos", "repos_reserved",
                          "max_api_calls", "api_calls_used",
                          "max_tokens", "tokens_used")):
        raise ValueError("intel report budget shape rejected")

    tokens: dict[Any, int] = {}

    def token(value: Any) -> int:
        # Unhashable / evil-eq repo urls previously crashed or
        # forged de-duplication; only exact text shares a token.
        key = value if type(value) is str and len(value) <= 500 \
            else ("row", len(tokens))
        if key not in tokens:
            tokens[key] = len(tokens)
        return tokens[key]

    for snapshot in snapshots:
        if type(snapshot.details) not in (list, tuple) \
                or len(snapshot.details) > 1000:
            snapshot.details = []
        else:
            snapshot.details = [
                d if type(d) is dict else {} for d in snapshot.details]
    for record in provenance:
        if type(record.change_history) is not dict:
            record.change_history = {}
    plan = _judge("render", {
        "quota_notes_count": len(quota_notes),
        "capability_custom": bool(capability_map_source),
        "repo_kind_token": token("repo"),
        "advisory_kind_token": token("advisory"),
        "candidates": [{
            "status": _status_code(c.last_status),
            "lang": _text_fact(c.language),
            "stars_none": c.stars is None,
            "commit": _text_fact(c.last_commit_at),
            "error": _text_fact(c.last_error),
            "repo_token": token(c.repo_url),
        } for c in candidates],
        "licenses": [{
            "allowed": _bool_fact(r.allowed),
        } for r in licenses],
        "advisories": [{
            "status": _status_code(r.fetch_status),
            "advisory": _text_fact(r.advisory_id),
            "eco": _text_fact(r.ecosystem),
            "pkg": _text_fact(r.package),
            "affected": _text_fact(r.affected_range),
            "severity": _text_fact(r.severity),
            "error": _text_fact(r.error_reason),
            "note": _text_fact(r.note),
            "repo_token": token(r.repo_url),
            "source_token": token(r.source_url),
        } for r in advisories],
        "changes": [{
            "pv": _text_fact(r.previous_version),
            "pc": _text_fact(r.previous_commit),
            "cv": _text_fact(r.current_version),
            "cc": _text_fact(r.current_commit),
        } for r in changes],
        "gaps": [{
            "relevant": _bool_fact(r.relevant),
            "status": _gap_code(r.status),
            "files": type(r.file_paths) in (list, tuple) and bool(r.file_paths),
        } for r in gaps],
        "proposals": [{
            "adoptable": _bool_fact(r.adoptable),
        } for r in proposals],
        "snapshots": [{
            "repo_token": token(s.repo_url),
            "details": [{
                "fetched": type(d) is dict
                and d.get("status") == "fetched",
                "resource_token": token(
                    d.get("resource") if type(d) is dict else None),
                "url_token": token(
                    d.get("url") if type(d) is dict else None),
                "reason": type(d) is dict
                and _text_fact(d.get("reason")),
            } for d in (s.details if type(s.details) in (list, tuple)
                        and len(s.details) <= 1000 else [])],
        } for s in snapshots],
        "provenance": [{
            "version": _text_fact(r.version),
            "license": _text_fact(r.license_id),
            "history": {
                "empty": not r.change_history,
                "first": _bool_fact(
                    r.change_history.get("first_capture")),
                "changed": _bool_fact(r.change_history.get("changed")),
                "pv": _text_fact(
                    r.change_history.get("previous_version")),
                "pc": _text_fact(
                    r.change_history.get("previous_commit")),
                "cv": _text_fact(
                    r.change_history.get("current_version")),
                "cc": _text_fact(
                    r.change_history.get("current_commit")),
                "detected": _text_fact(
                    r.change_history.get("detected_at")),
            },
        } for r in provenance],
    })
    # Verdict refill judged (report-check-d): tampered counts /
    # indices (-1 wrap, 999 crash) / unfetched entries must
    # never select the wrong row or fake the tallies.
    from src.common.report_value import judged_report_indices
    if type(plan) is not dict:
        raise ValueError("intel report verdict invalid")
    counts = plan.get("counts")
    if type(counts) is not list or len(counts) != 3 or any(
            type(c) is not int or c < 0 for c in counts) or \
            sum(counts) > len(candidates):
        raise ValueError("intel report verdict invalid")
    for key, staged in (("relevant", gaps),
                        ("adoptable", proposals),
                        ("rejected", proposals)):
        judged = judged_report_indices(plan.get(key), len(staged))
        if judged is None:
            raise ValueError("intel report verdict invalid")
        plan[key] = judged
    unfetched_plan = plan.get("unfetched")
    if type(unfetched_plan) is not list:
        raise ValueError("intel report verdict invalid")
    for entry in unfetched_plan:
        if type(entry) is not dict:
            raise ValueError("intel report verdict invalid")
        kind, index = entry.get("kind"), entry.get("index")
        pools = (candidates, snapshots, advisories)
        if type(kind) is not int or kind not in (0, 1, 2) or \
                type(index) is not int or \
                not 0 <= index < len(pools[kind]):
            raise ValueError("intel report verdict invalid")
        if kind == 1:
            detail = entry.get("detail")
            if type(detail) is not int or not 0 <= detail < len(
                    snapshots[index].details):
                raise ValueError("intel report verdict invalid")
    _judged_plan(plan, {
        "candidates": candidates, "licenses": licenses,
        "advisories": advisories, "changes": changes, "gaps": gaps,
        "provenance": provenance, "quota_notes": quota_notes,
    }, {
        "capability_custom": bool(capability_map_source),
        "counts": [sum(1 for c in candidates
                       if _status_code(c.last_status) == code)
                   for code in (0, 1, 2)],
        "relevant": [i for i, g in enumerate(gaps)
                     if _bool_fact(g.relevant)],
        "adoptable": [i for i, p in enumerate(proposals)
                      if _bool_fact(p.adoptable)],
        "rejected": [i for i, p in enumerate(proposals)
                     if not _bool_fact(p.adoptable)],
    })
    fetched_count, partial_count, unfetched_count = counts
    lines: list[str] = [
        "# 贾维斯 · 开源技术雷达周报",
        "",
        f"- 生成时间：{generated}",
        (
            f"- 本轮范围：GitHub 单源 + OSV 安全公告 · 提交 "
            f"{len(repo_urls)} 个仓库"
            f" · 许可证类别 `{category}`"
        ),
        "- **每一条建议均由 AI 生成，未经人工复核。**",
        "",
        "## 配额与预算",
        "",
        (
            f"- 本轮仓库：提交 {len(repo_urls)}，完整获取 "
            f"{fetched_count}，部分获取 {partial_count}，"
            f"未获取 {unfetched_count}"
        ),
        f"- 仓库数量硬顶：{budget.max_repos}，"
        f"本轮占用 {budget.repos_reserved}",
        f"- API 调用硬顶：{budget.max_api_calls}，"
        f"本轮已用 {budget.api_calls_used}",
        (
            f"- Token 硬顶：{budget.max_tokens}，"
            f"本轮实际消耗 {budget.tokens_used}"
            "（本轮未接入 LLM；0 是实际值，不是估算）"
        ),
    ]
    lines.extend(f"- 配额事件：{note}" for note in quota_notes)
    if not plan["quota_has_notes"]:
        lines.append("- 配额事件：无")

    lines.extend(["", "## 候选仓库", ""])
    if plan["has_candidates"]:
        lines.extend(_table(
            ["仓库", "语言", "Star", "最近提交", "本轮状态", "来源"],
            [(
                c.name,
                "-" if row["lang_dash"] else c.language,
                "-" if row["stars_dash"] else c.stars,
                "-" if row["commit_dash"] else c.last_commit_at,
                _status_label(row["label"], c.last_status)
                + (f"（{_line(c.last_error, 300)}）"
                   if row["error_suffix"] else ""),
                c.repo_url,
            ) for c, row in zip(
                candidates, plan["candidate_rows"], strict=False)],
        ))
    else:
        lines.append("本轮没有候选。")

    lines.extend(["", "## 许可证判定", ""])
    if plan["has_licenses"]:
        lines.extend(_table(
            ["仓库", "许可证", "判定", "类别", "可采用", "结论"],
            [(
                r.repo_url, r.license_id, r.verdict, r.category,
                ("可", "否")[row["allowed_code"]], r.reason,
            ) for r, row in zip(licenses, plan["license_rows"], strict=False)],
        ))
    else:
        lines.append("本轮没有许可证记录。")

    lines.extend([
        "", "## 安全公告", "",
        "“无公告记录”只表示本次 OSV 查询返回为空，"
        "**不代表该仓库安全**；"
        "查询失败/包名无法解析一律记为“未获取”。",
        "",
    ])
    if plan["has_advisories"]:
        lines.extend(_table(
            ["仓库", "来源", "生态/包名", "公告编号", "影响区间",
             "严重级别", "状态", "原因/说明"],
            [(
                r.repo_url,
                r.source,
                "-" if row["eco_pkg_dash"]
                else f"{r.ecosystem}/{r.package}",
                "-" if row["advisory_dash"] else r.advisory_id,
                "-" if row["affected_dash"] else r.affected_range,
                "-" if row["severity_dash"] else r.severity,
                "已查询·无公告记录" if row["status_kind"] == 0
                else _status_label(row["label"], r.fetch_status),
                _pick(row["error_note"], r.error_reason,
                      r.note, "-"),
            ) for r, row in zip(
                advisories, plan["advisory_rows"], strict=False)],
        ))
    else:
        lines.append("本轮没有安全公告记录。")

    lines.extend(["", "## 版本变更", ""])
    if plan["has_changes"]:
        lines.extend(_table(
            ["仓库", "从", "到", "发现时间", "来源"],
            [(
                r.repo_url,
                _pick(row["prev"], r.previous_version,
                      r.previous_commit, "-"),
                _pick(row["curr"], r.current_version,
                      r.current_commit, "-"),
                r.detected_at,
                r.source_url,
            ) for r, row in zip(changes, plan["change_rows"], strict=False)],
        ))
    else:
        lines.append("本轮未发现版本变化（无变化不记条目）。")

    lines.extend(["", "## 能力缺口对照", ""])
    if plan["capability_custom"]:
        lines.append(
            f"唯一对照源：`{capability_map_source}`，按四态判定。")
    else:
        lines.append(
            "唯一对照源：`docs/capability-map.md`，按四态判定。")
    lines.append(
        "未使用候选仓库 README 推断本仓能力；"
        "报告只列与本候选主题相关的行。")
    if plan["gaps_has"]:
        lines.extend(_table(
            ["仓库", "能力", "状态", "证据文件"],
            [(
                gaps[i].repo_url,
                gaps[i].capability,
                _gap_label(
                    plan["gap_rows"][i]["label"], gaps[i].status),
                "-" if plan["gap_rows"][i]["files_dash"]
                else ", ".join(
                    _line(path, 512, "")
                    for path in gaps[i].file_paths[:50]
                    if type(path) is str),
            ) for i in plan["relevant"]],
        ))
        if plan["relevant_empty_note"]:
            lines.append(
                "本轮未能在能力地图中定位到与候选主题对应的"
                "能力行；全量对照已落库，未据此推断缺口。")
    else:
        lines.append("本轮没有缺口记录。")

    lines.extend([
        "",
        "## 建议采用 / 改造（仅限许可证与缺口均通过的候选）",
        "",
    ])
    if plan["adoptable"]:
        for i in plan["adoptable"]:
            proposal = proposals[i]
            lines.append(
                f"- **{_line(proposal.repo_url, 500)}** · 策略 "
                f"{_line(proposal.strategy, 200)} · 工作量 "
                f"{_line(proposal.effort, 200)}"
                f" · 风险 {_line(proposal.risk, 200)} · 许可证结论："
                f"{_line(proposal.license_conclusion, 500)}"
                f"（{DISCLAIMER}）")
    else:
        lines.append("本轮没有候选进入建议采用列表。")

    lines.extend(["", "## 不建议采用", ""])
    if plan["rejected"]:
        for i in plan["rejected"]:
            proposal = proposals[i]
            lines.append(
                f"- **{_line(proposal.repo_url, 500)}** · 策略 "
                f"{_line(proposal.strategy, 200)} · 工作量 "
                f"{_line(proposal.effort, 200)}"
                f" · 风险 {_line(proposal.risk, 200)} · 许可证结论："
                f"{_line(proposal.license_conclusion, 500)}"
                f"（{DISCLAIMER}）")
    else:
        lines.append("本轮没有被拒绝的候选。")

    lines.extend(["", "## 本轮未获取仓库/资源及原因", ""])
    unfetched: list[str] = []
    for entry in plan["unfetched"]:
        if entry["kind"] == 0:
            candidate = candidates[entry["index"]]
            error = "未获取" if entry["fallback"] \
                else candidate.last_error
            unfetched.append(
                f"- {_line(candidate.repo_url, 500)} · 仓库 · "
                f"{_line(error, 300)}"
                f" · {_line(candidate.repo_url, 500)} · "
                f"{_line(candidate.last_assessed_at, 64)}")
        elif entry["kind"] == 1:
            snapshot = snapshots[entry["index"]]
            detail = snapshot.details[entry["detail"]]
            reason = "未获取" if entry["fallback"] \
                else detail.get("reason")
            unfetched.append(
                f"- {_line(snapshot.repo_url, 500)} · "
                f"{_line(detail.get('resource'), 128)} · "
                f"{_line(reason, 300)} · "
                f"{_line(detail.get('url'), 500)} · "
                f"{_line(detail.get('attempted_at'), 64)}")
        else:
            advisory = advisories[entry["index"]]
            error = "未获取" if entry["fallback"] \
                else advisory.error_reason
            unfetched.append(
                f"- {_line(advisory.repo_url, 500)} · OSV 安全公告 · "
                f"{_line(error, 300)}"
                f" · {_line(advisory.source_url, 500)} · "
                f"{_line(advisory.fetched_at, 64)}")
    if unfetched:
        lines.extend(unfetched)
    else:
        lines.append(
            "本轮必需抓取资源均已获取；安全公告采集状态见上表。")
    lines.append(
        "配额耗尽后本轮不再追加任何候选、公告或建议条目；"
        "表中没有的仓库即未评估。")

    lines.extend(["", "## 来源与版本", ""])
    if plan["has_provenance"]:
        lines.extend(_table(
            ["仓库", "来源", "版本", "许可证", "修改历史",
             "抓取时间"],
            [(
                r.repo_url,
                r.source,
                "-" if row["version_dash"] else r.version,
                "-" if row["license_dash"] else r.license_id,
                _history_text(r.change_history, row),
                r.captured_at,
            ) for r, row in zip(
                provenance, plan["provenance_rows"], strict=False)],
        ))
    else:
        lines.append("本轮没有来源记录。")

    lines.extend([
        "", "---", "",
        "模块边界：只接受显式仓库清单，不扫描全量开源；"
        "只发现、只建议，不自动安装依赖、不修改主分支代码、"
        "不合并第三方源码、未经人工确认不进入生产链路。",
    ])
    return "\n".join(lines) + "\n"


def _history_text(history: dict[str, Any], row: Any) -> str:
    """Refill history text per the TS verdict row."""
    kind = row["history"]
    if kind == 0:
        return "-"
    if kind == 1:
        return "首次抓取"
    if kind == 2:
        previous = _pick(
            row["prev"], history.get("previous_version"),
            history.get("previous_commit"),
            history.get("previous_commit"))
        current = _pick(
            row["curr"], history.get("current_version"),
            history.get("current_commit"),
            history.get("current_commit"))
        detected = history.get("detected_at")
        suffix = f"（{_line(detected, 64)} 发现）" \
            if row["detected_suffix"] else ""
        return (f"变更：{_line(previous, 256)} → "
                f"{_line(current, 256)}{suffix}")
    return "版本未变"
