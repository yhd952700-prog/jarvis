"""Audit traceability ("who did what") -- real HTTP acceptance.

Re-aimed 2027-01-01 (database-28b0e31a6d0d, operator scripts
batch 2) from the deleted multi-account tree (register/login,
three accounts, sub-account subtree audit scope) to the current
owner/employee contract: the owner arrives via loopback
local-session, hires employees, and every owner action must be
traceable in the audit chain. Deleted register/login surfaces
are asserted to stay 404; no account tree is resurrected.

Checks, all against a real isolated gateway process:
1. Owner operations (local-session / model create+update /
   hire employee / assign task / delete knowledge document /
   export backup) each leave an audit record with who/when/
   target/outcome fields populated.
2. Boundary: unauthenticated audit read is denied; querying a
   non-existent principal leaks no events (404 or empty, never
   owner rows); owner rows are principal_id=owner.
3. Tamper experiment: stop, UPDATE audit_store.db directly,
   restart, full verify must detect it.
4. Retention: 200 local-session operations, pruning keeps the
   newest rows, chain still verifies, DB size stays bounded.
5. Human-readable display titles (no snake_case / dotted
   namespaces / raw JSON).

Run: python scripts/acceptance/audit_traceability_e2e.py
"""
from __future__ import annotations

import os
import re
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from typing import Any, Dict, List

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts", "acceptance"))

from account_tree_e2e import Instance, Report, request  # noqa: E402

OWNER = "owner"
PASSPHRASE = "bundle-passphrase-123"
RAW_MACHINE_RE = re.compile(r"[a-z]+_[a-z]+|[a-z]+\.[a-z]+")
OPS = (
    ("local-session", "local_session"),
    ("model create", "ai.model_config.create"),
    ("model update", "ai.model_config.update"),
    ("hire employee", "employee.hired"),
    ("assign task", "assign_task"),
    ("delete document", "knowledge.document.deleted"),
    ("export backup", "account.backup.export"),
)


def owner_session(inst: Instance) -> str:
    status, body = request(
        "POST", inst.base + "/v1/auth/local-session",
        {"client": "web"}, headers={"Origin": inst.base},
    )
    if status != 200 or not body.get("access_token") \
            or body.get("principal") != OWNER:
        raise RuntimeError(f"local-session failed: {status} {body}")
    return str(body["access_token"])


