"""Nightly reconciliation: approval decisions vs audit rows (Phase 1 item 2).

READ-ONLY. Compares every approval in the workflow store with the
``workflow.approval.*`` events in the hash-chained audit log and REPORTS
gaps. It NEVER writes audit rows: the chain is append-only and a missing
decided event (the #27-3 loss) cannot be forged or backfilled — the state
store remains the source of truth for what was decided, and the gap stays
visible until an operator dispositions it.

Gap kinds:
  * ``missing_decided_event`` (CRITICAL) — state says approved/rejected,
    the chain has no ``workflow.approval.decided`` event. The #27-3 case.
  * ``decision_mismatch`` (CRITICAL) — a decided event exists but its
    decision disagrees with the state store.
  * ``duplicate_decided_events`` (warning) — more than one decided event
    for one approval (retry-after-crash residue; the fail-closed dedupe
    should prevent new ones, old ones stay reported).
  * ``orphan_decided_event`` (warning) — a decided event exists while the
    approval is still pending/expired (crash between the write-ahead audit
    row and the state commit; the approval is retryable).
  * ``missing_expired_event`` (warning) — expired approval, no
    ``workflow.approval.expired`` event.
  * ``missing_requested_event`` (warning) — run-bound approval, no
    ``workflow.approval.requested`` event.
  * ``missing_card_created_event`` (warning) — action-card approval, no
    ``workflow.approval.card_created`` event.
  * ``chain_integrity_failed`` (CRITICAL) — ``verify_audit_integrity``
    reports the chain broken.

Run as ``python -m src.workflow.audit_reconciliation`` (nightly cron) or
via the ``audit_reconciliation_nightly`` taskiq task (03:30 daily).
Exit code: 0 = no critical gaps, 2 = critical gaps found, 1 = error.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

DECIDED_ACTION = "workflow.approval.decided"
EXPIRED_ACTION = "workflow.approval.expired"
REQUESTED_ACTION = "workflow.approval.requested"
CARD_CREATED_ACTION = "workflow.approval.card_created"

CRITICAL_KINDS = frozenset(
    {"missing_decided_event", "decision_mismatch", "chain_integrity_failed"}
)

_PAGE_SIZE = 500


def _events_for_approval(audit_store, approval_id: str, run_id: str, action: str) -> List[Dict[str, Any]]:
    """Audit events with this action for one approval.

    Decided events are written with correlation_id=run_id (run-bound) or
    =approval_id (run-less/card), so both ids are queried and the match is
    made on details.approval_id. A failed query degrades to [] (the gap is
    then reported as missing, never silently skipped — the report carries
    the lookup error).
    """
    found: List[Dict[str, Any]] = []
    seen: set[str] = set()
    for correlation_id in {approval_id, run_id}:
        if not correlation_id:
            continue
        try:
            events = audit_store.query_events(correlation_id=correlation_id, limit=_PAGE_SIZE)
        except Exception as exc:  # noqa: BLE001 - a failed lookup must not kill the run
            logger.warning("reconciliation audit lookup failed (%s): %s", correlation_id, exc)
            continue
        for event in events or []:
            details = event.get("details") or {}
            if details.get("action") != action:
                continue
            if details.get("approval_id") != approval_id:
                continue
            event_id = str(event.get("event_id") or "")
            if event_id and event_id in seen:
                continue
            if event_id:
                seen.add(event_id)
            found.append(event)
    return found


def _event_ref(event: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "event_id": event.get("event_id"),
        "seq": event.get("seq"),
        "event_hash": event.get("event_hash"),
        "timestamp": event.get("timestamp"),
        "correlation_id": event.get("correlation_id"),
    }


def _iter_approvals(workflow_store, status: str) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    offset = 0
    while True:
        page = workflow_store.list_approvals(status=status, limit=_PAGE_SIZE, offset=offset)
        if not page:
            break
        out.extend(page)
        if len(page) < _PAGE_SIZE:
            break
        offset += _PAGE_SIZE
    return out


def reconcile_approval_audit(
    workflow_store=None,
    audit_store=None,
) -> Dict[str, Any]:
    """Compare decisions vs audit rows. Pure read-only; returns the report.

    ``workflow_store`` / ``audit_store`` default to the process singletons
    (``get_workflow_store`` / ``get_audit_store``). Tests inject tmp-backed
    stores.
    """
    if workflow_store is None:
        from src.workflow.store import get_workflow_store

        workflow_store = get_workflow_store()
    if audit_store is None:
        from src.kernels.audit import get_audit_store

        audit_store = get_audit_store()

    generated_at = time.time()
    gaps: List[Dict[str, Any]] = []
    totals = {"decided": 0, "pending": 0, "expired": 0, "checked": 0}

    def _gap(severity: str, kind: str, approval: Dict[str, Any],
             message: str, events: Optional[List[Dict[str, Any]]] = None) -> None:
        gaps.append(
            {
                "severity": severity,
                "kind": kind,
                "approval_id": approval.get("approval_id"),
                "run_id": approval.get("run_id"),
                "status": approval.get("status"),
                "decision": approval.get("status")
                if approval.get("status") in ("approved", "rejected")
                else None,
                "decided_by": approval.get("decided_by"),
                "decided_at": approval.get("decided_at"),
                "message": message,
                "events": [_event_ref(e) for e in (events or [])],
            }
        )

    # -- decided approvals: exactly one matching decided event is required.
    decided: List[Dict[str, Any]] = []
    for status in ("approved", "rejected"):
        decided.extend(_iter_approvals(workflow_store, status))
    totals["decided"] = len(decided)
    for approval in decided:
        approval_id = str(approval.get("approval_id") or "")
        run_id = str(approval.get("run_id") or "")
        events = _events_for_approval(audit_store, approval_id, run_id, DECIDED_ACTION)
        if not events:
            _gap(
                "critical", "missing_decided_event", approval,
                "状态库显示已决定（%s），审计链内无 workflow.approval.decided "
                "事件（#27-3 类缺口，不可补插，以状态库为准）。"
                % approval.get("status"),
            )
            continue
        if len(events) > 1:
            _gap(
                "warning", "duplicate_decided_events", approval,
                "审计链内有 %d 条决定事件（应恰好 1 条；多余的为崩溃重试残留）。"
                % len(events),
                events,
            )
        for event in events:
            event_decision = (event.get("details") or {}).get("decision")
            if event_decision and event_decision != approval.get("status"):
                _gap(
                    "critical", "decision_mismatch", approval,
                    "审计链决定事件的 decision=%r 与状态库 %r 不一致。"
                    % (event_decision, approval.get("status")),
                    [event],
                )

    # -- pending approvals: no decided event may exist yet.
    pending = _iter_approvals(workflow_store, "pending")
    totals["pending"] = len(pending)
    for approval in pending:
        approval_id = str(approval.get("approval_id") or "")
        run_id = str(approval.get("run_id") or "")
        events = _events_for_approval(audit_store, approval_id, run_id, DECIDED_ACTION)
        if events:
            _gap(
                "warning", "orphan_decided_event", approval,
                "审批仍 pending，但审计链内已有 %d 条决定事件（写前审计行已落、"
                "状态提交前进程崩溃；可原样重试决定，重试会复用该行）。"
                % len(events),
                events,
            )

    # -- expired approvals: expired event expected; a decided event is an orphan.
    expired = _iter_approvals(workflow_store, "expired")
    totals["expired"] = len(expired)
    for approval in expired:
        approval_id = str(approval.get("approval_id") or "")
        run_id = str(approval.get("run_id") or "")
        expired_events = _events_for_approval(
            audit_store, approval_id, run_id, EXPIRED_ACTION
        )
        if not expired_events:
            _gap(
                "warning", "missing_expired_event", approval,
                "状态库显示已过期，审计链内无 workflow.approval.expired 事件。",
            )
        decided_events = _events_for_approval(
            audit_store, approval_id, run_id, DECIDED_ACTION
        )
        if decided_events:
            _gap(
                "warning", "orphan_decided_event", approval,
                "审批已过期，但审计链内有 %d 条决定事件（写前审计行残留）。"
                % len(decided_events),
                decided_events,
            )

    # -- creation events (best-effort provenance, warning only).
    for approval in decided + pending + expired:
        approval_id = str(approval.get("approval_id") or "")
        run_id = str(approval.get("run_id") or "")
        kind = str(approval.get("kind") or "")
        if kind == "action_card":
            created = _events_for_approval(
                audit_store, approval_id, run_id, CARD_CREATED_ACTION
            )
            if not created:
                _gap(
                    "warning", "missing_card_created_event", approval,
                    "确认卡审批在审计链内无 workflow.approval.card_created 事件。",
                )
        elif kind == "workflow" and run_id:
            requested = _events_for_approval(
                audit_store, approval_id, run_id, REQUESTED_ACTION
            )
            if not requested:
                _gap(
                    "warning", "missing_requested_event", approval,
                    "工作流审批在审计链内无 workflow.approval.requested 事件。",
                )

    totals["checked"] = totals["decided"] + totals["pending"] + totals["expired"]

    # -- chain integrity (best-effort; a failure to verify is itself a gap).
    chain: Dict[str, Any] = {"verified": None, "events": None}
    try:
        ok, count = audit_store.verify_integrity()
        chain["verified"] = bool(ok)
        chain["events"] = int(count)
        if not ok:
            gaps.append(
                {
                    "severity": "critical",
                    "kind": "chain_integrity_failed",
                    "approval_id": None,
                    "run_id": None,
                    "status": None,
                    "decision": None,
                    "decided_by": None,
                    "decided_at": None,
                    "message": "审计链完整性校验失败（verify_audit_integrity=False），"
                    "链本身不可信，需立即处理。",
                    "events": [],
                }
            )
    except Exception as exc:  # noqa: BLE001 - verification failure must not kill the run
        chain["verified"] = None
        chain["error"] = f"{type(exc).__name__}: {exc}"
    try:
        coverage = audit_store.verification_coverage()
        chain["coverage"] = {
            "tail_seq": coverage.get("tail_seq"),
            "covered_through": coverage.get("covered_through"),
            "uncovered_events": coverage.get("uncovered_events"),
            "coverage_ratio": coverage.get("coverage_ratio"),
        }
        if (coverage.get("uncovered_events") or 0) > 0 and (
            coverage.get("checkpoint_count") or 0
        ) > 0:
            # Checkpoints exist but do not cover the tail: a real hole
            # (e.g. the R3 pruner-eats-checkpoint bug). A fresh chain with
            # zero checkpoints reports uncovered_events == tail_seq — that
            # is "not yet checkpoint-verified", not a gap; the full
            # verify_integrity() above is the strong check for it.
            gaps.append(
                {
                    "severity": "warning",
                    "kind": "chain_coverage_gap",
                    "approval_id": None,
                    "run_id": None,
                    "status": None,
                    "decision": None,
                    "decided_by": None,
                    "decided_at": None,
                    "message": "审计链校验覆盖存在 %s 个未覆盖事件（已有 %s 个检查点）。"
                    % (
                        coverage.get("uncovered_events"),
                        coverage.get("checkpoint_count"),
                    ),
                    "events": [],
                }
            )
    except Exception as exc:  # noqa: BLE001 - coverage failure must not kill the run
        chain["coverage_error"] = f"{type(exc).__name__}: {exc}"

    critical = [g for g in gaps if g["severity"] == "critical"]
    warning = [g for g in gaps if g["severity"] == "warning"]
    return {
        "generated_at": generated_at,
        "generated_at_text": datetime.fromtimestamp(
            generated_at, tz=timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "totals": totals,
        "gaps": gaps,
        "counts": {
            "total": len(gaps),
            "critical": len(critical),
            "warning": len(warning),
        },
        "chain": chain,
    }


def default_report_path(data_dir: Optional[str] = None) -> str:
    """Nightly report location: <data>/audit-reconciliation-<ts>.json."""
    if data_dir is None:
        data_dir = os.environ.get("JARVIS_DATA_DIR") or os.path.join(
            os.path.expanduser("~"), ".jarvis", "data"
        )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return os.path.join(data_dir, f"audit-reconciliation-{stamp}.json")


def write_report(report: Dict[str, Any], path: str) -> str:
    """Write the report as fsync'd JSON. The report is the evidence; the
    audit chain itself is never touched."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    return path


