"""Batch 13 POC: altair + cdp-use whole official sets.

Division ruling (no second authority on either face):
altair 6.4.0 (BSD-3-Clause) is the declarative Vega-Lite
chart-SPEC authority only -- ECharts stays the tool-chart SSR
renderer (face 6), uPlot stays the settings usage island,
chart.js lost face 6 and is not installed.  cdp-use 1.4.5
(MIT) is the offline CDP protocol-knowledge authority only --
Playwright stays the sole browser engine, chrome-devtools-mcp
the MCP preset (face 4), the full browser-use stealth stack
is not taken.  The product single exits never connect to a
browser; this POC additionally drives the official CDPClient
whole (send/register/event) against a local websocket stub
speaking the CDP wire format.  The stub is wire-format
evidence only: a real Chrome DevTools endpoint stays
NOT_VERIFIED until the owner approves a live browser run.
Exit 0 only if both official packages really run as asserted.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.cdp_protocol import check_cdp_method  # noqa: E402
from src.common.chart_spec import chart_spec  # noqa: E402

ROWS = [{"month": "Jan", "sales": 10},
        {"month": "Feb", "sales": 25},
        {"month": "Mar", "sales": 18}]


def run_altair() -> bool:
    import altair as alt

    assert alt.__version__ == "6.4.0", alt.__version__
    # Product path: the identical single exit chart-spec runs.
    marks = {}
    for mark in ("bar", "line", "point", "area"):
        out = chart_spec(ROWS, "month", "sales", mark)
        assert out is not None and out["provider"] == "altair"
        assert out["spec"]["mark"]["type"] == mark
        assert out["spec"]["data"]["values"] == ROWS
        marks[mark] = len(json.dumps(out["spec"]))
    assert chart_spec([], "month", "sales") is None
    # Whole official usage beyond the exit: layered chart with
    # filter transform, properties, validated to_dict/to_json.
    base = alt.Chart(alt.Data(values=ROWS)).encode(
        x="month:N", y="sales:Q")
    layered = alt.layer(
        base.mark_bar(),
        base.mark_line(point=True),
    ).transform_filter(alt.datum.sales > 0).properties(
        title="batch13", width=320, height=200)
    spec = layered.to_dict()
    assert len(spec["layer"]) == 2, spec.keys()
    assert spec["transform"][0]["filter"] == "(datum.sales > 0)"
    assert "vega-lite" in spec["$schema"]
    assert json.loads(layered.to_json())["title"] == "batch13"
    print(f"altair version={alt.__version__} marks={marks} "
          f"layered_bytes={len(json.dumps(spec))}")
    print("PASS altair official spec + layered/transform usage")
    return True


async def _cdp_stub(websocket, received):
    async for raw in websocket:
        data = json.loads(raw)
        received.append(data)
        method = data.get("method")
        if method == "Browser.getVersion":
            result = {"protocolVersion": "1.3",
                      "product": "Chrome/batch13-stub",
                      "revision": "stub", "userAgent": "stub",
                      "jsVersion": "stub"}
        elif method == "Page.navigate":
            await websocket.send(json.dumps({
                "method": "Page.loadEventFired",
                "params": {"timestamp": 123.5}}))
            result = {"frameId": "F1", "loaderId": "L1"}
        else:
            result = {}
        await websocket.send(json.dumps(
            {"id": data["id"], "result": result}))


async def run_cdp() -> bool:
    from websockets.asyncio.server import serve

    from cdp_use import CDPClient

    # Product path: offline single exit, never connects.
    known = check_cdp_method("Page.navigate")
    assert known and known["known"] is True
    assert "url" in known["params"]
    assert known["connects_to_browser"] is False
    assert check_cdp_method("Page.nope") is None
    assert check_cdp_method("Nope.navigate") is None

    received: list = []
    events: list = []

    async def handler(websocket):
        await _cdp_stub(websocket, received)

    async with serve(handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        async with CDPClient(f"ws://127.0.0.1:{port}") as client:
            client.register.Page.loadEventFired(
                lambda params, session_id: events.append(params))
            version = await asyncio.wait_for(
                client.send.Browser.getVersion(), timeout=10)
            nav = await asyncio.wait_for(
                client.send.Page.navigate(
                    params={"url": "about:blank"}), timeout=10)
            for _ in range(50):
                if events:
                    break
                await asyncio.sleep(0.05)
    methods = [m["method"] for m in received]
    assert methods == ["Browser.getVersion", "Page.navigate"], methods
    assert received[1]["params"] == {"url": "about:blank"}
    assert version["product"] == "Chrome/batch13-stub"
    assert nav["frameId"] == "F1"
    assert events == [{"timestamp": 123.5}], events
    print(f"cdp-use methods={methods} events={len(events)} "
          f"product={version['product']}")
    print("PASS cdp-use official CDPClient send/register/event "
          "wire format (real Chrome NOT_VERIFIED)")
    return True


def main() -> int:
    ok = run_altair()
    ok = asyncio.run(run_cdp()) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