def do_operations(report: Report, inst: Instance, token: str) -> None:
    item = "owner-ops"
    # Deleted account surfaces must stay deleted (no resurrection).
    for path, payload in (
        ("/v1/accounts/register",
         {"principal": "root1", "password": "x", "display_name": "x"}),
        ("/v1/auth/login", {"principal": OWNER, "secret": "x"}),
    ):
        status, _ = request("POST", inst.base + path, payload)
        report.check(item, f"deleted surface stays 404 {path}",
                     status, 404)

    status, body = request(
        "POST", inst.base + "/api/v2/model-hub/catalog",
        {"name": "audit-model-owner", "provider": "mock",
         "model": "mock-1", "owner_principal": OWNER},
        token=token,
    )
    model_id = str(body.get("id") or "")
    report.check(item, "owner creates model", (status, bool(model_id)),
                 (200, True), str(body)[:120])
    status, _ = request(
        "PUT", f"{inst.base}/api/v2/model-hub/catalog/{model_id}",
        {"model": "mock-2"}, token=token,
    )
    report.check(item, "owner updates model", status, 200)

    for employee in ("audit-staff-a", "audit-staff-b"):
        status, body = request(
            "POST", inst.base + "/v1/employees",
            {"name": employee, "agent_count": 1,
             "agent_types": ["executor"],
             "role_description": "audit traceability acceptance"},
            token=token,
        )
        report.check(item, f"owner hires {employee}",
                     (status, body.get("name")), (201, employee),
                     str(body)[:120])
        # New hires are on probation: first assign is 409
        # probation_approval_required with an approval_id; the
        # owner approves via gate-approvals and retries with the
        # slip -- the real owner flow, not a bypass.
        payload = {"employee_name": employee,
                   "instruction": "compile an audit checklist",
                   "background": True}
        status, body = request(
            "POST", inst.base + "/v1/goals/assign", payload,
            token=token)
        if status == 409:
            detail = body.get("detail")
            detail = detail if isinstance(detail, dict) else {}
            approval_id = str(
                detail.get("approval_id")
                or body.get("approval_id") or "")
            if not approval_id:
                # Error authority may flatten detail; the slip is
                # then listed by the gate-approvals inbox.
                s2, inbox = request(
                    "GET", inst.base + "/v1/gate-approvals",
                    token=token)
                print(f"[DEBUG] assign 409 body={str(body)[:300]} "
                      f"inbox_status={s2} "
                      f"inbox={str(inbox)[:500]}")
                items = []
                if isinstance(inbox, dict):
                    items = (inbox.get("approvals")
                             or inbox.get("items") or [])
                ranked = sorted(
                    (e for e in items if isinstance(e, dict)),
                    key=lambda e: employee not in str(e))
                for entry in ranked:
                    if entry.get("approval_id") or entry.get("id"):
                        approval_id = str(
                            entry.get("approval_id")
                            or entry.get("id"))
                        break
            report.check(
                item, f"probation gate blocks {employee} assign",
                bool(approval_id), True, str(body)[:200])
            astatus, abody = request(
                "POST",
                f"{inst.base}/v1/gate-approvals/{approval_id}"
                "/approve",
                {"reason": "audit acceptance"}, token=token)
            report.check(item, f"owner approves {employee} slip",
                         astatus, 200, str(abody)[:200])
            payload["probation_approval_id"] = approval_id
            status, body = request(
                "POST", inst.base + "/v1/goals/assign", payload,
                token=token)
        report.check(item, f"owner assigns task to {employee}",
                     status, 201,
                     f"goal={body.get('goal_id')} {str(body)[:200]}")

    status, body = request(
        "POST", inst.base + "/v1/knowledge/documents",
        {"text": "owner audit acceptance document, short.",
         "doc_id": "doc-owner",
         "metadata": {"title": "audit document owner"}},
        token=token,
    )
    report.check(item, "owner uploads document", status, 200,
                 str(body)[:120])
    stored_doc_id = str(body.get("document_id") or "doc-owner")
    status, body = request(
        "DELETE",
        f"{inst.base}/v1/knowledge/documents/{stored_doc_id}",
        token=token,
    )
    report.check(item, "owner deletes document",
                 (status, body.get("deleted")), (200, True),
                 f"chunks={body.get('chunks_removed')}")

    status, body = request(
        "POST", inst.base + "/v1/owner/backup/export",
        {"scope": "self", "passphrase": PASSPHRASE}, token=token,
    )
    report.check(item, "owner exports backup", status, 200,
                 str(body)[:120])


def fetch_events(inst: Instance, token: str,
                 query: str = "") -> Dict[str, Any]:
    status, body = request(
        "GET",
        f"{inst.base}/v1/audit/events?limit=1000&reverse=true{query}",
        token=token,
    )
    if status != 200:
        raise RuntimeError(f"audit events failed: {status} {body}")
    return body


def check_coverage(report: Report,
                   events: List[Dict[str, Any]]) -> None:
    item = "coverage"
    by_action: Dict[str, List[Dict[str, Any]]] = {}
    for event in events:
        by_action.setdefault(str(event.get("action") or ""),
                             []).append(event)
    for label, action in OPS:
        rows = by_action.get(action, [])
        report.check(item, f"{label} ({action}) recorded",
                     len(rows) >= 1, True, f"count={len(rows)}")
    # Employee scope: two hires + two assignments, targets named.
    hired = by_action.get("employee.hired", [])
    report.check(item, "two employee hires recorded",
                 len(hired) >= 2, True, f"count={len(hired)}")
    assigned = by_action.get("assign_task", [])
    report.check(item, "two task assignments recorded",
                 len(assigned) >= 2, True, f"count={len(assigned)}")

    required_target = {
        "ai.model_config.create", "ai.model_config.update",
        "employee.hired", "assign_task",
        "knowledge.document.deleted", "account.backup.export",
        "local_session",
    }
    missing = [
        f"{action}@seq{event.get('seq')}"
        for action in required_target
        for event in by_action.get(action, [])
        if not str(event.get("target") or "").strip()
    ]
    report.check(item, "target field populated", missing, [])

    missing_fields = []
    for event in events:
        if str(event.get("action") or "") not in {a for _, a in OPS}:
            continue
        for field in ("principal_id", "timestamp", "event_type",
                      "outcome"):
            if not event.get(field):
                missing_fields.append(
                    f"seq={event.get('seq')} missing {field}")
    report.check(item, "who/when/outcome fields populated",
                 missing_fields, [])

    for e in events:
        if e.get("action") == "account.backup.export":
            print("[DEBUG] backup.export event target=",
                  repr(e.get("target")), "details_keys=",
                  sorted((e.get("details") or {}).keys()),
                  "details_target=",
                  repr((e.get("details") or {}).get("target")))
    print("[DEBUG] action:",
          dict(Counter(str(e.get("action")) for e in events)))
    print("[DEBUG] outcome:",
          dict(Counter(str(e.get("outcome")) for e in events)))
    owner_rows = [e for e in events
                  if e.get("principal_id") == OWNER
                  and str(e.get("action") or "")
                  in {a for _, a in OPS}]
    report.check(item, "owner is the actor on owner ops",
                 len(owner_rows) >= len(OPS), True,
                 f"owner_rows={len(owner_rows)}")


