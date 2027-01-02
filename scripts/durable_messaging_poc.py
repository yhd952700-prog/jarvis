"""Batch 20 POC: temporal + faststream durable/messaging division.

Division ruling (no second authority on either face):
temporalio 1.38.0 (MIT, upstream LICENSE verbatim,
Copyright (c) 2022 Temporal Technologies Inc. All rights
reserved.) whole official set proven here -- time-skipping
WorkflowEnvironment, Worker, activity execution, signal,
query, durable timer -- but DBOS stays the sole durable
checkpoint face (src/workflow/durable.py, face 8 delivered)
and engine/store stay workflow authority; Temporal needs a
resident server cluster, so it is a pinned preset only,
src/ keeps zero temporalio imports, switching needs a
QG/Hughes ruling (NOT_VERIFIED). faststream 0.7.9
(Apache-2.0, upstream LICENSE verbatim; fast-depends 3.1.0
MIT) is the typed message-framework / AsyncAPI authority,
single exit src/common/faststream_spec.py, entry
faststream-spec-check; nats-py/pika/kafka-python stay the
per-protocol client authorities and LocalScheduler +
SQLite outbox stay the messaging truth. This POC runs the
Temporal workflow, then publishes its total through the
official FastStream in-memory test broker with a typed
pydantic message, generates the AsyncAPI spec through the
single exit, and cross-checks both totals. Exit 0 only if
both really run and agree.
"""
from __future__ import annotations

import asyncio

try:
    from temporalio import activity, workflow
except ImportError:  # local guard runs without the POC deps
    activity = workflow = None  # type: ignore[assignment]

if workflow is not None:
    # Sandbox re-imports this module: non-workflow imports and
    # Path.resolve must pass through (run 53253363179).
    with workflow.unsafe.imports_passed_through():
        import sys

        # String ops only: Path.resolve is sandbox-restricted
        # even inside imports_passed_through (run 53254865210).
        ROOT = __file__.rsplit("/", 2)[0] or "."
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)

        from src.common.faststream_spec import (  # noqa: E402
            faststream_spec_check,
        )
        from src.common.temporal_status import temporal_status  # noqa: E402
else:
    import sys
    from pathlib import Path

    ROOT = Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(ROOT))

    from src.common.faststream_spec import faststream_spec_check  # noqa: E402
    from src.common.temporal_status import temporal_status  # noqa: E402

if workflow is not None:
    # temporalio rejects local classes: activity/workflow
    # definitions must live at module level (run 53251593634).
    @activity.defn
    async def add_ten(value: int) -> int:
        return value + 10

    @workflow.defn
    class Batch20Workflow:
        def __init__(self) -> None:
            self.approved = False
            self.stage = "started"

        @workflow.run
        async def run(self, value: int) -> int:
            with workflow.unsafe.imports_passed_through():
                from datetime import timedelta as _td
            total = await workflow.execute_activity(
                add_ten, value,
                start_to_close_timeout=_td(seconds=10))
            self.stage = "waiting-approval"
            await workflow.wait_condition(
                lambda: self.approved,
                timeout=_td(hours=1))
            await workflow.sleep(_td(days=1))
            self.stage = "done"
            return total * 10

        @workflow.signal
        def approve(self) -> None:
            self.approved = True

        @workflow.query
        def stage_query(self) -> str:
            return self.stage


async def run_temporal() -> int:
    from importlib.metadata import version

    from temporalio.testing import WorkflowEnvironment
    from temporalio.worker import Worker

    status = temporal_status()
    assert status["provider"] == "temporal"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "1.38.0"
    assert status["bundled"] is False
    assert status["runs_workflow"] is False
    assert status["approval_required"] is True
    assert version("temporalio") == "1.38.0"

    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(env.client, task_queue="batch20-poc",
                          workflows=[Batch20Workflow],
                          activities=[add_ten]):
            handle = await env.client.start_workflow(
                Batch20Workflow.run, -5,
                id="batch20-poc-workflow",
                task_queue="batch20-poc")
            for _ in range(50):
                if await handle.query(
                        Batch20Workflow.stage_query) == \
                        "waiting-approval":
                    break
                await asyncio.sleep(0.1)
            else:
                raise AssertionError("workflow never waited")
            await handle.signal(Batch20Workflow.approve)
            total = await handle.result()
    assert total == 50, total
    print("temporalio version=1.38.0 workflow=activity+signal+"
          "query+timer-skip total=50")
    print("PASS temporal official workflow usage "
          "(pinned preset, DBOS stays durable authority)")
    return total


async def run_faststream(total: int) -> None:
    from importlib.metadata import version

    from pydantic import BaseModel, ValidationError

    from faststream import FastStream
    from faststream.nats import NatsBroker, TestNatsBroker

    assert version("faststream") == "0.7.9"
    assert version("fast-depends") == "3.1.0"

    class TotalMessage(BaseModel):
        total: int
        source: str

    received = []
    broker = NatsBroker("nats://localhost:4222")

    @broker.subscriber("jarvis.batch20.total")
    async def on_total(msg: TotalMessage) -> TotalMessage:
        received.append(msg)
        return msg

    spec = FastStream(broker).schema.to_specification()
    assert spec.asyncapi.startswith(("2.", "3.")), spec.asyncapi
    assert len(spec.channels) >= 1, spec.channels

    async with TestNatsBroker(broker) as br:
        await br.publish(
            {"total": total, "source": "temporal"},
            subject="jarvis.batch20.total")
        try:
            await br.publish(
                {"total": "not-a-number", "source": "bad"},
                subject="jarvis.batch20.total")
        except ValidationError:
            pass
        else:
            raise AssertionError("bad typed message must raise")
        # mock only exists under the test broker (run 53256487080)
        assert on_total.mock.call_count == 2  # good+bad publish recorded
    assert len(received) == 1, received
    assert received[0].total == total, received
    assert received[0].source == "temporal", received

    out = faststream_spec_check(
        "jarvis.batch20.total,jarvis.batch20.done")
    assert out is not None and out["subject_count"] == 2, out
    assert out["channel_count"] >= 2, out
    print(f"faststream version=0.7.9 asyncapi={spec.asyncapi} "
          f"typed publish/subscribe total={total} "
          "bad=ValidationError")
    print("PASS faststream official typed messaging usage "
          "(AsyncAPI authority, clients stay per-protocol)")


async def main_async() -> int:
    total = await run_temporal()
    await run_faststream(total)
    print("PASS durable/messaging division cross-check "
          f"temporal total={total} == faststream message")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main_async()))
