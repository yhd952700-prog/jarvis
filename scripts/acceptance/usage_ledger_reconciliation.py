"""Usage ledger reconciliation (real HTTP + real SQLite + audit).

Re-aimed 2027-01-01 (database-28b0e31a6d0d, operator scripts
batch 2) from the deleted multi-account tree + local Ollama
qwen2.5:3b to the current owner contract + an in-process stub
provider. Honest provider labelling:

* Success rounds = this script's loopback stub speaking the
  Ollama /api/chat wire shape, returning deterministic provider
  usage (prompt_eval_count=11, eval_count=7) on every round, so
  ledger rows must carry tokens_in=11 / tokens_out=7 /
  estimated=0. This proves ledger accounting against provider-
  reported usage; it does NOT prove a real Ollama model run
  (that remains a local-machine check, not an Actions claim).
* Failure rounds = same stub by model name: timeout / 401 / 429.
* Budget round = mock provider + priced model in pricing file.
* Foreign-key round = a model owned by a non-owner principal:
  either assignment is denied at creation or chat is denied
  403 ACCOUNT_KEY_NOT_OWNED; either way no usage row may appear.

Owner arrives via loopback local-session; deleted register/
login surfaces are asserted 404. Checks: one ledger row per
successful round, failure/budget/foreign rounds add no rows,
unpriced model is unknown-cost (not 0), budget actually blocks,
ledger rows join audit events by correlation_id, owner usage
summary + per-event detail agree with the ledger table.

Run: python scripts/acceptance/usage_ledger_reconciliation.py
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from account_tree_e2e import Instance, Report, error_code, request  # noqa: E402

OWNER = "owner"
STUB_MODEL = "stub-usage-model"
TOKENS_IN = 11
TOKENS_OUT = 7
SUCCESS_ROUNDS = 4


class _StubHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def do_POST(self):  # noqa: N802
        try:
            raw = self.rfile.read(
                int(self.headers.get("Content-Length") or 0))
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {}
        model = str(payload.get("model") or "")
        if "stub-timeout" in model:
            time.sleep(8)
            self._send(200, {"message": {"content": "late"},
                             "done": True})
            return
        if "stub-401" in model:
            self._send(401, {"error": "invalid api key"})
            return
        if "stub-429" in model:
            self._send(429, {"error": "quota exceeded"})
            return
        self._send(200, {
            "message": {"content": "stub-ok"},
            "done": True,
            "prompt_eval_count": TOKENS_IN,
            "eval_count": TOKENS_OUT,
        })

    def _send(self, code: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class StubServer:
    def __init__(self) -> None:
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0),
                                         _StubHandler)
        self.port = int(self.httpd.server_address[1])
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(
            target=self.httpd.serve_forever, daemon=True)

    def start(self) -> "StubServer":
        self.thread.start()
        return self

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def owner_session(inst: Instance) -> str:
    status, body = request(
        "POST", inst.base + "/v1/auth/local-session",
        {"client": "web"}, headers={"Origin": inst.base},
    )
    if status != 200 or not body.get("access_token") \
            or body.get("principal") != OWNER:
        raise RuntimeError(f"local-session failed: {status} {body}")
    return str(body["access_token"])


def create_model(inst: Instance, token: str, *, name: str,
                 provider: str, model: str,
                 owner: str = OWNER,
                 base_url: Optional[str] = None,
                 timeout: float = 30.0) -> Tuple[int, Dict[str, Any]]:
    payload: Dict[str, Any] = {
        "name": name, "provider": provider, "model": model,
        "owner_principal": owner, "is_default": False,
        "timeout": timeout, "enabled": True,
    }
    if base_url:
        payload["base_url"] = base_url
    return request("POST", inst.base + "/api/v2/model-hub/catalog",
                   payload, token=token)


def chat(inst: Instance, token: str, *, model_id: str,
         session: str, text: str) -> Tuple[int, Dict[str, Any]]:
    return request(
        "POST", inst.base + "/v1/chat",
        {"message": text, "session_id": session,
         "model_id": model_id, "use_knowledge": False},
        token=token,
    )


def usage_db(inst: Instance):
    """Read-only ledger connection (guard-pinned face:
    tests/test_h_bare_connect_fk_audit.py loads this module and
    proves writes are rejected and the file hash is untouched)."""
    from src.common.sqlite_connection import (
        connect_sqlite_readonly)
    return connect_sqlite_readonly(
        inst.env["JARVIS_ACCOUNT_USAGE_DB"], timeout=10,
        row_factory=True)


def db_rows(inst: Instance) -> List[sqlite3.Row]:
    with usage_db(inst) as conn:
        return conn.execute(
            "SELECT id, actor, key_owner, model, tokens_in, "
            "tokens_out, estimated, session_id, correlation_id "
            "FROM account_usage_events ORDER BY id").fetchall()


def audit_for(inst: Instance, token: str,
              correlation_id: str) -> List[Dict[str, Any]]:
    status, body = request(
        "GET",
        inst.base + f"/v1/audit/events"
                    f"?correlation_id={correlation_id}&limit=100",
        token=token,
    )
    if status != 200:
        raise RuntimeError(f"audit query failed: {status} {body}")
    return body.get("events") or []


def main() -> int:
    report = Report()
    stub = StubServer().start()
    pricing_fd, pricing = tempfile.mkstemp(
        prefix="usage-recon-pricing-", suffix=".json")
    with os.fdopen(pricing_fd, "w", encoding="utf-8") as handle:
        json.dump({"mock-priced": 0.5}, handle)
    inst = Instance(
        "usage-recon-",
        env_extra={
            "OLLAMA_BASE_URL": stub.base,
            "JARVIS_MODEL_PRICING_FILE": pricing,
            "JARVIS_DEFAULT_COST_QUOTA": "0.000001",
        },
        start=False,
    )
    success: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []
    try:
        inst.start()
        print(f"[info] instance {inst.base} root {inst.root} "
              f"stub {stub.base}")
        item = "owner-contract"
        for path, payload in (
            ("/v1/accounts/register",
             {"principal": "root1", "password": "x"}),
            ("/v1/auth/login",
             {"principal": OWNER, "secret": "x"}),
        ):
            status, _ = request("POST", inst.base + path, payload)
            report.check(item, f"deleted surface stays 404 {path}",
                         status, 404)
        token = owner_session(inst)
        report.check(item, "local-session owner", bool(token), True)

        item = "models"
        status, body = create_model(
            inst, token, name="owner-stub", provider="ollama",
            model=STUB_MODEL, base_url=stub.base, timeout=30)
        stub_id = str(body.get("id") or "")
        report.check(item, "owner stub model created",
                     (status, bool(stub_id)), (200, True),
                     str(body)[:160])
        pricing_info = body.get("pricing") or {}
        report.check(item, "stub model unpriced note",
                     (pricing_info.get("priced"),
                      "未定价" in str(pricing_info.get("note"))),
                     (False, True), str(pricing_info)[:160])
        models = {"stub": stub_id}
        for name in ("stub-timeout", "stub-401", "stub-429"):
            status, body = create_model(
                inst, token, name=f"owner-{name}",
                provider="ollama", model=name,
                base_url=stub.base, timeout=2.0)
            models[name] = str(body.get("id") or "")
            report.check(item, f"{name} model created",
                         (status, bool(models[name])), (200, True))
        status, priced = create_model(
            inst, token, name="owner-priced", provider="mock",
            model="mock-priced")
        models["priced"] = str(priced.get("id") or "")
        report.check(
            item, "priced model labelled priced",
            ((priced.get("pricing") or {}).get("priced"),
             (priced.get("pricing") or {}).get(
                 "price_per_1k_tokens")),
            (True, 0.5), str(priced.get("pricing"))[:160])

        item = "success-rounds"
        for idx in range(SUCCESS_ROUNDS):
            status, body = chat(
                inst, token, model_id=models["stub"],
                session=f"owner-success-{idx}",
                text="reply with two words: received")
            ok = status == 200 and body.get("status") == "completed"
            report.check(item, f"success round {idx + 1}",
                         (status, body.get("status")),
                         (200, "completed"),
                         f"corr={body.get('correlation_id')} "
                         f"reply={str(body.get('reply'))[:40]}")
            if ok:
                success.append({
                    "correlation_id": str(
                        body.get("correlation_id") or ""),
                    "session": f"owner-success-{idx}",
                })
        report.check(item, "success round total", len(success),
                     SUCCESS_ROUNDS)

        item = "failure-rounds-no-usage"
        for label, key in (("timeout", "stub-timeout"),
                           ("provider-401", "stub-401"),
                           ("provider-429", "stub-429")):
            before = len(db_rows(inst))
            status, body = chat(
                inst, token, model_id=models[key],
                session=f"fail-{uuid.uuid4().hex[:6]}",
                text="failure round")
            after = len(db_rows(inst))
            report.check(item, f"{label} not completed",
                         (status, body.get("status")),
                         (200, "error"),
                         f"corr={body.get('correlation_id')}")
            report.check(item, f"{label} adds no usage row",
                         after - before, 0)
            failures.append({"label": label, "body": body,
                             "rows_delta": after - before})

        # Foreign-owned key must never be usable by the owner.
        before = len(db_rows(inst))
        status, foreign = create_model(
            inst, token, name="foreign-stub", provider="ollama",
            model=STUB_MODEL, owner="someone-else",
            base_url=stub.base, timeout=30)
        foreign_mode = ""
        if status == 200 and foreign.get("id"):
            fstatus, fbody = chat(
                inst, token, model_id=str(foreign["id"]),
                session="fail-foreign-key", text="foreign key")
            foreign_mode = f"chat-denied-{fstatus}"
            report.check(
                item, "foreign-owned key denied at chat",
                (fstatus, error_code(fbody)),
                (403, "ACCOUNT_KEY_NOT_OWNED"),
                str(fbody)[:160])
            corr = str(fbody.get("correlation_id") or "")
            if corr:
                key_events = [
                    e for e in audit_for(inst, token, corr)
                    if (e.get("details") or {}).get("action")
                    == "key.use"]
                report.check(
                    item, "foreign denial audited by correlation",
                    (len(key_events),
                     key_events[0].get("outcome")
                     if key_events else None),
                    (1, "denied"), f"corr={corr}")
        else:
            foreign_mode = f"assign-denied-{status}"
            report.check(
                item, "foreign owner assignment denied",
                status in (400, 403, 404, 422), True,
                f"status={status} {str(foreign)[:160]}")
        report.check(item, "foreign key adds no usage row",
                     len(db_rows(inst)) - before, 0)

        before = len(db_rows(inst))
        status, body = chat(
            inst, token, model_id=models["priced"],
            session="budget-denied", text="budget round")
        after = len(db_rows(inst))
        report.check(item, "budget exceeded is 402", status, 402,
                     str(body)[:160])
        report.check(item, "budget code", body.get("code"),
                     "budget_exceeded", str(body)[:160])
        report.check(item, "budget adds no usage row",
                     after - before, 0)
        corr = str(body.get("correlation_id") or "")
        budget_events = audit_for(inst, token, corr) if corr else []
        report.check(
            item, "budget denial audited by correlation",
            (len(budget_events),
             (budget_events[0].get("details") or {}).get("reason")
             if budget_events else None),
            (1, "budget_exceeded"), f"corr={corr}")
        failures.append({"label": "budget", "body": body,
                         "rows_delta": after - before})

        item = "ledger-reconciliation"
        rows = db_rows(inst)
        report.check(item, "ledger rows = success rounds",
                     len(rows), len(success))
        report.check(
            item, "every row actor=owner key_owner=owner",
            sorted({(r["actor"], r["key_owner"]) for r in rows}),
            [(OWNER, OWNER)])
        report.check(
            item, "provider usage recorded exactly (11/7)",
            sorted({(int(r["tokens_in"]), int(r["tokens_out"]))
                    for r in rows}),
            [(TOKENS_IN, TOKENS_OUT)])
        report.check(item, "estimated=0 (provider-reported)",
                     sorted({int(r["estimated"]) for r in rows}),
                     [0])
        report.check(item, "every row has correlation_id",
                     all(r["correlation_id"] for r in rows), True)
        report.check(
            item, "ledger correlations = success correlations",
            sorted(str(r["correlation_id"]) for r in rows),
            sorted(s["correlation_id"] for s in success))

        status, summary = request(
            "GET", inst.base + "/v1/owner/usage", token=token)
        report.check(item, "owner usage summary calls",
                     (status, summary.get("calls")),
                     (200, len(success)), str(summary)[:200])
        report.check(
            item, "summary tokens agree with ledger",
            (summary.get("tokens_in"), summary.get("tokens_out")),
            (TOKENS_IN * len(success),
             TOKENS_OUT * len(success)))
        report.check(
            item, "unpriced model unknown-cost, not zero",
            (summary.get("cost_complete"),
             STUB_MODEL in (summary.get("unknown_models") or [])),
            (False, True), str(summary)[:200])

        status, detail = request(
            "GET",
            inst.base + "/v1/owner/usage/events?limit=200",
            token=token)
        report.check(item, "owner usage detail total",
                     (status, detail.get("total")),
                     (200, len(rows)), str(detail)[:200])
        detail_events = detail.get("events") or []
        report.check(
            item, "detail rows carry actor/key_owner/correlation",
            (all(e.get("actor") and e.get("key_owner")
                 for e in detail_events),
             all(e.get("correlation_id")
                 for e in detail_events)),
            (True, True))
        report.check(
            item, "detail cost unknown for unpriced model",
            (detail.get("cost_complete"),
             sorted(detail.get("unknown_models") or []),
             {e.get("cost") for e in detail_events},
             sorted({e.get("pricing_status")
                     for e in detail_events})),
            (False, [STUB_MODEL], {None}, ["unknown"]),
            str(detail)[:200])
        if success:
            status, by_corr = request(
                "GET",
                inst.base + "/v1/owner/usage/events"
                            f"?correlation_id="
                            f"{success[0]['correlation_id']}",
                token=token)
            report.check(
                item, "detail lookup by correlation_id unique",
                (status, by_corr.get("total")),
                (200, 1), str(by_corr)[:200])

        item = "ledger-audit-join"
        audit_ok = 0
        for entry in success:
            events = audit_for(inst, token,
                               entry["correlation_id"])
            chat_events = [
                e for e in events
                if (e.get("details") or {}).get("action") == "chat"]
            row = next(
                (r for r in rows
                 if r["correlation_id"] == entry["correlation_id"]),
                None)
            report.check(
                item, "ledger+audit share correlation_id",
                (bool(row), len(chat_events),
                 chat_events[0].get("outcome")
                 if chat_events else None),
                (True, 1, "allow"),
                f"corr={entry['correlation_id']}")
            if row and len(chat_events) == 1:
                audit_ok += 1
        report.check(item, "all success rounds join audit",
                     audit_ok, len(success))
        timeout_fail = failures[0]
        corr = str(timeout_fail["body"].get("correlation_id") or "")
        events = audit_for(inst, token, corr) if corr else []
        report.check(
            item, "timeout audited as error, no ledger row",
            (len(events),
             events[0].get("outcome") if events else None,
             len([r for r in rows
                  if r["correlation_id"] == corr])),
            (1, "error", 0), f"corr={corr}")
        status, body = request(
            "GET", inst.base + "/v1/audit/verify", token=token)
        report.check(item, "audit chain intact",
                     (status, body.get("ok")), (200, True),
                     str(body)[:120])
        print(f"[info] foreign_key_mode={foreign_mode}")
    except Exception:
        print("\n[server log tail]\n" + inst.tail())
        raise
    finally:
        try:
            inst.stop()
        except Exception:
            pass
        stub.stop()
        try:
            os.unlink(pricing)
        except FileNotFoundError:
            pass

    failed = report.failed()
    print(f"\nresult: {len(report.rows) - len(failed)}/"
          f"{len(report.rows)} passed")
    for row in failed:
        print(f"  FAIL {row['item']} · {row['check']}: "
              f"got={row['got']!r} expected={row['expected']!r} "
              f"{row['evidence']}")
    if not failed:
        print(f"USAGE_LEDGER_EVIDENCE checks={len(report.rows)} "
              f"failed=0 contract=local-session-owner "
              f"provider=stub-ollama-wire success={len(success)} "
              f"tokens_in={TOKENS_IN * len(success)} "
              f"tokens_out={TOKENS_OUT * len(success)}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