def check_boundary(report: Report, inst: Instance,
                   token: str) -> None:
    item = "boundary"
    status, _ = request("GET", inst.base + "/v1/audit/events?limit=5")
    report.check(item, "unauthenticated audit read denied",
                 status in (401, 403), True, f"status={status}")
    # Non-existent principal: neutral 404 or empty page; owner
    # rows must never leak under a foreign principal filter.
    status, body = request(
        "GET", inst.base + "/v1/audit/events?principal=root1",
        token=token,
    )
    leaked = []
    if status == 200:
        leaked = [e for e in body.get("events") or []
                  if e.get("principal_id") == OWNER]
    report.check(item, "foreign principal query leaks no owner rows",
                 (status in (200, 404), leaked), (True, []),
                 f"status={status}")
    own = fetch_events(inst, token, "&principal=owner")["events"]
    report.check(item, "principal=owner returns owner rows only",
                 bool(own) and all(
                     e.get("principal_id") == OWNER for e in own),
                 True, f"count={len(own)}")


def check_readability(report: Report,
                      events: List[Dict[str, Any]]) -> None:
    item = "readability"
    bad: List[str] = []
    for event in events:
        if not str(event.get("action") or ""):
            continue
        title = str(event.get("display_title") or "")
        if not title:
            bad.append(f"seq={event.get('seq')} empty title")
        elif RAW_MACHINE_RE.search(title) or "{" in title \
                or "None" in title:
            bad.append(f"seq={event.get('seq')} {title}")
    report.check(item, "display titles human-readable, no internals",
                 bad, [],
                 f"checked={sum(1 for e in events if e.get('action'))}")


def audit_db_bytes(inst: Instance) -> int:
    path = str(inst.env["AUDIT_DB_PATH"])
    total = 0
    for suffix in ("", "-wal", "-shm"):
        try:
            total += os.path.getsize(path + suffix)
        except OSError:
            pass
    return total


def _verify(inst: Instance, token: str, *, full: bool) -> Dict[str, Any]:
    status, body = request(
        "GET",
        f"{inst.base}/v1/audit/verify?full={'true' if full else 'false'}",
        token=token,
    )
    if status != 200:
        raise RuntimeError(f"verify failed: {status} {body}")
    return body


def tamper_experiment(report: Report, inst: Instance, token: str,
                      events: List[Dict[str, Any]]) -> None:
    item = "tamper"
    target = next(
        (e for e in events if e.get("action") == "employee.hired"),
        None)
    if target is None:
        report.check(item, "tamper sample exists", False, True)
        return
    seq = int(target["seq"])
    name = str(target.get("target") or "")
    db_path = str(inst.env["AUDIT_DB_PATH"])
    report.check(item, "full verify passes before tamper",
                 _verify(inst, token, full=True)["ok"], True)
    inst.stop(cleanup=False)

    def _json_inner(value: str) -> str:
        import json as _json
        return _json.dumps(value, ensure_ascii=True)[1:-1]

    changed = ""
    for attempt in range(10):
        try:
            from src.common.sqlite_connection import connect_sqlite
            with connect_sqlite(db_path, timeout=5) as conn:
                conn.execute(
                    "UPDATE audit_events SET details = "
                    "REPLACE(details, ?, ?) WHERE seq = ?",
                    (_json_inner(name), _json_inner("tampered"), seq),
                )
                conn.commit()
                changed = conn.execute(
                    "SELECT details FROM audit_events WHERE seq = ?",
                    (seq,)).fetchone()[0]
            break
        except sqlite3.OperationalError:
            if attempt == 9:
                raise
            time.sleep(0.5)
    inst.start()
    token = owner_session(inst)
    after = fetch_events(inst, token)["events"]
    after_row = next(
        (e for e in after if int(e.get("seq") or 0) == seq), None)
    report.check(item, "direct DB edit changed displayed target",
                 bool(after_row
                      and after_row.get("target") == "tampered"),
                 True, str(changed)[:80])
    full = _verify(inst, token, full=True)
    report.check(item, "full verify detects tamper",
                 full.get("ok"), False,
                 str(full.get("first_failure")))


