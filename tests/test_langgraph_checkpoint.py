"""LangGraph 持久 checkpoint 回归测试（flag 默认关）。

真跑：真实 LangGraph 图 + SqliteSaver 落隔离库；重启 = 子进程退出后
新子进程 resume（不是同进程换对象冒充）。langgraph-checkpoint-sqlite
是可选 extra，未装时真跑用例 skip 并如实标注，flag/校验用例恒跑。
"""
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import textwrap

import pytest

from src.ai import langgraph_checkpoint as ckpt
from src.ai import langgraph_shadow as shadow

HAS_SQLITE_SAVER = importlib.util.find_spec("langgraph.checkpoint.sqlite") is not None
needs_saver = pytest.mark.skipif(
    not HAS_SQLITE_SAVER, reason="langgraph-checkpoint-sqlite 未安装（可选 extra）"
)


def test_flag_default_off(monkeypatch, tmp_path):
    monkeypatch.delenv(ckpt.FLAG_ENV, raising=False)
    assert ckpt.checkpoint_enabled() is False
    with pytest.raises(ckpt.CheckpointDisabledError):
        ckpt.start_persistent_scenario(
            str(tmp_path / "c.db"), space_id="s1", run_id="r1")


def test_thread_id_space_discipline():
    assert ckpt.thread_id("space-1", "run-1") == "space-1:run-1"
    with pytest.raises(ValueError):
        ckpt.thread_id("", "run-1")
    with pytest.raises(ValueError):
        ckpt.thread_id("space-1", "")
    # ':' 歧义会让两个 Space 撞同一 thread，必须拒绝
    with pytest.raises(ValueError):
        ckpt.thread_id("a:b", "c")
    with pytest.raises(ValueError):
        ckpt.thread_id("a", "b:c")


@pytest.fixture()
def enabled(monkeypatch):
    monkeypatch.setenv(ckpt.FLAG_ENV, "1")
    monkeypatch.setenv(shadow.FLAG_ENV, "1")


@needs_saver
def test_restart_resume_approved_no_duplicate_prepare(enabled, tmp_path):
    db = str(tmp_path / "ck.db")
    ledger = []
    paused = ckpt.start_persistent_scenario(
        db, space_id="space-1", run_id="run-1", on_step=ledger.append)
    assert paused["paused_steps"] == ["prepare"]
    assert paused["next_nodes_at_pause"] == ["gate"]
    assert paused["interrupt_payload"]["space_id"] == "space-1"
    # 新 saver 实例（模拟重启）resume
    resumed = ckpt.resume_persistent_scenario(
        db, space_id="space-1", run_id="run-1", decision="approved",
        on_step=ledger.append)
    assert resumed["before_steps"] == ["prepare"]
    assert resumed["final_steps"] == ["prepare", "gate:approved", "execute"]
    assert resumed["matches_reference"] is True
    assert resumed["checkpoint_history_len"] >= 3
    # prepare/execute 各恰好一次；gate-enter 两次是 interrupt 重执行语义
    assert ledger.count("prepare") == 1
    assert ledger.count("execute") == 1
    assert ledger.count("gate-enter") == 2


@needs_saver
def test_restart_resume_rejected_never_executes(enabled, tmp_path):
    db = str(tmp_path / "ck.db")
    ledger = []
    ckpt.start_persistent_scenario(db, space_id="space-1", run_id="run-2",
                                   on_step=ledger.append)
    resumed = ckpt.resume_persistent_scenario(
        db, space_id="space-1", run_id="run-2", decision="rejected",
        on_step=ledger.append)
    assert resumed["final_steps"] == ["prepare", "gate:rejected", "rejected"]
    assert "execute" not in ledger
    assert resumed["matches_reference"] is True


