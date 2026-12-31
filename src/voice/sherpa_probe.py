"""sherpa-onnx 可用性探测唯一权威（backend-five12 分片B 收敛）。

此前 voice.voiceprint 与 voice.wake 各写一份逐字相同的
``_sherpa_available``。探测口径：包在不在用 ``find_spec`` 判定，
绝不在状态端点里真 import——sherpa_onnx 是原生扩展，Windows 上
首次 DLL 加载持 GIL 卡住（Defender 扫描/冷加载）会把整个网关连
事件循环一起冻住数分钟（2026-12-24 L06 run 51649606731 线程栈
实证：同批状态端点导入 numpy 时整进程冻结）。真用引擎时
（注册/识别）才 import，装坏了在那一步如实报错。结果缓存：
包的在位状态进程内不变，状态端点被工作台高频打也不重复探测。

已加载情形先查 ``sys.modules``（ci-ck 2026-12-24，run
51663195170 shard4）：模块已在 ``sys.modules`` 里即已完成导入、
必然在位，直接报 True；条目为 None 是导入被显式阻断，报
False。这一查不触发任何导入（原生 DLL 不会因此被加载），且
绕开 ``find_spec`` 对无 ``__spec__`` 的已加载模块抛
ValueError 的语义——此前该异常被吞成 False，已加载/注入的
引擎被误报「还没装好」。未加载时才走缓存的 ``find_spec``。
"""
from __future__ import annotations

import functools
import importlib.util
import sys


@functools.lru_cache(maxsize=1)
def _sherpa_spec_present() -> bool:
    try:
        return importlib.util.find_spec("sherpa_onnx") is not None
    except Exception:
        return False


def sherpa_available() -> bool:
    if "sherpa_onnx" in sys.modules:
        return sys.modules["sherpa_onnx"] is not None
    return _sherpa_spec_present()


def sherpa_status() -> dict:
    """Status for the text-tools entry (Hughes 2026-12-30 batch 4).

    Never imports the native extension (see module docstring: DLL
    cold-load can freeze the gateway); version comes from package
    metadata only. sherpa-onnx (Apache-2.0, k2-fsa) is already a
    runtime dependency powering wake word and voiceprint; this only
    gives Hughes a clickable status entry, no second authority.
    """
    installed = sherpa_available()
    ver = None
    if installed:
        try:
            from importlib.metadata import version

            ver = version("sherpa-onnx")
        except Exception:
            ver = None
    return {
        "provider": "sherpa-onnx",
        "installed": installed,
        "sdk_version": ver,
        "note": "wake word + voiceprint engine; status only, "
                "native library not loaded by this check",
    }


__all__ = ["sherpa_available", "sherpa_status"]
