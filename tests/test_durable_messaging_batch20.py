"""Batch 20 guard: temporal + faststream durable/messaging division.

temporalio 1.38.0 (MIT, Copyright (c) 2022 Temporal
Technologies Inc.) whole official set proven in Actions
POC, but DBOS stays sole durable checkpoint face and
engine/store stay workflow authority (pinned preset,
switch NOT_VERIFIED pending QG/Hughes ruling); faststream
0.7.9 (Apache-2.0) is the typed message-framework /
AsyncAPI authority, per-protocol clients and LocalScheduler
+ SQLite outbox stay messaging truth. Entries
temporal-check (added this batch) / faststream-spec-check
stay status/spec-only. Zero deletion honest.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_temporal_single_exit_entry_and_no_src_import():
    src = (ROOT / "src/common/temporal_status.py").read_text(
        encoding="utf-8")
    assert 'PINNED_VERSION = "1.38.0"' in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"temporal-check": _run_temporal_check' in gw
    assert '"temporal-check": (' in gw
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^\s*(import temporalio\b|"
                     r"from temporalio\b)", text, re.M):
            hits.append(str(path.relative_to(ROOT)))
    assert hits == [], hits
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"temporalio' not in pyproject


def test_faststream_single_exit_entry_and_declaration():
    src = (ROOT / "src/common/faststream_spec.py").read_text(
        encoding="utf-8")
    assert "def faststream_spec_check" in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"faststream-spec-check": _run_faststream_spec_check' in gw
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"faststream>=0.7.9"' in pyproject
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "faststream"\nversion = "0.7.9"' in lock


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/durable_messaging_poc.py").read_text(
        encoding="utf-8")
    assert "temporal_status" in poc
    assert "faststream_spec_check" in poc
    assert "WorkflowEnvironment.start_time_skipping" in poc
    assert "execute_activity" in poc
    assert "wait_condition" in poc
    assert "TestNatsBroker" in poc
    assert "ValidationError" in poc
    assert "Temporal Technologies Inc." in poc
    req = (ROOT / "packaging/ci-durable-messaging-"
           "poc-requirements.txt").read_text(encoding="utf-8")
    assert "temporalio==1.38.0" in req
    assert "faststream==0.7.9" in req
    assert "--hash=sha256:" in req
    wf = (ROOT / ".github/workflows/tools-verify.yml"
          ).read_text(encoding="utf-8")
    assert "durable_messaging_poc.py" in wf
    assert "test_durable_messaging_batch20.py" in wf
    assert "ci-durable-messaging-poc-requirements.txt" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "temporal" in class1
    assert "faststream" in class1
    assert "批次20" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Temporal Technologies Inc." in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert registry.count("batch 20") >= 2
    scheduler = (ROOT / "scripts/autonomous_scheduler.py"
                 ).read_text(encoding="utf-8")
    assert "winner batch 21" in scheduler
    assert "pipecat + livekit-agents" in scheduler
