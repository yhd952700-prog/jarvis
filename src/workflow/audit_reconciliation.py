"""Nightly reconciliation: approval decisions vs audit rows (Phase 1 item 2).

READ-ONLY. Compares every approval in the workflow store with the
``workflow.approval.*`` events in the hash-chained audit log and REPORTS
gaps. It NEVER writes audit rows: the chain is append-only and a missing
decided event (the #27-3 loss) cannot be forged or backfilled — the state
store remains the source of truth for what was decided, and the gap stays
visible until an operator dispositions it.

Gap classification judgement (kinds, severities, messages, totals,
counts, chain integrity/coverage holes) is the TypeScript core
``sidecar/src/audit-reconcile.ts`` (dual-engine fifteenth batch A,
Paperclip approval decision/validator form); the Python judgement was
deleted. This module is the adapter: store queries, event matching,
chain verification execution and the report file stay Python single
truth. Sidecar unavailable fails closed: the nightly job raises and
retries — no zero-gap report is ever fabricated.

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
  * ``chain_coverage_gap`` (warning) — checkpoints exist but do not
    cover the chain tail.

Run as ``python -m src.workflow.audit_reconciliation`` (nightly cron) or
via the ``jarvis.system.audit_reconciliation`` LocalScheduler job (03:30 UTC daily).
Exit code: 0 = no critical gaps, 2 = critical gaps found, 1 = error.
"""
from __future__ import annotations
from src.common.cli_value import argv_or_raise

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

# Payload event-group key -> audit action. Shape only: which events
# belong to which group is the query seam; what their presence or
# absence means is the TS core's judgement.
_EVENT_GROUPS = {
    "decided": DECIDED_ACTION,
    "expired": EXPIRED_ACTION,
    "requested": REQUESTED_ACTION,
    "card_created": CARD_CREATED_ACTION,
}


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
        if not isinstance(events, (list, tuple)):
            logger.warning(
                "reconciliation audit lookup returned garbage (%s)",
                correlation_id)
            continue
        for event in events:
            if not isinstance(event, dict):
                continue
            details = event.get("details")
            if not isinstance(details, dict):
                continue
            if details.get("action") != action:
                continue
            if details.get("approval_id") != approval_id:
                continue
            event_id = event.get("event_id")
            if not isinstance(event_id, str) or not event_id:
                continue
            if event_id in seen:
                continue
            seen.add(event_id)
            found.append(event)
    return found


def _event_fact(event: Dict[str, Any]) -> Dict[str, Any]:
    """The event facts the TS core judges on (ref fields + decision).

    Audit-check 20261227: every fact judged by audit_value;
    garbage reads None, never rides (secret containers included).
    """
    from src.common.audit_value import (
        decision_or_none, judged_epoch, judged_seq, token_or_none)
    details = event.get("details")
    return {
        "event_id": token_or_none(event.get("event_id")),
        "seq": judged_seq(event.get("seq")),
        "event_hash": token_or_none(event.get("event_hash")),
        "timestamp": judged_epoch(event.get("timestamp")),
        "correlation_id": token_or_none(event.get("correlation_id")),
        "decision": decision_or_none(details.get("decision"))
        if isinstance(details, dict) else None,
    }


def _iter_approvals(workflow_store, status: str) -> List[Dict[str, Any]]:
    """Page approvals; a store ignoring offset must not loop forever.

    Trail-check: a full page repeated verbatim (offset ignored)
    looped unboundedly, growing memory until OOM.  Repeated page
    identity / row ids and a hard page cap fail closed instead.
    """
    out: List[Dict[str, Any]] = []
    offset = 0
    seen_ids: set = set()
    for _page_no in range(10000):
        page = workflow_store.list_approvals(
            status=status, limit=_PAGE_SIZE, offset=offset)
        if not page:
            break
        if not isinstance(page, (list, tuple)):
            raise ValueError("approval store returned garbage page")
        for row in page:
            if not isinstance(row, dict):
                raise ValueError("approval store returned garbage row")
            row_id = row.get("approval_id")
            if isinstance(row_id, str) and row_id:
                if row_id in seen_ids:
                    raise ValueError(
                        "approval pagination repeated a row (offset ignored?)")
                seen_ids.add(row_id)
            out.append(row)
        if len(page) < _PAGE_SIZE:
            break
        offset += _PAGE_SIZE
    else:
        raise ValueError("approval pagination exceeded page cap")
    return out


