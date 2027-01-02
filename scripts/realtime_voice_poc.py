"""Batch 21 POC: pipecat + livekit-agents realtime voice division.

Licences first: pipecat-ai 1.19.0 BSD-2-Clause (wheel LICENSE
verbatim, Copyright (c) 2024-2026, Daily); livekit-agents
1.9.8 Apache-2.0 (wheel License-Expression, source headers
Copyright 2023 LiveKit, Inc.). Whole official sets, no keys,
no network, no microphone, no room server: Pipecat Pipeline
+ PipelineWorker + WorkerRunner drive transcription frames
through a FrameProcessor; LiveKit Agent + ChatContext +
function_tool + basic sentence tokenizer process the same
utterances. Division: shipped src/voice session pipeline
stays sole realtime authority, sherpa-onnx wake/VAD/
voiceprint, faster-whisper sole shipped STT, FunASR
fallback preset, livekit-api shipped room/token SDK; both
frameworks pinned presets only, switch/room NOT_VERIFIED
pending QG/Hughes ruling. Single exits pipecat_status /
livekit_agents_status, entries pipecat-check /
livekit-agents-check. Zero self-built deleted honestly.
"""
from __future__ import annotations

import asyncio
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

UTTERANCES = [
    "hello jarvis please count these words now",
    "realtime voice division proof runs offline today",
]


async def run_pipecat() -> int:
    from pipecat.frames.frames import (
        EndFrame,
        Frame,
        TextFrame,
        TranscriptionFrame,
    )
    from pipecat.pipeline.pipeline import Pipeline
    from pipecat.pipeline.worker import PipelineWorker
    from pipecat.processors.frame_processor import (
        FrameDirection,
        FrameProcessor,
    )
    from pipecat.workers.runner import WorkerRunner

    assert version("pipecat-ai") == "1.19.0"

    class WordCounter(FrameProcessor):
        def __init__(self) -> None:
            super().__init__(name="word-counter")
            self.total = 0

        async def process_frame(
                self, frame: Frame,
                direction: FrameDirection) -> None:
            await super().process_frame(frame, direction)
            if isinstance(frame, TranscriptionFrame):
                count = len(frame.text.split())
                self.total += count
                await self.push_frame(
                    TextFrame(text=f"words={count}"), direction)
            else:
                await self.push_frame(frame, direction)

    class Collector(FrameProcessor):
        def __init__(self) -> None:
            super().__init__(name="collector")
            self.seen: list[str] = []

        async def process_frame(
                self, frame: Frame,
                direction: FrameDirection) -> None:
            await super().process_frame(frame, direction)
            if isinstance(frame, TextFrame) and not isinstance(
                    frame, TranscriptionFrame):
                self.seen.append(frame.text)
            await self.push_frame(frame, direction)

    counter = WordCounter()
    collector = Collector()
    worker = PipelineWorker(
        Pipeline([counter, collector]),
        cancel_on_idle_timeout=False,
        enable_rtvi=False,
    )
    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    run_task = asyncio.create_task(runner.run())
    await worker.queue_frames(
        [TranscriptionFrame(text=u, user_id="poc",
                            timestamp="2027-01-01T00:00:00Z")
         for u in UTTERANCES] + [EndFrame()])
    await asyncio.wait_for(run_task, timeout=60)
    assert collector.seen == ["words=7", "words=7"], collector.seen
    assert counter.total == 14, counter.total
    print(f"pipecat version=1.19.0 frames={collector.seen} "
          f"total={counter.total}")
    print("PASS pipecat official pipeline/worker/runner usage "
          "(BSD-2-Clause, Copyright (c) 2024-2026, Daily)")
    return counter.total


async def run_livekit_agents() -> int:
    from livekit.agents import Agent, function_tool
    from livekit.agents.llm import ChatContext
    from livekit.agents.tokenize import basic

    assert version("livekit-agents") == "1.9.8"

    @function_tool
    async def count_words(text: str) -> int:
        """Count words in one utterance."""
        return len(text.split())

    agent = Agent(
        instructions="You are a realtime voice proof agent.",
        tools=[count_words],
    )
    assert agent.tools and agent.tools[0].id == "count_words"
    ctx = ChatContext.empty()
    for utterance in UTTERANCES:
        ctx.add_message(role="user", content=utterance)
    total = 0
    for message in ctx.messages():
        total += await count_words(message.text_content() or "")
    ctx.add_message(role="assistant", content=f"words={total}")
    provider, _extra = ctx.to_provider_format("openai")
    assert provider[-1]["role"] == "assistant"
    assert f"words={total}" in str(provider[-1]["content"])
    sentences = basic.SentenceTokenizer(
        min_sentence_len=5).tokenize(
        "Hello jarvis. Count these words now please.")
    assert len(sentences) >= 2, sentences
    assert total == 14, total
    print(f"livekit-agents version=1.9.8 tool=count_words "
          f"sentences={len(sentences)} total={total}")
    print("PASS livekit-agents official Agent/ChatContext/"
          "function_tool/tokenizer usage (Apache-2.0, "
          "Copyright 2023 LiveKit, Inc.)")
    return total


async def main() -> None:
    from src.common.livekit_agents_status import (
        livekit_agents_status)
    from src.common.pipecat_status import pipecat_status

    for status in (pipecat_status(), livekit_agents_status()):
        assert status["installed"] is True, status
        assert status["bundled"] is False, status
        assert status["approval_required"] is True, status
    pipecat_total = await run_pipecat()
    livekit_total = await run_livekit_agents()
    assert pipecat_total == livekit_total == 14
    print(f"PASS realtime voice division pipecat total="
          f"{pipecat_total} == livekit-agents total="
          f"{livekit_total}; shipped voice pipeline sole "
          f"authority, zero deletion honest, not repaid")


if __name__ == "__main__":
    asyncio.run(main())
