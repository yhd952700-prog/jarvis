"""余弦相似度唯一权威（2026-12-19 全球扩展第十八批分片 B）。

src 内向量余弦一律经本单出口计算，委托 numpy（BSD，锁 2.5.4，
pyproject 直接声明 ``numpy>=2.5.4,<3.0.0``；voice 音频数值计算
已在用），删 knowledge/vector_store 与 model_gateway/prompt_cache
两处手写 ``sum(a * b ...)`` 点积/范数循环，voice/voiceprint 原
numpy 版一并收至此处，不留第二实现。

旧手写面探针实测缺陷（基线 ddfd1b76）：元素含 NaN/Inf（损坏的
存储向量经 ``json.loads`` 可带 NaN 字面量）返回 NaN 污染排序；
极大（1e200）同向量范数溢出返回 NaN、极小（1e-200）同向量范数
下溢返回 0.0，本应为 1.0；元素为 str/None/dict（损坏行）抛
TypeError 崩掉整次检索。

fail-closed 收紧（不回退手写循环）：维度不一致、空向量、零向量、
任一元素非有限或非数值（数字字符串也不收）、输入非一维数值序列、
numpy 缺失，一律返回 0.0——绝不返回 NaN、绝不抛。计算前按各向量
最大绝对值缩放（余弦尺度不变），极大/极小向量不溢出不下溢；
结果钳制 [-1, 1]。合法向量数值与旧面等价。
"""

from __future__ import annotations

import logging
from typing import Any, Optional

__all__ = ["cosine_similarity"]

logger = logging.getLogger("jarvis.common.cosine")

_NUMPY_MISSING_LOGGED = False


def _as_finite_vector(np: Any, value: Any) -> Optional[Any]:
    """转一维 float64 向量；形状/类型/有限性任一不合规返回 None。"""
    if value is None or isinstance(value, (str, bytes)):
        return None
    try:
        raw = np.asarray(value, dtype=object)
    except (TypeError, ValueError):
        return None
    if raw.ndim != 1:
        return None
    # 元素类型逐个核：只收 int/float/bool 与 numpy 数值标量。
    # np.asarray(dtype=float64) 会把 "1.5" 静默转成数值、把复数
    # 丢虚部——损坏行必须 fail-closed，不许编造分量。
    for item in raw:
        if isinstance(item, bool):
            continue
        if isinstance(item, (int, float)):
            continue
        if isinstance(item, (np.integer, np.floating)):
            continue
        return None
    vector = raw.astype(np.float64)
    if not bool(np.all(np.isfinite(vector))):
        return None
    return vector


def cosine_similarity(left: Any, right: Any) -> float:
    """两向量余弦相似度 [-1, 1]；不合规/零向量/维度不一致返回 0.0。"""
    global _NUMPY_MISSING_LOGGED
    # 延迟导入 numpy（冷导入约 100ms）：只在真算余弦时付费，
    # 保 knowledge/model_gateway 模块冷启动口径；缺失 fail-closed。
    try:
        import numpy as np
    except ImportError:
        if not _NUMPY_MISSING_LOGGED:
            _NUMPY_MISSING_LOGGED = True
            logger.error(
                "evt=cosine.numpy_missing action=fail_closed_zero"
            )
        return 0.0
    va = _as_finite_vector(np, left)
    vb = _as_finite_vector(np, right)
    if va is None or vb is None or va.shape != vb.shape or va.size == 0:
        return 0.0
    # 尺度不变缩放：先除最大绝对值再算范数，1e200/1e-200 不溢出不下溢。
    scale_a = float(np.max(np.abs(va)))
    scale_b = float(np.max(np.abs(vb)))
    if scale_a == 0.0 or scale_b == 0.0:
        return 0.0
    ua = va / scale_a
    ub = vb / scale_b
    denom = float(np.linalg.norm(ua) * np.linalg.norm(ub))
    if denom == 0.0:
        return 0.0
    result = float(ua @ ub / denom)
    return max(-1.0, min(1.0, result))