@needs_saver
def test_double_resume_is_noop(enabled, tmp_path):
    db = str(tmp_path / "ck.db")
    ledger = []
    ckpt.start_persistent_scenario(db, space_id="s", run_id="r", on_step=ledger.append)
    first = ckpt.resume_persistent_scenario(
        db, space_id="s", run_id="r", decision="approved", on_step=ledger.append)
    second = ckpt.resume_persistent_scenario(
        db, space_id="s", run_id="r", decision="approved", on_step=ledger.append)
    assert second["final_steps"] == first["final_steps"]
    assert ledger.count("execute") == 1


@needs_saver
def test_cross_space_resume_refused(enabled, tmp_path):
    db = str(tmp_path / "ck.db")
    ckpt.start_persistent_scenario(db, space_id="space-1", run_id="run-1")
    with pytest.raises(ValueError):
        ckpt.resume_persistent_scenario(
            db, space_id="space-2", run_id="run-1", decision="approved")


@needs_saver
def test_saver_hardened_off_wal(enabled, tmp_path):
    """上游 setup() 切 WAL；硬化后必须 DELETE 且无 -wal/-shm 残留。"""
    db = str(tmp_path / "ck.db")
    ckpt.start_persistent_scenario(db, space_id="s", run_id="r")
    conn = sqlite3.connect(db)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "delete"
    finally:
        conn.close()
    assert not os.path.exists(db + "-wal")
    assert not os.path.exists(db + "-shm")


@needs_saver
def test_shadow_and_persistent_consistent(enabled, tmp_path):
    for decision in ("approved", "rejected"):
        db = str(tmp_path / f"ck-{decision}.db")
        ckpt.start_persistent_scenario(db, space_id="s", run_id="r")
        persistent = ckpt.resume_persistent_scenario(
            db, space_id="s", run_id="r", decision=decision)
        shadowed = shadow.run_shadow_scenario(decision, space_id="s", run_id="r")
        assert persistent["final_steps"] == shadowed["final_steps"]
        assert persistent["matches_reference"] is shadowed["matches_reference"] is True


_DRIVER = textwrap.dedent(
    """
    import json, sys
    from src.ai import langgraph_checkpoint as ckpt
    phase, db, ledger_path = sys.argv[1], sys.argv[2], sys.argv[3]
    def note(step):
        with open(ledger_path, "a") as f:
            f.write(step + "\\n")
    if phase == "start":
        print(json.dumps(ckpt.start_persistent_scenario(
            db, space_id="space-1", run_id="run-1", on_step=note)))
    else:
        print(json.dumps(ckpt.resume_persistent_scenario(
            db, space_id="space-1", run_id="run-1", decision=sys.argv[4],
            on_step=note)))
    """
)


@needs_saver
def test_true_process_restart_resume(enabled, tmp_path):
    """真重启：start 子进程退出后，resume 在另一个子进程里完成。"""
    db = str(tmp_path / "ck.db")
    ledger_path = tmp_path / "ledger.txt"
    env = dict(os.environ)
    env[ckpt.FLAG_ENV] = "1"
    start = subprocess.run(
        [sys.executable, "-c", _DRIVER, "start", db, str(ledger_path)],
        capture_output=True, text=True, env=env, timeout=120)
    assert start.returncode == 0, start.stderr
    paused = json.loads(start.stdout.strip().splitlines()[-1])
    assert paused["paused_steps"] == ["prepare"]
    assert ledger_path.read_text().splitlines() == ["prepare", "gate-enter"]

    resume = subprocess.run(
        [sys.executable, "-c", _DRIVER, "resume", db, str(ledger_path), "approved"],
        capture_output=True, text=True, env=env, timeout=120)
    assert resume.returncode == 0, resume.stderr
    resumed = json.loads(resume.stdout.strip().splitlines()[-1])
    assert resumed["final_steps"] == ["prepare", "gate:approved", "execute"]
    lines = ledger_path.read_text().splitlines()
    assert lines.count("prepare") == 1  # 重启不重跑已完成节点
    assert lines.count("execute") == 1
