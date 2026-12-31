"""黄金回归残留④：跨进程文件锁 / last_run 新鲜度 / 模型绑定。

旧 passed 不得长期用：last_run 过期（默认 7 天，env
JARVIS_GOLDEN_MAX_AGE_DAYS 可调）或与基线/期望模型不一致时
status fail-closed blocked 并给出 stale/model_mismatch 理由；
账本读-改-写整段走既有跨进程文件锁（atomic_write
json_ledger_write_txn / portalocker），并发进程不丢更新。
"""
import json
import multiprocessing
import os
import time

import pytest

from src.evaluation.golden_regression import GOLDEN_CASES, GoldenRegression


def _scorer(metric, output, reference=None, regex=None):
    return {"metric": metric, "value": 1.0, "name": metric,
            "reason": "fake", "engine": "fake"}


def _outputs():
    return {c.id: "ok" for c in GOLDEN_CASES}


def _reg(tmp_path, **kw):
    return GoldenRegression(store_path=str(tmp_path / "golden.json"),
                            scorer=_scorer, **kw)


def _passed_with_baseline(tmp_path, model="model-a", **kw):
    reg = _reg(tmp_path, **kw)
    reg.run(_outputs(), source="model", model=model)
    status = reg.set_baseline()
    assert status["blocked"] is False
    return reg


def _rewrite_ledger(tmp_path, mutate):
    path = tmp_path / "golden.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    return data


class TestFreshness:
    def test_stale_last_run_blocks_with_stale_reason(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() - 8 * 86400))
        status = reg.status()
        assert status["blocked"] is True
        assert any(r.startswith("stale_last_run") for r in status["reasons"])

    def test_fresh_within_threshold_still_passes(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() - 6 * 86400))
        assert reg.status()["blocked"] is False

    def test_env_threshold_tightens(self, tmp_path, monkeypatch):
        monkeypatch.setenv("JARVIS_GOLDEN_MAX_AGE_DAYS", "1")
        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() - 2 * 86400))
        status = reg.status()
        assert status["blocked"] is True
        assert any(r.startswith("stale_last_run") for r in status["reasons"])

    def test_invalid_run_at_fail_closed(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        for bad in (None, "yesterday", True, float("nan")):
            _rewrite_ledger(tmp_path, lambda d, b=bad: d["last_run"].update(
                run_at=b))
            status = reg.status()
            assert status["blocked"] is True, bad
            assert any("stale" in r or "run_time" in r
                       for r in status["reasons"]), (bad, status["reasons"])

    def test_future_run_at_beyond_skew_fail_closed(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() + 86400))
        assert reg.status()["blocked"] is True

    def test_stale_run_cannot_set_baseline(self, tmp_path):
        reg = _reg(tmp_path)
        reg.run(_outputs(), source="model", model="model-a")
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() - 30 * 86400))
        with pytest.raises(ValueError):
            reg.set_baseline()

    def test_gate_blocks_stale(self, tmp_path):
        from src.evaluation.golden_gate import check_golden_gate

        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            run_at=time.time() - 8 * 86400))
        decision = check_golden_gate(
            "test", status_provider=lambda: reg.status())
        assert decision.allowed is False
        assert decision.state == "blocked"
        assert "stale" in decision.reason


class TestModelBinding:
    def test_last_model_differs_from_baseline_blocks(self, tmp_path):
        reg = _passed_with_baseline(tmp_path, model="model-a")
        result = reg.run(_outputs(), source="model", model="model-b")
        assert result["blocked"] is True
        assert any(r.startswith("model_mismatch")
                   for r in result["reasons"])
        assert result["eligible_for_baseline"] is False
        status = reg.status()
        assert status["blocked"] is True
        assert any(r.startswith("model_mismatch")
                   for r in status["reasons"])

    def test_tampered_last_model_blocks_status(self, tmp_path):
        reg = _passed_with_baseline(tmp_path, model="model-a")
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            model="model-b", reasons=[], blocked=False))
        status = reg.status()
        assert status["blocked"] is True
        assert any(r.startswith("model_mismatch")
                   for r in status["reasons"])

    def test_missing_last_model_against_model_baseline_blocks(
            self, tmp_path):
        reg = _passed_with_baseline(tmp_path, model="model-a")
        _rewrite_ledger(tmp_path, lambda d: d["last_run"].update(
            model=None, reasons=[], blocked=False))
        assert reg.status()["blocked"] is True

    def test_expected_model_mismatch_blocks(self, tmp_path):
        reg = _passed_with_baseline(tmp_path, model="model-a")
        assert reg.status(expected_model="model-a")["blocked"] is False
        status = reg.status(expected_model="model-b")
        assert status["blocked"] is True
        assert any(r.startswith("model_mismatch")
                   for r in status["reasons"])

    def test_gate_expected_model(self, tmp_path):
        from src.evaluation.golden_gate import check_golden_gate

        _passed_with_baseline(tmp_path, model="model-a")
        store = str(tmp_path / "golden.json")
        monkeypatch_env = os.environ.get("JARVIS_GOLDEN_STORE")
        os.environ["JARVIS_GOLDEN_STORE"] = store
        try:
            ok = check_golden_gate("test", expected_model="model-a")
            assert ok.allowed is True and ok.state == "passed"
            bad = check_golden_gate("test", expected_model="model-b")
            assert bad.allowed is False and bad.state == "blocked"
            assert "model_mismatch" in bad.reason
        finally:
            if monkeypatch_env is None:
                os.environ.pop("JARVIS_GOLDEN_STORE", None)
            else:
                os.environ["JARVIS_GOLDEN_STORE"] = monkeypatch_env

    def test_modelless_baseline_and_run_still_pass(self, tmp_path):
        # 旧口径兼容：基线与 last 都无模型（显式 outputs）不误伤。
        reg = _reg(tmp_path)
        reg.run(_outputs())
        assert reg.set_baseline()["blocked"] is False
        assert reg.run(_outputs())["blocked"] is False
        assert reg.status()["blocked"] is False


