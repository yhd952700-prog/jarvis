"""DBOS 持久续跑转正验收（2026-12-19 全球扩展第二批分片 B）。

证据四件，缺一不算转正：
1. 真杀进程（step2 内 os._exit(17)）后同 (space, run) 重启续跑，
   已完成 step1 不重跑（步骤日志只有一份）。
2. Space 跨界负测：空 space、分隔符注入、外部 workflow id 属他
   Space、id 与 (space, run) 不一致，一律 fail-closed 拒绝。
3. 幂等/重复执行负测：重复步名拒绝；已完成运行同 id 再跑不重复
   执行任何步骤。
4. 工作页恢复状态契约：disabled / not_started / completed 如实报，
   不编状态。试点壳与手写 checkpoint 已删（守卫断言文件不存在）。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from src.workflow.durable import (  # noqa: E402
    DurableSpaceError,
    DurableUnavailableError,
    assert_workflow_belongs,
    recovery_status,
    run_durable_steps,
    workflow_id_for,
)

HARNESS = """
import os, sys
sys.path.insert(0, os.environ["REPO_ROOT"])
from src.workflow.durable import run_durable_steps

db_dir, log_path, kill_at = sys.argv[1], sys.argv[2], sys.argv[3]
space_id, run_id = sys.argv[4], sys.argv[5]

def execute(name):
    if name == kill_at:
        print(f"HARD KILL inside {name}", flush=True)
        os._exit(17)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(name + "\\n")
    return name + "-done"

out = run_durable_steps(
    space_id=space_id, run_id=run_id,
    step_names=["step1", "step2", "step3"],
    execute_step=execute, db_dir=db_dir,
)
print("RESULT", out["result"], out["workflow_id"], flush=True)
"""


def _run_harness(tmp_path, *, kill_at="", space="space-a", run="run-1", enabled=True):
    harness = tmp_path / "harness.py"
    harness.write_text(HARNESS, encoding="utf-8")
    env = os.environ.copy()
    env["REPO_ROOT"] = str(REPO_ROOT)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO_ROOT)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])
    )
    env.pop("JARVIS_DBOS_DURABLE", None)
    if enabled:
        env["JARVIS_DBOS_DURABLE"] = "1"
    return subprocess.run(
        [sys.executable, str(harness), str(tmp_path / "db"),
         str(tmp_path / "steps.log"), kill_at, space, run],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=180,
    )


def _steps(tmp_path):
    log = tmp_path / "steps.log"
    return log.read_text(encoding="utf-8").splitlines() if log.exists() else []


# ── Space 跨界负测（不依赖 dbos extra）──────────────────────────────

def test_workflow_id_is_space_bound():
    assert workflow_id_for("space-a", "run-1") == "jarvis-wf-v1:space-a:run-1"
    assert workflow_id_for("space-b", "run-1") != workflow_id_for("space-a", "run-1")


@pytest.mark.parametrize("space,run", [
    ("", "run-1"), ("space-a", ""), ("space:a", "run-1"),
    ("space/a", "run-1"), ("../space-a", "run-1"), ("space-a", "run:1"),
    (" space-a", "run-1"), ("space-a", "run 1"),
])
def test_empty_or_injected_identity_rejected(space, run):
    with pytest.raises(DurableSpaceError):
        workflow_id_for(space, run)


def test_cross_space_workflow_id_rejected():
    foreign = workflow_id_for("space-b", "run-1")
    with pytest.raises(DurableSpaceError):
        assert_workflow_belongs(foreign, "space-a")
    with pytest.raises(DurableSpaceError):
        recovery_status(space_id="space-a", run_id="run-1",
                        db_dir="/nonexistent", workflow_id=foreign)
    # id 属本 Space 但 run 不一致同样拒绝
    other_run = workflow_id_for("space-a", "run-2")
    with pytest.raises(DurableSpaceError):
        recovery_status(space_id="space-a", run_id="run-1",
                        db_dir="/nonexistent", workflow_id=other_run)


def test_disabled_by_default_fail_closed(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_DBOS_DURABLE", raising=False)
    with pytest.raises(DurableUnavailableError):
        run_durable_steps(space_id="space-a", run_id="run-1",
                          step_names=["step1"], execute_step=lambda n: n,
                          db_dir=str(tmp_path / "db"))
    assert not (tmp_path / "db").exists()
    status = recovery_status(space_id="space-a", run_id="run-1",
                             db_dir=str(tmp_path / "db"))
    assert status["state"] == "disabled"
    assert status["durable_enabled"] is False


def test_duplicate_step_names_rejected(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    with pytest.raises(ValueError):
        run_durable_steps(space_id="space-a", run_id="run-1",
                          step_names=["step1", "step1"],
                          execute_step=lambda n: n, db_dir=str(tmp_path / "db"))


def test_pilot_shell_and_handwritten_checkpoint_deleted():
    assert not (REPO_ROOT / "src/resilience/dbos_pilot.py").exists()
    assert not (REPO_ROOT / "src/workflow/checkpoint.py").exists()
    assert (REPO_ROOT / "src/workflow/durable.py").exists()


def test_dbos_is_pinned_optional_extra_not_runtime():
    import tomllib

    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    deps = [d.lower() for d in data["project"]["dependencies"]]
    assert not any(d.startswith("dbos") for d in deps)
    extras = data["project"].get("optional-dependencies", {})
    assert extras.get("dbos") == ["dbos==3.9.0"]


# ── 真杀进程重启续跑 + 幂等（需 dbos extra）────────────────────────

def test_hard_kill_restart_resumes_without_rerunning_completed(tmp_path, monkeypatch):
    pytest.importorskip("dbos", reason='需可选 extra：pip install -e ".[dbos]"')
    first = _run_harness(tmp_path, kill_at="step2")
    assert first.returncode != 0, first.stdout + first.stderr
    assert "HARD KILL inside step2" in first.stdout
    assert _steps(tmp_path) == ["step1"]

    second = _run_harness(tmp_path)
    assert second.returncode == 0, second.stderr
    assert "RESULT workflow-complete jarvis-wf-v1:space-a:run-1" in second.stdout
    assert _steps(tmp_path) == ["step1", "step2", "step3"]

    # 幂等负测：已完成运行同 id 再跑，任何步骤都不重复执行
    third = _run_harness(tmp_path)
    assert third.returncode == 0, third.stderr
    assert _steps(tmp_path) == ["step1", "step2", "step3"]

    # 工作页状态契约：completed 如实报；他 Space 同 run 是另一身份
    monkeypatch.setenv("JARVIS_DBOS_DURABLE", "1")
    status = recovery_status(space_id="space-a", run_id="run-1",
                             db_dir=str(tmp_path / "db"))
    assert status["state"] == "completed", status
    foreign = recovery_status(space_id="space-b", run_id="run-1",
                              db_dir=str(tmp_path / "db"))
    assert foreign["workflow_id"] == "jarvis-wf-v1:space-b:run-1"
    assert foreign["state"] in {"not_started", "unknown"}
