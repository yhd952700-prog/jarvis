"""sherpa-onnx 可用性探测唯一权威（backend-five12 分片B 收敛）。

此前 voice.voiceprint 与 voice.wake 各写一份逐字相同的
``_sherpa_available``。探测口径：包在不在用 ``find_spec`` 判定，
绝不在状态端点里真 import——sherpa_onnx 是原生扩展，Windows 上
首次 DLL 加载持 GIL 卡住（Defender 扫描/冷加载）会把整个网关连
事件循环一起冻住数分钟（2026-12-24 L06 run 51649606731 线程栈
实证：同批状态端点导入 numpy 时整进程冻结）。真用引擎时
（注册/识别）才 import，装坏了在那一步如实报错。结果缓存：
包的在位状态进程内不变，状态端点被工作台高频打也不重复探测。
"""
from __future__ import annotations

import functools
import importlib.util


@functools.lru_cache(maxsize=1)
def sherpa_available() -> bool:
    try:
        return importlib.util.find_spec("sherpa_onnx") is not None
    except Exception:
        return False


__all__ = ["sherpa_available"]