def _use_oneshot():
    # 子进程不共享父进程的 sidecar supervisor（fork 后恢复超时）；
    # 用仓内显式 test transport 直连同一 TS 核心。
    from src.dual_engine import golden_regression as contract

    contract._default_client = contract.oneshot_client()


def _child_run(store, model, barrier):
    _use_oneshot()
    reg = GoldenRegression(store_path=store, scorer=_scorer)
    barrier.wait(timeout=30)
    for _ in range(2):
        reg.run(_outputs(), source="model", model=model)


class TestCrossProcessLock:
    def test_concurrent_processes_do_not_lose_baseline(self, tmp_path):
        reg = _passed_with_baseline(tmp_path, model="model-a")
        store = str(tmp_path / "golden.json")
        ctx = multiprocessing.get_context("fork")
        barrier = ctx.Barrier(3)
        procs = [ctx.Process(target=_child_run,
                             args=(store, "model-a", barrier))
                 for _ in range(2)]
        for p in procs:
            p.start()
        barrier.wait(timeout=30)
        for p in procs:
            p.join(timeout=60)
            assert p.exitcode == 0
        # 基线未被并发整文件覆盖丢掉，账本仍可读且通过。
        status = reg.status()
        assert status["baseline_score"] == pytest.approx(1.0)
        assert status["baseline_model"] == "model-a"
        assert status["blocked"] is False
        assert os.path.exists(store + ".lock")

    def test_write_txn_waits_for_foreign_lock_holder(self, tmp_path):
        # 外部进程持锁期间 run 的落盘必须等锁（串行化），
        # 而不是绕过锁直接整文件覆盖。
        from src.common.atomic_write import exclusive_file_lock

        reg = _passed_with_baseline(tmp_path, model="model-a")
        store = str(tmp_path / "golden.json")
        ctx = multiprocessing.get_context("fork")
        started = ctx.Event()
        release = ctx.Event()

        def hold():
            with exclusive_file_lock(store + ".lock",
                                     description="test holder"):
                started.set()
                release.wait(timeout=30)

        holder = ctx.Process(target=hold)
        holder.start()
        assert started.wait(timeout=30)
        done = ctx.Event()

        def writer():
            _use_oneshot()
            GoldenRegression(store_path=store, scorer=_scorer).run(
                _outputs(), source="model", model="model-a")
            done.set()

        w = ctx.Process(target=writer)
        w.start()
        assert not done.wait(timeout=2.0), "writer bypassed the file lock"
        release.set()
        assert done.wait(timeout=30)
        w.join(timeout=30)
        holder.join(timeout=30)
        assert w.exitcode == 0 and holder.exitcode == 0
        assert reg.status()["blocked"] is False


class TestSentinelCrossCheck:
    """C 片发现：哨兵在但账本被换成无 baseline 内容，不得读
    no_baseline 放行（ledger_integrity 两例）。"""

    def test_sentinel_with_empty_ledger_fail_closed(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        assert os.path.exists(str(tmp_path / "golden.json")
                              + ".baseline-set")
        (tmp_path / "golden.json").write_text("{}", encoding="utf-8")
        status = reg.status()
        assert status["blocked"] is True
        assert status["baseline_set"] is True
        assert any("ledger" in r or "baseline" in r
                   for r in status["reasons"])
        assert "no_baseline" not in status["reasons"]

    def test_sentinel_with_last_run_only_fail_closed(self, tmp_path):
        reg = _passed_with_baseline(tmp_path)
        _rewrite_ledger(tmp_path, lambda d: d.pop("baseline"))
        status = reg.status()
        assert status["blocked"] is True
        assert status["baseline_set"] is True
        assert "no_baseline" not in status["reasons"]
        # 损坏态不得被新 run/baseline 静默覆盖洗白。
        with pytest.raises(Exception):
            reg.run(_outputs(), source="model", model="model-a")
