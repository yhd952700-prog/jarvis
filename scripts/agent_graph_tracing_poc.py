"""Batch 19 POC: langgraph + langfuse graph/tracing division.

Division ruling (no second authority on either face):
langgraph 1.3.6 (MIT, wheel licenses/LICENSE verbatim,
Copyright (c) 2024 LangChain, Inc.) whole official set
proven here -- StateGraph conditional edges, InMemorySaver
checkpoint, interrupt/resume, state history -- but the
B-15 shadow loop stays deleted, src/ keeps zero langgraph
imports and the Jarvis agent loop stays runtime authority;
langgraph is a pinned preset, switching needs QG/Hughes
ruling (NOT_VERIFIED). langfuse Python SDK 5.4.0 (MIT,
wheel licenses/LICENSE verbatim, Copyright (c) 2022 Finto Technologies; server and ee/ enterprise code never taken)
is the LLM observability SDK authority, single exit
src/common/langfuse_status.py, entry langfuse-check; OTel
stays sole tracing authority. This POC runs the graph,
then traces its result through the official Langfuse SDK
against a local capture stub (span/generation/score via
OTLP + scores REST, same official usage as batch 6) and
cross-checks the traced total against the graph total.
Exit 0 only if both really run and agree.
"""
from __future__ import annotations

import gzip
import json
import operator
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Annotated, TypedDict

# httpx (langfuse transport) chokes on bracketed IPv6 NO_PROXY
# entries; pin a clean loopback bypass before importing langfuse.
os.environ["NO_PROXY"] = "127.0.0.1,localhost"
os.environ["no_proxy"] = "127.0.0.1,localhost"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.langfuse_status import langfuse_status  # noqa: E402
from src.common.langgraph_status import langgraph_status  # noqa: E402


class State(TypedDict):
    total: int
    steps: Annotated[list, operator.add]
    approved: bool


def run_langgraph() -> int:
    from importlib.metadata import version

    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt

    status = langgraph_status()
    assert status["provider"] == "langgraph"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "1.3.6"
    assert status["bundled"] is False
    assert status["runs_graph"] is False
    assert status["approval_required"] is True
    assert version("langgraph") == "1.3.6"

    def add(state):
        return {"total": state["total"] + 2, "steps": ["add"]}

    def gate(state):
        answer = interrupt({"ask": "approve",
                            "total": state["total"]})
        return {"approved": bool(answer), "steps": ["gate"]}

    def route(state):
        return "finish" if state["approved"] else "reject"

    def finish(state):
        return {"total": state["total"] * 10,
                "steps": ["finish"]}

    def reject(state):
        return {"total": -1, "steps": ["reject"]}

    builder = StateGraph(State)
    builder.add_node("add", add)
    builder.add_node("gate", gate)
    builder.add_node("finish", finish)
    builder.add_node("reject", reject)
    builder.add_edge(START, "add")
    builder.add_edge("add", "gate")
    builder.add_conditional_edges(
        "gate", route, {"finish": "finish", "reject": "reject"})
    builder.add_edge("finish", END)
    builder.add_edge("reject", END)
    graph = builder.compile(checkpointer=InMemorySaver())

    config = {"configurable": {"thread_id": "batch19-poc"}}
    paused = graph.invoke(
        {"total": 3, "steps": [], "approved": False}, config)
    assert paused["total"] == 5, paused
    assert paused["__interrupt__"][0].value == {
        "ask": "approve", "total": 5}, paused
    snapshot = graph.get_state(config)
    assert snapshot.next == ("gate",), snapshot.next
    done = graph.invoke(Command(resume=True), config)
    assert done == {"total": 50,
                    "steps": ["add", "gate", "finish"],
                    "approved": True}, done
    history = [h.values for h in graph.get_state_history(config)]
    assert history[0]["total"] == 50, history
    assert any(h.get("total") == 5 for h in history), history

    bad = StateGraph(State)
    bad.add_node("x", add)
    try:
        bad.add_edge(START, "missing")
        bad.compile()
    except Exception:
        pass
    else:
        raise AssertionError("unknown node must raise")
    print("langgraph version=1.3.6 graph=add-gate-finish "
          "interrupt=approve:5 resume total=50 "
          "checkpoint=history bad=raised")
    print("PASS langgraph official graph usage "
          "(pinned preset, no second agent authority)")
    return done["total"]


def run_langfuse(total: int) -> None:
    from importlib.metadata import version

    assert version("langfuse") == "5.4.0"
    status = langfuse_status()
    assert status is not None and status["sdk_version"] == "5.4.0"
    assert status["sends_data"] is False
    assert status["ee"] is False

    hits = []

    class Capture(BaseHTTPRequestHandler):
        def _handle(self):
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            hits.append((self.command, self.path, body))
            out = b'{"id":"poc","success":true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        do_GET = do_POST = do_PUT = _handle

        def log_message(self, *args):
            pass

    stub = HTTPServer(("127.0.0.1", 0), Capture)
    port = stub.server_address[1]
    threading.Thread(target=stub.serve_forever,
                     daemon=True).start()
    from langfuse import Langfuse

    client = Langfuse(public_key="pk-lf-poc",
                      secret_key="sk-lf-poc",
                      host=f"http://127.0.0.1:{port}", flush_at=1)
    with client.start_as_current_observation(
            as_type="span", name="jarvis-batch19-graph-span"):
        with client.start_as_current_observation(
                as_type="generation",
                name="jarvis-batch19-generation",
                model="poc-model",
                input=[{"role": "user",
                        "content": "graph total"}]) as gen:
            gen.update(output=str(total),
                       usage_details={"input": 3, "output": 2})
        trace_id = client.get_current_trace_id()
        client.score_current_trace(name="graph_total",
                                   value=float(total))
    client.flush()
    client.shutdown()
    stub.shutdown()

    otlp = [h for h in hits
            if h[1].startswith("/api/public/otel/v1/traces")]
    scores = [h for h in hits
              if h[1].startswith("/api/public/scores")]
    assert otlp, f"no OTLP export: {[h[1] for h in hits]}"
    payload = b"".join(
        gzip.decompress(h[2]) if h[2][:2] == b"\x1f\x8b" else h[2]
        for h in otlp)
    assert b"jarvis-batch19-graph-span" in payload
    assert b"jarvis-batch19-generation" in payload
    assert scores, "no scores POST captured"
    score = json.loads(scores[0][2])[0]
    assert score["name"] == "graph_total", score
    assert score["value"] == float(total), score
    assert score["traceId"] == trace_id, (score, trace_id)
    print(f"langfuse version=5.4.0 OTLP x{len(otlp)} + scores "
          f"PASS graph_total={total} trace={trace_id}")
    print("PASS langfuse official SDK usage "
          "(LLM observability authority, server/ee never taken)")


def main() -> int:
    total = run_langgraph()
    run_langfuse(total)
    print("PASS agent graph/tracing division cross-check "
          f"langgraph total={total} == langfuse score")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
