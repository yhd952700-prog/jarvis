"""VoxCPM TTS status single exit (逐面换开源 TTS 面).

选一: VoxCPM (OpenBMB, Apache-2.0 code+weights, pip whole
official set, pinned 2.0.3) over CosyVoice (Apache-2.0 but no
PyPI package: clone+submodule+conda Python 3.10, conflicts with
Jarvis Python 3.12 packaging). Whole official usage =
VoxCPM.from_pretrained + model.generate + soundfile write at
model.tts_model.sample_rate, proven by scripts/voxcpm_tts_poc.py
on the tts-verify Actions runner (heavy: torch + 0.5B weights,
never on this 1.5-core host).

Boundary (honest, no fake green): shipped TTS authority stays
Kokoro-82M ONNX (src/voice/tts.py, CPU-light). VoxCPM needs
torch>=2.5,<2.16 (2.16 removed torch.jit.script, upstream issue
496 breaks import) and GB-scale weights / CUDA for real-time;
wiring it as a second TTS authority needs an authority ruling
(voice-cloning/design face vs Kokoro replacement) first.
This exit only reports status; zero self-built lines deleted.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["voxcpm_tts_status"]


def voxcpm_tts_status() -> dict[str, Any]:
    # PATH probe only; the tool itself is never executed.
    return path_tool_status(
        'VoxCPM', 'Apache-2.0', ('voxcpm',), 'runs_voxcpm',
        'status only; Apache-2.0 whole official set 2.0.3 '
        'evaluated over CosyVoice (no PyPI package, conda '
        'py3.10 clone+submodule vs Jarvis py3.12); heavy '
        'torch>=2.5,<2.16 + GB weights, Actions POC only, '
        'Kokoro-82M stays shipped TTS authority, authority '
        'Hughes ruling 2027-01-01 dual-track: Kokoro daily, VoxCPM clone/design voice, entry voxcpm-check, zero self-built deleted',
        pinned_version='2.0.3')
