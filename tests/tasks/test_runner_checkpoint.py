"""Runner 检查点精确续跑 — 崩溃续跑的真实验收测试。

验收口径（任务书）：
1. 检查点每 N 行持久化一次；进程被 `kill -9` 后重拉，从最后检查点续跑：
   已完成的不重做、未完成的补做、最终总数与单次跑通一致 —— kill 前后
   两次跑的输出**逐行一致**（去重后无缺无多）。
2. 检查点文件损坏/缺失时能报错并安全重建（不静默从头重做吞掉进度）。

不能用 mock 假装崩溃 —— 那样测不出「水位是否已真正落盘」这个唯一要害。
这里的 kill 测试用真的 SIGKILL，跟既有 `test_execution_journal.py`
的崩溃测试同一哲学。
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from src.kernels.execution import ExecutionEngine, Goal, PlanStatus, TaskStatus
from src.kernels.execution._journal import (
    CheckpointCorruptError,
    CheckpointMissingError,
    ExecutionJournal,
    completed_sha256,
)
from src.tasks.checkpoint import (
    CheckpointedBatch,
    checkpoint_interval_from_env,
)

# 本文件在 tests/tasks/ 下，parents 依次是：[0]=tests/tasks [1]=tests [2]=仓库根。
ROOT = Path(__file__).resolve().parents[2]
assert (ROOT / "src" / "kernels").is_dir(), f"ROOT 算错了: {ROOT}"

# 与既有崩溃测试同一目标文本：分解器稳定产出 3 个任务。
GOAL_TEXT = "search the archive, plan the rollout, and store the result"
GOAL_ID = "goal-checkpoint-recovery"


def _goal() -> Goal:
    return Goal(id=GOAL_ID, natural_language=GOAL_TEXT, scope="L1")


def _recording_executor(bag: list):
    def capability_executor(capability_id, inputs):
        bag.append(capability_id)
        return {"success": True, "ok": True, "capability": capability_id}

    return capability_executor


def _items(n: int) -> list:
    return [f"item-{i:03d}" for i in range(n)]


def _work(item_id: str) -> dict:
    idx = int(item_id.split("-")[1])
    return {"v": idx * 2}


def _read_lines(path: Path) -> list:
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# ---------------------------------------------------------------------------
# 1. journal 检查点：落点 / 校验 / 篡改 / 缺失 / 重建
# ---------------------------------------------------------------------------


class TestJournalCheckpoint:
    def test_checkpoint_every_n(self, tmp_path):
        j = ExecutionJournal(str(tmp_path / "j.db"))
        j.record("e1", "execution_started")
        cps = []
        for name in ["A", "B", "C", "D"]:
            j.record("e1", "task_completed", task_name=name)
            cps.append(j.record_completion_checkpoint("e1", interval=2))
        assert cps[0] is None  # 1 个完成：未到间隔
        assert cps[1] is not None and cps[1].completed_count == 2
        assert cps[2] is None  # 3 个完成：未到间隔
        assert cps[3] is not None and cps[3].completed_count == 4
        latest = j.latest_checkpoint("e1")
        assert latest is not None
        assert latest.completed_count == 4
        assert latest.completed_sha256 == completed_sha256({"A", "B", "C", "D"})
        assert latest.total_expected is None
        assert j.verify_checkpoint("e1") == latest
        j.close()

    def test_no_checkpoint_without_completions(self, tmp_path):
        j = ExecutionJournal(str(tmp_path / "j.db"))
        j.record("e1", "execution_started")
        assert j.record_completion_checkpoint("e1", interval=2) is None
        assert j.latest_checkpoint("e1") is None
        with pytest.raises(CheckpointMissingError):
            j.verify_checkpoint("e1")
        with pytest.raises(CheckpointMissingError):
            j.resume_completed("e1")
        j.close()

    def test_verify_rejects_tampered_checkpoint_then_rebuild(self, tmp_path):
        j = ExecutionJournal(str(tmp_path / "j.db"))
        for name in ["A", "B"]:
            j.record("e1", "task_completed", task_name=name)
        cp = j.record_completion_checkpoint("e1", interval=2, force=True)
        assert cp is not None and cp.completed_count == 2
        # 篡改检查点行：哈希不再与水位重放一致。
        j._conn.execute(
            "UPDATE journal_checkpoints SET completed_sha256 = ? WHERE id = ?",
            ("0" * 64, cp.id),
        )
        j._conn.commit()
        with pytest.raises(CheckpointCorruptError):
            j.verify_checkpoint("e1")
        with pytest.raises(CheckpointCorruptError):
            j.resume_completed("e1")
        # 安全重建：从事件全量重算，旧的损坏行留作证据，新行取而代之。
        rebuilt = j.rebuild_checkpoint("e1")
        assert rebuilt.completed_count == 2
        assert rebuilt.completed_sha256 == completed_sha256({"A", "B"})
        assert j.verify_checkpoint("e1") == rebuilt
        assert j.resume_completed("e1") == {"A", "B"}
        j.close()

    def test_missing_checkpoint_rebuilds_from_replay(self, tmp_path):
        j = ExecutionJournal(str(tmp_path / "j.db"))
        for name in ["A", "B", "C"]:
            j.record("e1", "task_completed", task_name=name)
        # 检查点出现之前就已跑完的旧执行：无检查点行，但事件都在。
        with pytest.raises(CheckpointMissingError):
            j.resume_completed("e1")
        rebuilt = j.rebuild_checkpoint("e1")
        assert rebuilt.completed_count == 3
        assert j.resume_completed("e1") == {"A", "B", "C"}
        j.close()

    def test_verify_ignores_completions_after_watermark(self, tmp_path):
        j = ExecutionJournal(str(tmp_path / "j.db"))
        j.record("e1", "task_completed", task_name="A")
        j.record("e1", "task_completed", task_name="B")
        cp = j.record_completion_checkpoint("e1", interval=2, force=True)
        assert cp is not None
        # 水位之后又完成一个：校验仍按水位重放通过，续跑返回全量集合。
        j.record("e1", "task_completed", task_name="C")
        assert j.verify_checkpoint("e1") == cp
        assert j.resume_completed("e1") == {"A", "B", "C"}
        j.close()


# ---------------------------------------------------------------------------
# 2. CheckpointedBatch：kill -9 续跑逐行一致 / 损坏 / 缺失 / 重建
# ---------------------------------------------------------------------------

_BATCH_CHILD_SRC = '''
import sys, time
sys.path.insert(0, {root!r})
from src.tasks.checkpoint import CheckpointedBatch

out, n, interval, sleep_ms = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
items = ["item-%03d" % i for i in range(n)]

def work(item_id):
    time.sleep(sleep_ms / 1000.0)
    idx = int(item_id.split("-")[1])
    return {"v": idx * 2}

batch = CheckpointedBatch(out, interval=interval)
batch.run(items, work)
print("BATCH-DONE")
'''.replace("{root!r}", repr(str(ROOT)))


class TestCheckpointedBatch:
    def test_uninterrupted_run_writes_checkpoints(self, tmp_path):
        out = tmp_path / "out.jsonl"
        batch = CheckpointedBatch(str(out), interval=100)
        records = batch.run(_items(250), _work)
        assert len(records) == 250
        assert [r["id"] for r in records] == _items(250)
        assert len(_read_lines(out)) == 250
        payload = batch.verify()
        assert payload is not None
        assert payload["completed_count"] == 250
        assert payload["last_id"] == "item-249"

    def test_kill9_then_resume_matches_single_run(self, tmp_path):
        items = _items(60)
        # 一次跑通的对照：同一批 items、同一确定性 work。
        ref_out = tmp_path / "ref.jsonl"
        CheckpointedBatch(str(ref_out), interval=10).run(items, _work)
        ref_bytes = ref_out.read_bytes()

        # 中途 kill -9 的那次跑。
        out = tmp_path / "out.jsonl"
        script = tmp_path / "child_batch.py"
        script.write_text(_BATCH_CHILD_SRC, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        proc = subprocess.Popen(
            [sys.executable, str(script), str(out), "60", "10", "80"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
        )
        killed_rows = 0
        deadline = time.time() + 30
        while time.time() < deadline:
            if out.exists():
                killed_rows = len(_read_lines(out))
                if killed_rows >= 5:
                    break
            time.sleep(0.05)
        assert killed_rows >= 5, "子进程迟迟没有落盘，无法制造中途崩溃"
        proc.send_signal(signal.SIGKILL)
        _, stderr = proc.communicate(timeout=30)
        assert proc.returncode == -signal.SIGKILL, (
            f"子进程应被 SIGKILL 杀死，实际 rc={proc.returncode} stderr={stderr[-500:]}"
        )
        assert 0 < killed_rows < 60, f"kill 时应只完成一部分，实际 {killed_rows}/60"

        # 续跑：子进程死在首个检查点（每 10 项）之前，输出有行、检查点
        # 缺失 —— 直接续跑必须报 CheckpointMissingError，绝不静默从头重做；
        # 显式重建（从输出文件重算水位）后再续跑。
        batch = CheckpointedBatch(str(out), interval=10)
        with pytest.raises(CheckpointMissingError):
            batch.run(items, _work)
        rebuilt = batch.rebuild_checkpoint()
        assert rebuilt["completed_count"] == killed_rows

        resumed_calls: list = []

        def counting_work(item_id: str) -> dict:
            resumed_calls.append(item_id)
            return _work(item_id)

        records = batch.run(items, counting_work)
        assert resumed_calls == items[killed_rows:], (
            f"续跑应恰好补做未完成的 {60 - killed_rows} 项，实际补了 {len(resumed_calls)} 项"
        )
        assert len(records) == 60
        assert out.read_bytes() == ref_bytes, "kill-9 续跑的输出必须与一次跑通逐行一致"
        assert batch.verify()["completed_count"] == 60

    def test_corrupt_checkpoint_raises_and_rebuild_recovers(self, tmp_path):
        items = _items(50)
        out = tmp_path / "out.jsonl"
        batch = CheckpointedBatch(str(out), interval=10)
        batch.run(items[:30], _work)
        assert len(_read_lines(out)) == 30
        # 损坏检查点文件：写垃圾内容。
        ckpt = Path(str(out) + ".checkpoint.json")
        ckpt.write_text("{not json", encoding="utf-8")
        with pytest.raises(CheckpointCorruptError):
            CheckpointedBatch(str(out), interval=10).run(items, _work)
        # 安全重建：从输出文件重算水位，再续跑；最终与一次跑通一致。
        rebuilt = CheckpointedBatch(str(out), interval=10).rebuild_checkpoint()
        assert rebuilt["completed_count"] == 30
        records = CheckpointedBatch(str(out), interval=10).run(items, _work)
        assert len(records) == 50
        ref_out = tmp_path / "ref.jsonl"
        CheckpointedBatch(str(ref_out), interval=10).run(items, _work)
        assert out.read_bytes() == ref_out.read_bytes()

    def test_missing_checkpoint_raises_and_rebuild_recovers(self, tmp_path):
        items = _items(50)
        out = tmp_path / "out.jsonl"
        CheckpointedBatch(str(out), interval=10).run(items[:30], _work)
        ckpt = Path(str(out) + ".checkpoint.json")
        assert ckpt.exists()
        ckpt.unlink()  # 检查点丢失，但输出文件还在：绝不静默从头重做。
        with pytest.raises(CheckpointMissingError):
            CheckpointedBatch(str(out), interval=10).run(items, _work)
        rebuilt = CheckpointedBatch(str(out), interval=10).rebuild_checkpoint()
        assert rebuilt["completed_count"] == 30
        records = CheckpointedBatch(str(out), interval=10).run(items, _work)
        assert len(records) == 50
        assert [r["id"] for r in records] == items

    def test_corrupt_output_line_fails_closed(self, tmp_path):
        items = _items(20)
        out = tmp_path / "out.jsonl"
        CheckpointedBatch(str(out), interval=10).run(items[:10], _work)
        with open(out, "a", encoding="utf-8") as f:
            f.write("{broken line\n")
        with pytest.raises(CheckpointCorruptError):
            CheckpointedBatch(str(out), interval=10).run(items, _work)
        with pytest.raises(CheckpointCorruptError):
            CheckpointedBatch(str(out), interval=10).rebuild_checkpoint()

    def test_duplicate_ids_fail_closed(self, tmp_path):
        out = tmp_path / "out.jsonl"
        with open(out, "w", encoding="utf-8") as f:
            f.write(json.dumps({"id": "item-000", "result": {"v": 0}}) + "\n")
            f.write(json.dumps({"id": "item-000", "result": {"v": 0}}) + "\n")
        batch = CheckpointedBatch(str(out), interval=10)
        batch.rebuild_checkpoint()
        with pytest.raises(CheckpointCorruptError):
            batch.run(_items(5), _work)

    def test_interval_from_env(self, monkeypatch):
        assert checkpoint_interval_from_env() == 100
        monkeypatch.setenv("JARVIS_CHECKPOINT_INTERVAL", "25")
        assert checkpoint_interval_from_env() == 25
        monkeypatch.setenv("JARVIS_CHECKPOINT_INTERVAL", "not-a-number")
        assert checkpoint_interval_from_env() == 100
        monkeypatch.setenv("JARVIS_CHECKPOINT_INTERVAL", "0")
        assert checkpoint_interval_from_env() == 100


# ---------------------------------------------------------------------------
# 3. 引擎接入：终态检查点 + 真杀进程后检查点可校验、已完成不重跑
# ---------------------------------------------------------------------------

_ENGINE_CHILD_SRC = '''
import os, signal, sys
sys.path.insert(0, {root!r})
from src.kernels.execution import ExecutionEngine, Goal
from src.kernels.execution._journal import ExecutionJournal

db_path, kill_after = sys.argv[1], int(sys.argv[2])
journal = ExecutionJournal(db_path)
calls = {"n": 0}

def capability_executor(capability_id, inputs):
    calls["n"] += 1
    if calls["n"] > kill_after:
        os.kill(os.getpid(), signal.SIGKILL)   # 硬杀，无清理机会
    return {"success": True, "ok": True, "capability": capability_id}

engine = ExecutionEngine(journal=journal, checkpoint_interval=1)
engine.set_capability_executor(capability_executor)
engine.execute_goal(
    Goal(id={goal_id!r}, natural_language={goal_text!r}, scope="L1")
)
print("SHOULD-NOT-REACH-HERE")
'''.replace("{root!r}", repr(str(ROOT))).replace(
    "{goal_id!r}", repr(GOAL_ID)
).replace("{goal_text!r}", repr(GOAL_TEXT))


class TestEngineCheckpoint:
    def test_completed_goal_has_verifiable_final_checkpoint(self, tmp_path):
        db = str(tmp_path / "j.db")
        engine = ExecutionEngine(journal=ExecutionJournal(db))
        engine.set_capability_executor(_recording_executor([]))
        ctx = engine.execute_goal(_goal())
        assert len(ctx.completed_tasks) == 3
        j = ExecutionJournal(db)
        cp = j.latest_checkpoint(GOAL_ID)
        assert cp is not None, "跑完的执行必须有终态检查点"
        assert cp.completed_count == 3
        assert cp.total_expected == 3
        assert j.verify_checkpoint(GOAL_ID) == cp
        assert j.resume_completed(GOAL_ID) == set(
            j.completed_task_names(GOAL_ID)
        )
        j.close()

        # 第二次跑：已完成的全部跳过，检查点仍可校验。
        executed: list = []
        engine2 = ExecutionEngine(journal=ExecutionJournal(db))
        engine2.set_capability_executor(_recording_executor(executed))
        ctx2 = engine2.execute_goal(_goal())
        assert executed == []
        assert ctx2.plan.status == PlanStatus.COMPLETED
        j2 = ExecutionJournal(db)
        assert j2.verify_checkpoint(GOAL_ID).completed_count == 3
        j2.close()

    def test_kill9_mid_goal_then_resume_checkpoint_verifies(self, tmp_path):
        db = str(tmp_path / "j.db")
        script = tmp_path / "child_engine.py"
        script.write_text(_ENGINE_CHILD_SRC, encoding="utf-8")
        env = dict(
            os.environ,
            PYTHONPATH=str(ROOT),
            AUDIT_DB_PATH=str(tmp_path / "child_audit.db"),
        )
        proc = subprocess.run(
            [sys.executable, str(script), db, "1"],
            capture_output=True, text=True, timeout=120, env=env,
        )
        assert proc.returncode == -signal.SIGKILL, (
            f"子进程应被 SIGKILL 杀死，实际 rc={proc.returncode} "
            f"stdout={proc.stdout!r} stderr={(proc.stderr or '')[-500:]}"
        )
        assert "SHOULD-NOT-REACH-HERE" not in proc.stdout

        journal = ExecutionJournal(db)
        finished = journal.completed_task_names(GOAL_ID)
        assert len(finished) == 1, f"崩溃前已完成的任务未落盘: {finished}"
        # 检查点间隔为 1：崩溃前那 1 个完成已落水位，且可校验。
        cp = journal.latest_checkpoint(GOAL_ID)
        assert cp is not None
        assert cp.completed_count == 1
        assert journal.verify_checkpoint(GOAL_ID) == cp
        journal.close()

        # 重启续跑：已完成的不得重跑；检查点重建/校验路径不得阻断续跑。
        executed: list = []
        engine = ExecutionEngine(journal=ExecutionJournal(db))
        engine.set_capability_executor(_recording_executor(executed))
        ctx = engine.execute_goal(_goal())
        done_names = {
            t.name for t in ctx.plan.tasks if t.status == TaskStatus.COMPLETED
        }
        assert done_names >= finished, (
            f"已完成的任务在续跑后必须仍是完成态: {done_names} vs {finished}"
        )
        # 已完成任务的能力不得被再次调用（副作用不许执行两次）。
        assert len(executed) == len(set(executed)), f"有任务被重复执行: {executed}"
        j = ExecutionJournal(db)
        assert j.verify_checkpoint(GOAL_ID).completed_count == len(
            j.completed_task_names(GOAL_ID)
        )
        j.close()
