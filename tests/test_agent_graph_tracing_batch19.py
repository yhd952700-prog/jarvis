"""Batch 19 guard: langgraph + langfuse graph/tracing division.

langgraph 1.3.6 (MIT, wheel licenses/LICENSE verbatim,
Copyright (c) 2024 LangChain, Inc.) whole official set
proven in Actions POC, but B-15 shadow stays deleted, src/
zero langgraph imports, Jarvis agent loop stays runtime
authority (pinned preset, switch NOT_VERIFIED pending
QG/Hughes ruling); langfuse SDK 5.4.0 (MIT, Copyright
(c) 2022 Finto Technologies, server/ee never taken) is
the LLM observability SDK authority, OTel sole tracing
authority. Entries langgraph-check (added this batch) /
langfuse-check stay status-only. Zero deletion honest.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_langgraph_single_exit_entry_and_no_src_import():
    src = (ROOT / "src/common/langgraph_status.py").read_text(
        encoding="utf-8")
    assert 'PINNED_VERSION = "1.3.6"' in src
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"langgraph-check": _run_langgraph_check' in gw
    assert '"langgraph-check": (' in gw
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "langgraph"\nversion = "1.3.6"' in lock
    # B-15 ruling intact: no langgraph import anywhere in src/
    hits = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"^\s*(import langgraph\b|from langgraph\b)",
                     text, re.M):
            hits.append(str(path.relative_to(ROOT)))
    assert hits == [], hits
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"langgraph' not in pyproject


def test_langfuse_single_exit_entry_and_declaration():
    src = (ROOT / "src/common/langfuse_status.py").read_text(
        encoding="utf-8")
    assert "def langfuse_status" in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"langfuse-check": _run_langfuse_check' in gw
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert '"langfuse>=5.4.0"' in pyproject
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    assert 'name = "langfuse"\nversion = "5.4.0"' in lock


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/agent_graph_tracing_poc.py").read_text(
        encoding="utf-8")
    assert "langgraph_status" in poc
    assert "langfuse_status" in poc
    assert "StateGraph" in poc
    assert "InMemorySaver" in poc
    assert "interrupt" in poc
    assert "Command(resume=True)" in poc
    assert "add_conditional_edges" in poc
    assert "start_as_current_observation" in poc
    assert "score_current_trace" in poc
    assert "LangChain, Inc." in poc
    assert "Finto Technologies" in poc
    req = (ROOT / "packaging/ci-agent-graph-tracing-"
           "poc-requirements.txt").read_text(encoding="utf-8")
    assert "langgraph==1.3.6" in req
    assert "langfuse==5.4.0" in req
    assert "--hash=sha256:" in req
    wf = (ROOT / ".github/workflows/tools-verify.yml"
          ).read_text(encoding="utf-8")
    assert "agent_graph_tracing_poc.py" in wf
    assert "test_agent_graph_tracing_batch19.py" in wf
    assert "ci-agent-graph-tracing-poc-requirements.txt" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "langgraph" in class1
    assert "langfuse" in class1
    assert "批次19" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "LangChain, Inc." in notice
    assert "Finto Technologies" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert registry.count("batch 19") >= 2
    scheduler = (ROOT / "scripts/autonomous_scheduler.py"
                 ).read_text(encoding="utf-8")
    assert "winner batch 20" in scheduler
    assert "temporal + faststream" in scheduler
