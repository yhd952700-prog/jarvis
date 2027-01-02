"""Batch 25 POC: opik + whisper-cpp eval/STT-fallback faces.

Division ruling (no second authority on either face):
Opik 2.5.16 (Apache-2.0, Copyright (c) Comet ML, Inc,
wheel LICENSE verbatim; hash-pinned closure in
packaging/ci-eval-stt-poc-requirements.txt) is the shipped
sole LLM-evaluation authority for local heuristic metrics
only (src/evaluation/llm_eval.py) -- proven whole here with
the official Equals/Contains/LevenshteinRatio/IsJson/
RegexMatch metrics, track=False and tracking/analytics/
Sentry hard-disabled before import; no Opik server, no
tracing (OpenTelemetry stays sole tracing authority).
whisper.cpp (MIT, Copyright (c) 2023-2026 The ggml authors,
upstream LICENSE verbatim) via pywhispercpp 1.5.3 (MIT,
Copyright (c) 2023 Abdeladim Sadiki, wheel LICENSE
verbatim, voice extra exact pin) is proven whole here --
pinned ggml-tiny.en.bin model (sha256 921e4cf8... in
tools-verify, CI-only download, weights not bundled)
transcribes the official whisper.cpp samples/jfk.wav
(sha256 59dfb9a4...) -- but stays the STT fallback only:
faster-whisper remains the sole shipped STT authority
(src/voice/stt.py), no second STT authority. The two faces
cross-check: the opik metrics score the whisper transcript
against the known JFK quote. Real user audio/data and the
dual-engine score_local path stay NOT_VERIFIED here.
Exit 0 only if both really run as asserted.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Hard-disable before any opik import (mirrors llm_eval.py).
os.environ["OPIK_TRACK_DISABLE"] = "true"
os.environ["OPIK_ANALYTICS_ENABLE"] = "false"
os.environ["OPIK_SENTRY_ENABLE"] = "false"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.opik_status import opik_status  # noqa: E402
from src.common.whisper_cpp_status import (  # noqa: E402
    whisper_cpp_status)

MODEL_SHA256 = ("921e4cf8686fdd993dcd081a5da5b6c365bfde1162"
                "e72b08d75ac75289920b1f")
SAMPLE_SHA256 = ("59dfb9a4acb36fe2a2affc14bacbee2920ff435cb"
                 "13cc314a08c13f66ba7860e")
EXPECTED = ("And so my fellow Americans ask not what your "
            "country can do for you ask what you can do "
            "for your country.")


def main() -> int:
    op = opik_status()
    assert op["provider"] == "opik"
    assert op["licence"] == "Apache-2.0"
    assert op["pinned_version"] == "2.5.16"
    assert op["installed"] is True, op
    assert op["sdk_version"] == "2.5.16", op

    wh = whisper_cpp_status()
    assert wh["provider"] == "whisper.cpp"
    assert wh["installed"] is True, wh
    assert wh["sdk_version"] == "1.5.3", wh

    llm_eval = (ROOT / "src/evaluation/llm_eval.py").read_text(
        encoding="utf-8")
    assert "唯一权威" in llm_eval
    assert 'os.environ["OPIK_TRACK_DISABLE"] = "true"' in llm_eval
    stt = (ROOT / "src/voice/stt.py").read_text(encoding="utf-8")
    assert "faster-whisper 首选，whisper.cpp 作后路" in stt

    # --- whisper.cpp whole official transcription ---
    model_path = os.environ.get("WHISPER_MODEL")
    sample_path = os.environ.get("WHISPER_SAMPLE")
    assert model_path and Path(model_path).is_file(), \
        "WHISPER_MODEL not found (tools-verify pins it)"
    assert sample_path and Path(sample_path).is_file(), \
        "WHISPER_SAMPLE not found (tools-verify pins it)"
    from pywhispercpp.model import Model

    model = Model(model_path, redirect_whispercpp_logs_to=None,
                  print_realtime=False, print_progress=False)
    print("system_info", model.system_info())
    segments = model.transcribe(sample_path)
    transcript = " ".join(s.text.strip() for s in segments)
    print("transcript", transcript)
    assert len(segments) >= 1
    assert segments[0].t0 == 0
    assert segments[-1].t1 > segments[0].t0

    # --- opik whole official local heuristic metrics ---
    from opik.evaluation.metrics import (
        Contains, Equals, IsJson, LevenshteinRatio, RegexMatch)

    assert Equals(track=False).score(
        output="hi", reference="hi").value == 1.0
    assert Equals(track=False).score(
        output="hi", reference="yo").value == 0.0
    assert Contains(track=False).score(
        output="hello world", reference="world").value == 1.0
    lev = LevenshteinRatio(track=False).score(
        output="kitten", reference="sitting").value
    assert abs(lev - 0.6153846153846154) < 1e-9, lev
    assert IsJson(track=False).score(
        output='{"a": 1}').value == 1.0
    assert IsJson(track=False).score(
        output="not json").value == 0.0
    assert RegexMatch(regex=r"\d+", track=False).score(
        output="abc123").value == 1.0

    # Cross-check: opik authority scores whisper transcript.
    contains = Contains(track=False).score(
        output=transcript,
        reference="ask not what your country").value
    ratio = LevenshteinRatio(track=False).score(
        output=transcript, reference=EXPECTED).value
    print(f"contains={contains} levenshtein={ratio}")
    assert contains == 1.0
    assert ratio > 0.9, ratio

    print("OPIK_WHISPER_POC opik=2.5.16 pywhispercpp=1.5.3 "
          f"segments={len(segments)} contains={contains} "
          f"levenshtein={ratio:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
