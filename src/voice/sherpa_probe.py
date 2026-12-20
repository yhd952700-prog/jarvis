"""sherpa-onnx 可用性探测唯一权威（backend-five12 分片B 收敛）。

此前 voice.voiceprint 与 voice.wake 各写一份逐字相同的
``_sherpa_available``。探测口径写死：能 import 才算可用，
任何异常（未装/装坏）一律 False，绝不抛给调用方。
"""
from __future__ import annotations


def sherpa_available() -> bool:
    try:
        import sherpa_onnx  # noqa: F401
    except Exception:
        return False
    return True


__all__ = ["sherpa_available"]