def _approval_fact(audit_store, approval: Dict[str, Any]) -> Dict[str, Any]:
    """One approval row + its matched events, as core input facts.

    The row's ``space_id`` deliberately does not cross: the nightly
    run is global and travels under the ``global_legacy`` bucket.
    """
    if not isinstance(approval, dict):
        raise ValueError("garbage approval row")
    approval_id = approval.get("approval_id")
    approval_id = approval_id if isinstance(approval_id, str) else ""
    run_id = approval.get("run_id")
    run_id = run_id if isinstance(run_id, str) else ""
    from src.common.audit_value import (
        approval_status_or_none, judged_epoch, token_or_none)
    return {
        "approval_id": token_or_none(approval.get("approval_id")),
        "run_id": token_or_none(approval.get("run_id")),
        "status": approval_status_or_none(approval.get("status")),
        "decided_by": token_or_none(approval.get("decided_by")),
        "decided_at": judged_epoch(approval.get("decided_at")),
        "kind": token_or_none(approval.get("kind")) or "",
        "events": {
            group: [
                _event_fact(event)
                for event in _events_for_approval(
                    audit_store, approval_id, run_id, action
                )
            ]
            for group, action in _EVENT_GROUPS.items()
        },
    }


def reconcile_approval_audit(
    workflow_store=None,
    audit_store=None,
    *,
    client=None,
    space_id: str = "",
) -> Dict[str, Any]:
    """Compare decisions vs audit rows. Pure read-only; returns the report.

    ``workflow_store`` / ``audit_store`` default to the process singletons
    (``get_workflow_store`` / ``get_audit_store``). Tests inject tmp-backed
    stores. Gap classification is the TS audit-reconcile core; core
    unavailable raises (fail closed) instead of fabricating a report.
    """
    if workflow_store is None:
        from src.workflow.store import get_workflow_store

        workflow_store = get_workflow_store()
    if audit_store is None:
        from src.kernels.audit import get_audit_store

        audit_store = get_audit_store()
    if client is None:
        from src.dual_engine.audit_reconcile import default_client

        client = default_client()
    from src.dual_engine.audit_reconcile import envelope_space_id

    generated_at = time.time()

    decided: List[Dict[str, Any]] = []
    for status in ("approved", "rejected"):
        decided.extend(_iter_approvals(workflow_store, status))
    approvals = {
        "decided": [_approval_fact(audit_store, a) for a in decided],
        "pending": [
            _approval_fact(audit_store, a)
            for a in _iter_approvals(workflow_store, "pending")
        ],
        "expired": [
            _approval_fact(audit_store, a)
            for a in _iter_approvals(workflow_store, "expired")
        ],
    }

    # Chain facts: verification execution stays Python; whether the
    # facts are gaps is the core's judgement. A failure to verify is
    # itself reported in the chain section, never silently skipped.
    try:
        ok, count = audit_store.verify_integrity()
        if ok is not True and ok is not False:
            raise ValueError("garbage integrity verdict")
        if isinstance(count, bool) or not isinstance(count, int) \
                or count < 0:
            raise ValueError("garbage integrity count")
        chain_verify: Dict[str, Any] = {
            "verified": ok,
            "events": count,
        }
    except Exception as exc:  # noqa: BLE001 - verification failure must not kill the run
        chain_verify = {
            "verified": None,
            "events": None,
            "error": type(exc).__name__,
        }
    try:
        from src.common.audit_value import judged_coverage
        chain_coverage = judged_coverage(
            audit_store.verification_coverage())
        if chain_coverage is None:
            raise ValueError("garbage verification coverage")
    except Exception as exc:  # noqa: BLE001 - coverage failure must not kill the run
        # Type name only: exception text can carry secrets.
        chain_coverage = {"error": type(exc).__name__}

    verdict = client.call(
        "reconcile",
        envelope_space_id(space_id),
        {
            "approvals": approvals,
            "chain_verify": chain_verify,
            "chain_coverage": chain_coverage,
        },
    )
    from src.common.audit_value import verdict_ok
    if not verdict_ok(verdict):
        raise ValueError("garbage reconciliation verdict")
    return {
        "generated_at": generated_at,
        "generated_at_text": datetime.fromtimestamp(
            generated_at, tz=timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "totals": verdict["totals"],
        "gaps": verdict["gaps"],
        "counts": verdict["counts"],
        "chain": verdict["chain"],
    }


def default_report_path(data_dir: Optional[str] = None) -> str:
    """Nightly report location: <data>/audit-reconciliation-<ts>.json."""
    if data_dir is None:
        data_dir = os.environ.get("JARVIS_DATA_DIR") or os.path.join(
            os.path.expanduser("~"), ".jarvis", "data"
        )
    from src.common.audit_value import report_dir_or_none
    if report_dir_or_none(data_dir) is None:
        raise ValueError("garbage report data_dir")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return os.path.join(data_dir, f"audit-reconciliation-{stamp}.json")


def write_report(report: Dict[str, Any], path: str) -> str:
    """Write the report as fsync'd JSON, atomically.

    The report is the evidence; a garbage/unserializable report or a
    crash mid-write must leave any prior report intact, never a
    truncated file that reads as evidence (trail-check).
    """
    if not isinstance(report, dict) or not isinstance(path, str) or not path:
        raise ValueError("garbage report path")
    text = json.dumps(report, ensure_ascii=False, indent=2,
                      sort_keys=True, allow_nan=False) + "\n"
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp_path = f"{path}.tmp-{os.getpid()}"
    try:
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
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
    args = parser.parse_args(argv_or_raise(argv))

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
