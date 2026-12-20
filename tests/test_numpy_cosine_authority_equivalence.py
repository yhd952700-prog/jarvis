"""numpy 余弦相似度唯一权威等价/负测（全球扩展第十八批分片 B）。

旧面三套实现并存：knowledge/vector_store 与 model_gateway/prompt_cache
各一份手写 ``sum(a * b ...)`` 循环，voice/voiceprint 一份 numpy 版。
探针实测手写面缺陷（基线 ddfd1b76）：

* 元素含 NaN/Inf（损坏的存储向量经 ``json.loads`` 可带 NaN 字面量）
  时返回 NaN，污染检索排序/弃答判定；
* 极大（1e200）同向量返回 NaN、极小（1e-200）同向量返回 0.0，
  本应为 1.0——范数溢出/下溢；
* 元素为 str/None/dict（损坏行）时抛 TypeError，崩掉整次检索。

numpy 已直接声明（numpy>=2.5.4,<3.0.0）、锁 2.5.4、used:yes
（voice 音频数值计算在用）。本批收 ``src/common/cosine.py`` 单出口
为唯一权威，三处调用方全委托、删手写循环；合法向量数值契约不变，
损坏/非有限/维度不一致一律 0.0 fail-closed，绝不返回 NaN、绝不抛。
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from src.common.cosine import cosine_similarity
from src.knowledge.vector_store import cosine_similarity as store_cosine
from src.model_gateway.prompt_cache import SemanticCache
from src.voice.voiceprint import cosine_similarity as voice_cosine

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_numpy_is_sole_cosine_authority() -> None:
    common = (REPO_ROOT / "src/common/cosine.py").read_text(encoding="utf-8")
    assert "import numpy" in common
    for rel in (
        "src/knowledge/vector_store.py",
        "src/model_gateway/prompt_cache.py",
        "src/voice/voiceprint.py",
    ):
        source = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "src.common.cosine" in source, rel
        # 手写点积/范数循环必须删净，不留第二实现。
        for marker in ("sum(a * b", "sum(x * y", "va @ vb"):
            assert marker not in source, (rel, marker)


@pytest.mark.parametrize(
    "left,right,expected",
    [
        ([1.0, 0.0], [1.0, 0.0], 1.0),
        ([1.0, 0.0], [0.0, 1.0], 0.0),
        ([1.0, 0.0], [-1.0, 0.0], -1.0),
        ([3.0, 4.0], [4.0, 3.0], 0.96),
        ([1, 2, 3], [4, 5, 6], 32.0 / (math.sqrt(14) * math.sqrt(77))),
        ([0.1, 0.2, 0.3], [0.1, 0.2, 0.3], 1.0),
        ([True, False], [1.0, 0.0], 1.0),
    ],
)
def test_equivalence_normal_vectors(left, right, expected) -> None:
    assert cosine_similarity(left, right) == pytest.approx(expected)
    assert store_cosine(left, right) == pytest.approx(expected)
    assert voice_cosine(left, right) == pytest.approx(expected)
    cache = SemanticCache.__new__(SemanticCache)
    assert cache._cosine_similarity(left, right) == pytest.approx(expected)


@pytest.mark.parametrize(
    "left,right",
    [
        ([], []),
        ([0.0, 0.0], [1.0, 0.0]),
        ([1.0, 0.0], [0.0, 0.0]),
        ([1.0, 0.0], [1.0, 0.0, 0.0]),  # 维度不一致
        ([float("nan"), 0.0], [1.0, 0.0]),
        ([float("inf"), 0.0], [1.0, 0.0]),
        ([1.0, 0.0], [float("-inf"), 0.0]),
        (["1.5", 0.0], [1.0, 0.0]),  # 损坏行：数字字符串也不收
        ([None, 0.0], [1.0, 0.0]),
        ([{}, 0.0], [1.0, 0.0]),
        ([[1.0], 0.0], [1.0, 0.0]),
        ([1 + 1j, 0.0], [1.0, 0.0]),
        (None, [1.0]),
        ([1.0], "not-a-vector"),
    ],
)
def test_fail_closed_never_nan_never_raise(left, right) -> None:
    for fn in (cosine_similarity, store_cosine, voice_cosine):
        result = fn(left, right)
        assert result == 0.0
        assert math.isfinite(result)


def test_huge_and_tiny_identical_vectors() -> None:
    assert cosine_similarity([1e200, 1e200], [1e200, 1e200]) == pytest.approx(1.0)
    assert cosine_similarity([1e-200, 1e-200], [1e-200, 1e-200]) == pytest.approx(1.0)
    assert store_cosine([1e200, -1e200], [-1e200, 1e200]) == pytest.approx(-1.0)


def test_result_clamped_to_unit_interval() -> None:
    result = cosine_similarity([0.1, 0.2, 0.3, 0.7], [0.1, 0.2, 0.3, 0.7])
    assert -1.0 <= result <= 1.0
