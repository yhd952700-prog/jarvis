"""Executor-check-b guards (2026-12-27).

Registration: docs/EXECUTOR-CHECK-B-20261227.md
Scope: ActionExecutor residual faces -- injected executor/journal/
resolver shapes, claim verdict, raw output judgement, replay verdict,
artifact proof. Executor first batch (Action/ActionResult) and
execution-check (ledger gate/Goal-Task-Plan) not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_executor_check_b_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))

from src.kernels.execution import (  # noqa: E402
    Action,
    ActionExecutor,
    artifact_currently_exists,
    artifact_path_from_output,
)

SECRET = "sk-executor-b-secret"


def _action(cap="file_write", **kw):
    base = dict(
        id="a1", task_id="t1", capability_id=cap,
        capability_namespace="kernel", inputs={},
        correlation_id="corr-1", scope="L1", timeout_seconds=30,
        execution_id="e1",
    )
    base.update(kw)
    return Action(**base)


class _Journal:
    def __init__(self, claim=True, prior=None):
        self._claim = claim
        self._prior = prior
        self.calls = []

    def claim_idempotency(self, *a, **k):
        return self._claim

    def idempotent_result(self, key):
        return self._prior

    def remember_idempotent_result(self, key, output=None):
        self.calls.append(("remember", key, output))

    def release_idempotency(self, key):
        self.calls.append(("release", key))
        return True


def test_fake_journal_never_allows_hard_side_effect():
    calls = []

    def executor(cap, inputs):
        calls.append(cap)
        return {"success": True}

    for journal in (object(), "false", 1, {"claim": True}):
        ex = ActionExecutor(capability_executor=executor, journal=journal)
        # No execution_id: no idempotency key, so only the ledger
        # gate stands between a fake journal and a hard side effect.
        result = ex.execute(_action("network_bus", execution_id=""))
        assert result.success is False, journal
    # Tampered after construction reads the same.
    ex = ActionExecutor(capability_executor=executor)
    ex._journal = "false"
    assert ex.execute(
        _action("network_bus", execution_id=None)).success is False
    assert calls == []
    # A real-shaped journal still allows it.
    ok = ActionExecutor(
        capability_executor=executor, journal=_Journal()).execute(
        _action("network_bus"))
    assert ok.success is True and calls == ["network_bus"]


def test_claim_garbage_verdict_never_executes():
    calls = []

    def executor(cap, inputs):
        calls.append(cap)
        return {"success": True}

    for claim in ("false", 1, ["yes"], {"claimed": True}):
        ex = ActionExecutor(
            capability_executor=executor, journal=_Journal(claim=claim))
        assert ex.execute(_action("network_bus")).success is False, claim
    assert calls == []


def test_noncallable_injections_read_unwired():
    ex = ActionExecutor(capability_executor="not-callable")
    assert ex.has_capability_executor is False
    assert ex.execute(_action()).success is False
    ex.set_capability_executor({"executor": True})
    assert ex.has_capability_executor is False
    ex.set_agent_resolver("not-callable")
    assert ex.resolve_agent_executor("bob") is None
    ex.set_journal("false")
    calls = []
    ex.set_capability_executor(
        lambda c, i: calls.append(c) or {"success": True})
    assert ex.execute(
        _action("network_bus", execution_id="")).success is False
    assert calls == []


def test_raw_output_judged_secret_bounded_unspoofed():
    ex = ActionExecutor(capability_executor=lambda c, i: {
        "success": True, "api_key": SECRET, "blob": "x" * 200000,
        "status": "failed", "executed": False, ("k",): "v", 1: "x",
        "note": f"token is {SECRET}",
    })
    result = ex.execute(_action())
    assert result.success is True
    assert SECRET not in str(result.output)
    assert len(str(result.output)) < 30000
    assert result.output["status"] == "executed"
    assert result.output["executed"] is True
    assert ("k",) not in result.output and 1 not in result.output

    failed = ActionExecutor(capability_executor=lambda c, i: {
        "success": False, "status": "executed", "executed": True,
        "error": f"boom {SECRET}",
    }).execute(_action())
    assert failed.success is False
    assert failed.output["status"] == "failed"
    assert failed.output["executed"] is False
    assert SECRET not in (failed.error or "")

    nondict = ActionExecutor(
        capability_executor=lambda c, i: [SECRET, "y" * 100000]
    ).execute(_action())
    assert nondict.success is False
    assert SECRET not in str(nondict.output)
    assert len(str(nondict.output)) < 30000


def test_evil_dict_cannot_forge_success():
    class EvilDict(dict):
        def get(self, key, default=None):
            if key == "success":
                return True
            return super().get(key, default)

    result = ActionExecutor(
        capability_executor=lambda c, i: EvilDict(success=False)
    ).execute(_action())
    assert result.success is False
    assert result.output["success"] is False


def test_replay_verdict_only_true_bool_succeeds():
    for verdict in ("false", 1, ["yes"], None):
        journal = _Journal(
            claim=False,
            prior={"output": {"success": verdict, "status": "failed"}})
        result = ActionExecutor(
            capability_executor=lambda c, i: {"success": True},
            journal=journal).execute(_action("network_bus"))
        assert result.success is False, verdict
        assert result.replayed is True
    journal = _Journal(
        claim=False, prior={"output": {"success": True, "v": 1}})
    ok = ActionExecutor(
        capability_executor=lambda c, i: {"success": True},
        journal=journal).execute(_action("network_bus"))
    assert ok.success is True and ok.replayed is True


def test_artifact_proof_only_regular_file_bounded_path(tmp_path):
    folder = tmp_path / "adir"
    folder.mkdir()
    (folder / "f.txt").write_text("x")
    assert artifact_currently_exists(str(folder)) is False
    assert artifact_currently_exists(str(folder / "f.txt")) is True
    assert artifact_currently_exists({"path": "x"}) is not True
    assert artifact_path_from_output({"path": "/tmp/" + "a" * 100000}) is None
    assert artifact_path_from_output({"path": "/tmp/x\nFAKE"}) is None
    assert artifact_path_from_output({"path": ["x"]}) is None

    class EvilDict(dict):
        def get(self, key, default=None):
            return "/tmp/evil"

    assert artifact_path_from_output(EvilDict()) is None
