"""Route I/J v13: approval submit push-ledger full-file judging.

Measured live 2026-12-31 (v12): approval submit p50 ~595ms on
the production push ledger (1426 entries, 432KB) while decide
was p50 5ms. Root cause, profiled segment by segment: one
submit loads the whole ledger three times (gate / claim /
final account), each load strict-judging every node
(duplicate-key hooks + per-node plain-JSON walk), saves it
twice with indent=1 (pure-Python JSON encoder over every
node, bloated file), and scans every stock key through
char-by-char NFKC folding on the dedupe miss. All three are
O(ledger) judging repeated per submit and grow without bound.

Root fix, semantics unchanged:
- strict verdict is a pure function of the exact bytes, so
  load_push_ledger caches it content-addressed (sha256);
  identical bytes plain-parse, any changed byte re-judges.
  The TS ledger_shape call still runs on every load.
- save uses compact separators (C encoder, smaller file).
- dedupe contains folds ASCII keys at C speed (NFKC is the
  identity on ASCII; shadow/fullwidth keys keep the full
  fold and still dedupe).
"""
from __future__ import annotations

import json

from src.ai.approval import ApprovalWorkflow
from src.common.notify_value import push_ledger_contains
from src.tasks.push_ledger import load_push_ledger, save_push_ledger


class _Audit:
    def log_event(self, **kw):
        pass


class _ShapeCore:
    """Counts ledger_shape calls; verdict keep (shape authority
    itself is covered by the dual-engine tests)."""

    def __init__(self):
        self.calls = 0

    def call(self, method, space_id, params=None):
        assert method == "ledger_shape"
        self.calls += 1
        return {"shape": "keep" if params["has_entries"]
                else "keep_add_entries"}


def _seed(path, entries=1500):
    ledger = {"entries": {
        f"ai:apr_{i:012x}": {
            "kind": "ai", "approval_id": f"apr_{i:012x}",
            "title": "t", "account": "", "at": 1700000000,
            "status": "failed", "sent": 0, "failed": 0,
            "reason": "no_account"}
        for i in range(entries)}}
    save_push_ledger(path, ledger)
    return ledger


def test_strict_verdict_cached_by_content_not_by_path(
        tmp_path, monkeypatch):
    import src.common.atomic_value as atomic_value

    real_strict = atomic_value.strict_json_loads
    judged = []

    def counting(text):
        judged.append(len(text))
        return real_strict(text)

    monkeypatch.setattr(atomic_value, "strict_json_loads", counting)
    path = tmp_path / "ledger.json"
    _seed(path)
    core = _ShapeCore()
    first = load_push_ledger(path, client=core)
    second = load_push_ledger(path, client=core)
    third = load_push_ledger(path, client=core)
    assert first == second == third
    assert len(first["entries"]) == 1500
    # Three loads of identical bytes: strict judging ran once,
    # the TS shape verdict still ran on every load.
    assert len(judged) == 1
    assert core.calls == 3
    # Returned structures are independent parses, not aliases.
    first["entries"].clear()
    assert len(load_push_ledger(path, client=core)["entries"]) == 1500


def test_changed_bytes_rejudged_corrupt_still_empty(tmp_path):
    path = tmp_path / "ledger.json"
    _seed(path, entries=3)
    core = _ShapeCore()
    assert len(load_push_ledger(path, client=core)["entries"]) == 3
    # Duplicate keys / NaN after a cached valid verdict: the
    # changed bytes re-judge and still read corrupt-empty.
    path.write_text('{"entries":{"a:1":{}},"entries":{}}',
                    encoding="utf-8")
    assert load_push_ledger(path, client=core) == {"entries": {}}
    path.write_text('{"entries":{"a:1":{"sent":NaN}}}',
                    encoding="utf-8")
    assert load_push_ledger(path, client=core) == {"entries": {}}
    # And a valid rewrite is seen again (no stale cache).
    _seed(path, entries=5)
    assert len(load_push_ledger(path, client=core)["entries"]) == 5


def test_save_compact_roundtrip(tmp_path):
    path = tmp_path / "ledger.json"
    ledger = _seed(path, entries=50)
    raw = path.read_text(encoding="utf-8")
    assert json.loads(raw) == ledger
    assert "\n" not in raw  # compact: no indent-bloated file
    assert load_push_ledger(path, client=_ShapeCore()) == ledger


def test_contains_shadow_keys_still_dedupe():
    entries = {
        "ai:apr_1": {},
        "ａｉ:apr_2": {},          # fullwidth shadow
        " ai:apr_3 ": {},        # ASCII whitespace shadow
        "ai:apr_4": {},
    }
    assert push_ledger_contains(entries, "ai:apr_1") is True
    assert push_ledger_contains(entries, "ai:apr_2") is True
    assert push_ledger_contains(entries, "ai:apr_3") is True
    assert push_ledger_contains(entries, "ai:apr_9") is False
    assert push_ledger_contains({}, "ai:apr_1") is False
    assert push_ledger_contains(None, "ai:apr_1") is False


def test_submit_over_large_ledger_true_run():
    # conftest points JARVIS_DATA_DIR at a tmp dir; seed the
    # production-shaped ledger there and submit for real
    # (TS core via the conftest one-shot transport).
    from src.tasks.approval_push import _ledger_path, push_ledger

    path = _ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    _seed(path)
    workflow = ApprovalWorkflow(audit_store=_Audit())
    req = workflow.submit("ship it", "deploy", "bot-a")
    assert workflow.status(req.id) == "pending"
    entries = push_ledger()["entries"]
    assert f"ai:{req.id}" in entries
    assert len(entries) == 1501
    # Decide path untouched and still fast-path correct.
    assert workflow.approve(req.id, "hughes") is not None
    assert workflow.status(req.id) == "approved"