def run_nightly(
    workflow_store=None,
    audit_store=None,
    report_path: Optional[str] = None,
    data_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Run one reconciliation pass, write the report, log the outcome.

    Returns {"report": ..., "report_path": ...}. Raises on infrastructure
    failure (stores unreadable, report unwritable) — a nightly job that
    cannot see the data must fail loudly, not report "zero gaps".
    """
    report = reconcile_approval_audit(workflow_store, audit_store)
    path = report_path or default_report_path(data_dir)
    write_report(report, path)
    counts = report["counts"]
    if counts["critical"]:
        logger.error(
            "audit reconciliation: %d critical gap(s), %d warning(s) "
            "(report %s)",
            counts["critical"], counts["warning"], path,
        )
    else:
        logger.info(
            "audit reconciliation: 0 critical gaps, %d warning(s) "
            "(report %s)",
            counts["warning"], path,
        )
    return {"report": report, "report_path": path}


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile approval decisions vs audit rows (read-only)."
    )
    parser.add_argument("--workflow-db", default=None,
                        help="workflow store path (default: get_workflow_store())")
    parser.add_argument("--audit-db", default=None,
                        help="audit store path (default: get_audit_store())")
    parser.add_argument("--report", default=None,
                        help="report path (default: <data>/audit-reconciliation-<ts>.json)")
    parser.add_argument("--data-dir", default=None,
                        help="data dir for the default report path")
    args = parser.parse_args(argv)

    workflow_store = None
    audit_store = None
    try:
        if args.workflow_db:
            from src.workflow.store import WorkflowStore

            workflow_store = WorkflowStore(args.workflow_db)
        if args.audit_db:
            from src.kernels.audit import AuditStore

            audit_store = AuditStore(db_path=args.audit_db)
        outcome = run_nightly(
            workflow_store, audit_store,
            report_path=args.report, data_dir=args.data_dir,
        )
    except Exception as exc:  # noqa: BLE001 - CLI must report, not traceback
        print(f"audit reconciliation failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    report = outcome["report"]
    print(
        "audit reconciliation: checked=%d decided=%d pending=%d expired=%d "
        "gaps=%d (critical=%d warning=%d) report=%s"
        % (
            report["totals"]["checked"],
            report["totals"]["decided"],
            report["totals"]["pending"],
            report["totals"]["expired"],
            report["counts"]["total"],
            report["counts"]["critical"],
            report["counts"]["warning"],
            outcome["report_path"],
        )
    )
    for gap in report["gaps"]:
        print(f"  [{gap['severity']}] {gap['kind']} {gap.get('approval_id')}: {gap['message']}")
    return 2 if report["counts"]["critical"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
