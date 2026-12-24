"""Status endpoints must not import native extensions.

L06 freeze (2026-12-24 Windows run 51649606731): the workbench's
first-load status burst imported numpy (voiceprint module top) and
built a Windows SSL cert-store context (Ollama probe) in request
threads; the native call held the GIL for minutes and the whole
gateway -- event loop, health, root -- stopped answering while the
process stayed alive at low CPU. Guard: importing the voiceprint
module and asking sherpa/stt availability must not load numpy,
sherpa_onnx or faster_whisper into the process.
"""
from __future__ import annotations

import subprocess
import sys
import textwrap


def test_status_probes_do_not_import_native_extensions():
    code = textwrap.dedent(
        """
        import sys
        import src.voice.voiceprint  # noqa: F401
        from src.voice.sherpa_probe import sherpa_available
        from src.voice.stt import _faster_whisper_available
        sherpa_available()
        _faster_whisper_available()
        loaded = [m for m in ("numpy", "sherpa_onnx", "faster_whisper")
                  if m in sys.modules]
        print("LOADED:" + ",".join(loaded))
        """
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "LOADED:\n" in proc.stdout or proc.stdout.rstrip().endswith(
        "LOADED:"), proc.stdout
