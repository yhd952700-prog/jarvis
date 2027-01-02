"""whisper.cpp status single exit (Hughes 2026-12-30 batch 6).

whisper.cpp (MIT, Copyright (c) 2023-2026 The ggml authors,
upstream LICENSE verbatim) via pywhispercpp 1.5.3 (MIT,
Copyright (c) 2023 Abdeladim Sadiki, wheel LICENSE verbatim)
is declared in the voice extra as the STT fallback behind
faster-whisper (the sole STT authority in src/voice/stt.py);
model weights are not bundled. SBOM winner batch 25 proved
the whole official set in Actions (pinned ggml-tiny.en model
+ official jfk.wav sample transcribed, transcript scored by
the opik local metrics authority) -- fallback only, no
second STT authority.
This probe never imports pywhispercpp (native ggml extension);
presence via find_spec, version via package metadata, and the
whisper-cli/whisper-cpp binary fallback via shutil.which only.
"""
from __future__ import annotations

import importlib.util
import shutil
import sys


def whisper_cpp_status() -> dict:
    if "pywhispercpp" in sys.modules:
        installed = sys.modules["pywhispercpp"] is not None
    else:
        try:
            installed = (
                importlib.util.find_spec("pywhispercpp") is not None)
        except Exception:
            installed = False
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("pywhispercpp")
        except Exception:
            ver = None
    binary = None
    for name in ("whisper-cli", "whisper-cpp"):
        binary = shutil.which(name)
        if binary:
            break
    return {
        "provider": "whisper.cpp",
        "installed": installed,
        "sdk_version": ver,
        "binary_present": binary is not None,
        "note": "STT fallback behind faster-whisper (sole STT "
                "authority); status only, no model bundled, "
                "not run here",
    }


__all__ = ["whisper_cpp_status"]
