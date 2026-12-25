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

__all__ = ["cosine_similarity", "cosine_similarity_batch"]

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
    try:
        vector = raw.astype(np.float64)
    except (OverflowError, ValueError):
        # 超大 int（如 10**400，损坏行）转 float64 溢出抛错；
        # fail-closed 返回 None，守「绝不抛」口径（2026-12-25
        # C 片批量等价探针实测旧面在此崩整次检索）。
        return None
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


def cosine_similarity_batch(query: Any, vectors: Any) -> list:
    """批量余弦：逐行与 ``cosine_similarity(query, row)`` 等价。

    2026-12-25 开源队列复核 C 片实测（sqlite-vec 触发核查）：
    标量路径逐行逐元素类型核查，512 维合成基准 1000 chunk 约
    0.8s、5000 约 4.6s（共享 CPU 高载下，相对值可比），已越
    登记册 p95>200ms 触发线。但 sqlite-vec 仍 alpha 且 Windows
    打包未验，先在既有 numpy 唯一权威内做矩阵批量（零新依赖），
    不为性能问题引入原生扩展第二检索权威；chunk 规模真越
    5 万再按登记触发评估 sqlite-vec。

    fail-closed 与标量逐行一致：query 不合规/空/零向量全行 0.0；
    行维度不一致、含 NaN/Inf、数字字符串、None、dict、复数等
    损坏行该行 0.0，绝不 NaN、绝不抛。快路径只在 numpy 推断
    整批 dtype 为纯数值（float/int/uint/bool）时走矩阵运算——
    任一元素是 str/None/dict/复数/超大 int，dtype 必为
    object/str/complex，整批回退逐行标量判定，不静默转换。
    """
    global _NUMPY_MISSING_LOGGED
    try:
        rows = list(vectors)
    except TypeError:
        return []
    if not rows:
        return []
    try:
        import numpy as np
    except ImportError:
        if not _NUMPY_MISSING_LOGGED:
            _NUMPY_MISSING_LOGGED = True
            logger.error(
                "evt=cosine.numpy_missing action=fail_closed_zero"
            )
        return [0.0] * len(rows)
    vq = _as_finite_vector(np, query)
    if vq is None or vq.size == 0:
        return [0.0] * len(rows)
    scale_q = float(np.max(np.abs(vq)))
    if scale_q == 0.0:
        return [0.0] * len(rows)
    dim = int(vq.size)
    # 候选行：有 len 且维度一致、非 str/bytes/dict。维度不一致或
    # 无 len 的行标量判定恒 0.0，直接定值不进矩阵。
    results = [0.0] * len(rows)
    cand_idx = []
    cand_rows = []
    for i, row in enumerate(rows):
        if row is None or isinstance(row, (str, bytes, dict)):
            continue
        try:
            if len(row) != dim:
                continue
        except TypeError:
            continue
        cand_idx.append(i)
        cand_rows.append(row)
    if not cand_rows:
        return results
    try:
        matrix = np.asarray(cand_rows)
    except (TypeError, ValueError):
        matrix = None
    if matrix is None or matrix.ndim != 2 or matrix.shape[1] != dim \
            or matrix.dtype.kind not in "fiub":
        # 整批含损坏/异型元素：逐行标量判定（罕见路径，保等价）。
        for i in cand_idx:
            results[i] = cosine_similarity(query, rows[i])
        return results
    m = matrix.astype(np.float64)
    finite = np.isfinite(m).all(axis=1)
    row_scale = np.max(np.abs(np.where(np.isfinite(m), m, 0.0)), axis=1)
    ok = finite & (row_scale > 0.0)
    if not bool(ok.any()):
        return results
    uq = vq / scale_q
    norm_q = float(np.linalg.norm(uq))
    scaled = np.zeros_like(m)
    scaled[ok] = m[ok] / row_scale[ok][:, None]
    denom = np.linalg.norm(scaled, axis=1) * norm_q
    with np.errstate(invalid="ignore", divide="ignore"):
        scores = (scaled @ uq) / denom
    for pos, i in enumerate(cand_idx):
        if ok[pos] and denom[pos] > 0.0:
            results[i] = max(-1.0, min(1.0, float(scores[pos])))
    return results
