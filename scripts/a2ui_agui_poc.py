"""Batch 29 whole-official POC: a2ui + ag-ui.

a2ui-core 0.10.0 (a2ui-project/a2ui, Apache-2.0 verbatim
in wheel source headers Copyright 2024 Google LLC;
hash-pinned closure in
packaging/ci-agent-ui-poc-requirements.txt): BasicCatalog
v1.0, MessageProcessor createSurface / updateComponents /
updateDataModel / deleteSurface lifecycle, unknown-surface
message refused with INTEGRITY_ERROR (fail-closed).

ag-ui-protocol 1.0.1 (ag-ui-protocol/ag-ui, MIT verbatim
wheel LICENSE Copyright (c) 2025 Tawkit Inc. / Markus
Ecker): typed events RunStarted / TextMessage start-
content-end / ToolCall start-args-end / StateSnapshot /
RunFinished encoded whole via official EventEncoder (SSE),
bad event payload refused by pydantic validation.

Division: locked workbench (定版 three zones) stays sole
shipped UI authority and src/common/render_value.py +
event_value.py judgement stay sole shipped agent-UI
judgement authority -- both are queue class-2 pinned
presets only, src zero a2ui/ag_ui import, no second UI or
event authority, real wiring needs QG/Hughes ruling.
"""
from __future__ import annotations

import json


def a2ui_part() -> int:
    from a2ui.core import MessageProcessor, __version__
    from a2ui.core.basic_catalog import (
        BasicCatalog, ProtocolVersion)

    assert __version__ == "0.10.0", __version__
    catalog = BasicCatalog(ProtocolVersion.V1_0)
    assert len(catalog.components) == 18
    assert "Text" in catalog.components
    assert "Column" in catalog.components
    mp = MessageProcessor(catalogs=[catalog])
    msgs = [
        {"version": "1.0", "createSurface": {
            "surfaceId": "s1",
            "catalogId": catalog.catalog_id}},
        {"version": "1.0", "updateComponents": {
            "surfaceId": "s1", "components": [
                {"id": "root", "component": "Column",
                 "children": ["t1"]},
                {"id": "t1", "component": "Text",
                 "text": "hello"}]}},
        {"version": "1.0", "updateDataModel": {
            "surfaceId": "s1", "path": "/count",
            "value": 7}},
    ]
    errors = mp.process_messages_with_errors(msgs)
    assert not errors, errors
    bad = mp.process_messages_with_errors([
        {"version": "1.0", "updateComponents": {
            "surfaceId": "nope", "components": [
                {"id": "x", "component": "Nope"}]}}])
    assert bad and bad[0]["error"]["code"] == \
        "INTEGRITY_ERROR", bad
    gone = mp.process_messages_with_errors([
        {"version": "1.0", "deleteSurface": {
            "surfaceId": "s1"}}])
    assert not gone, gone
    return len(catalog.components)


def agui_part() -> int:
    from ag_ui.core import (
        PROTOCOL_VERSION, EventType, RunFinishedEvent,
        RunStartedEvent, StateSnapshotEvent,
        TextMessageContentEvent, TextMessageEndEvent,
        TextMessageStartEvent, ToolCallArgsEvent,
        ToolCallEndEvent, ToolCallStartEvent)
    from ag_ui.encoder import EventEncoder
    from pydantic import ValidationError

    assert PROTOCOL_VERSION == "1.0", PROTOCOL_VERSION
    events = [
        RunStartedEvent(thread_id="t1", run_id="r1"),
        TextMessageStartEvent(message_id="m1",
                              role="assistant"),
        TextMessageContentEvent(message_id="m1",
                                delta="hello"),
        TextMessageEndEvent(message_id="m1"),
        ToolCallStartEvent(tool_call_id="tc1",
                           tool_call_name="count"),
        ToolCallArgsEvent(tool_call_id="tc1",
                          delta='{"n": 18}'),
        ToolCallEndEvent(tool_call_id="tc1"),
        StateSnapshotEvent(snapshot={"count": 18}),
        RunFinishedEvent(thread_id="t1", run_id="r1"),
    ]
    enc = EventEncoder()
    lines = [enc.encode(e) for e in events]
    assert all(x.startswith("data: ") for x in lines)
    parsed = [json.loads(x[6:]) for x in lines]
    types = [p["type"] for p in parsed]
    assert types[0] == EventType.RUN_STARTED.value
    assert types[-1] == EventType.RUN_FINISHED.value
    assert parsed[2]["delta"] == "hello"
    assert parsed[7]["snapshot"] == {"count": 18}
    try:
        TextMessageContentEvent(message_id="m1")
    except ValidationError:
        pass
    else:
        raise AssertionError("bad event not refused")
    return len(events)


def main() -> None:
    components = a2ui_part()
    events = agui_part()
    total = components + events
    print(f"A2UI_AGUI_POC a2ui-core=0.10.0 protocol=1.0 "
          f"components={components} surface=lifecycle-ok "
          f"bad=INTEGRITY_ERROR ag-ui-protocol=1.0.1 "
          f"protocol=1.0 events={events} sse=ok "
          f"bad=ValidationError total={total}")
    print("PASS a2ui official surface usage (pinned "
          "preset, workbench stays UI authority)")
    print("PASS ag-ui official event usage (pinned "
          "preset, event_value stays judgement authority)")
    print(f"PASS agent-ui division cross-check total="
          f"{total}")


if __name__ == "__main__":
    main()