def growth_and_retention(report: Report) -> None:
    item = "retention-200"
    root = tempfile.mkdtemp(prefix="jarvis-audit-retention-")
    inst = Instance(
        "jarvis-audit-retention-",
        root=root,
        env_extra={
            "JARVIS_AUDIT_RETENTION_ENABLED": "1",
            "JARVIS_AUDIT_RETENTION_DAYS": "30",
            "JARVIS_AUDIT_RETENTION_MAX_ROWS": "30",
            "JARVIS_AUDIT_RETENTION_MIN_KEEP": "20",
            "JARVIS_AUDIT_RETENTION_INTERVAL_SEC": "1",
            "JARVIS_AUDIT_RETENTION_MAX_DELETE": "10000",
        },
    )
    try:
        token = owner_session(inst)
        size_0 = audit_db_bytes(inst)
        size_100 = size_0
        for index in range(1, 201):
            owner_session(inst)
            if index == 100:
                size_100 = audit_db_bytes(inst)
        time.sleep(2.0)
        owner_session(inst)  # trigger a pruning pass
        time.sleep(1.5)
        size_200 = audit_db_bytes(inst)
        rows = fetch_events(inst, token)["events"]
        count = len(rows)
        report.check(item, "200 local-session ops succeeded",
                     True, True)
        report.check(item, "pruned below 200 rows", count < 200,
                     True, f"count={count}")
        report.check(item, "keeps at least newest 20", count >= 20,
                     True, f"count={count}")
        report.check(item, "full verify still passes after pruning",
                     _verify(inst, token, full=True)["ok"], True)
        report.check(item, "DB size bounded (<5MB)",
                     size_200 < 5 * 1024 * 1024, True,
                     f"{size_0}->{size_100}->{size_200} bytes")
        print(f"[INFO] audit db bytes {size_0} / {size_100} / "
              f"{size_200}; rows after pruning={count}")
    except BaseException:
        print("[ERROR] retention instance log:\n" + inst.tail()[-4000:])
        inst.stop(cleanup=False)
        raise
    else:
        inst.stop()


def main() -> int:
    report = Report()
    root = tempfile.mkdtemp(prefix="jarvis-audit-trace-")
    inst = Instance(
        "jarvis-audit-trace-",
        root=root,
        env_extra={
            "JARVIS_KNOWLEDGE_DB": os.path.join(
                root, "knowledge.sqlite3"),
            "JARVIS_KNOWLEDGE_ALLOW_MOCK": "1",
        },
    )
    events: List[Dict[str, Any]] = []
    try:
        token = owner_session(inst)
        do_operations(report, inst, token)
        events = fetch_events(inst, token)["events"]
        check_coverage(report, events)
        check_boundary(report, inst, token)
        check_readability(report, events)
        tamper_experiment(report, inst, token, events)
    finally:
        inst.stop()
    growth_and_retention(report)

    by_action: Dict[str, List[Dict[str, Any]]] = {}
    for event in events:
        by_action.setdefault(str(event.get("action") or ""),
                             []).append(event)
    print("\n=== coverage (real audit event counts) ===")
    for label, action in OPS:
        print(f"{label} | {action} | "
              f"{len(by_action.get(action, []))}")
    failed = report.failed()
    print(f"\nresult: {len(report.rows) - len(failed)}/"
          f"{len(report.rows)} passed")
    for row in failed:
        print(f"  FAIL {row['item']} · {row['check']}: "
              f"got={row['got']!r} expected={row['expected']!r} "
              f"{row['evidence']}")
    if not failed:
        print(f"AUDIT_TRACEABILITY_EVIDENCE checks={len(report.rows)} "
              f"failed=0 contract=local-session-owner-employee "
              f"events={len(events)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
