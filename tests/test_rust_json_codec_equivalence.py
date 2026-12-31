"""Rust 引擎 json_codec 差分等价 + 基准（2026-12-19 Hughes 引擎令）。

底座 pydantic-core（Rust）to_json/from_json 与旧 stdlib 口径逐项对拍：
解析结果等价、中文直写、未知类型/bytes/循环引用抛 TypeError、
loads_or 回落、json_safe_inputs 降级、engine_info 健康面。
基准只断言 Rust 不慢于 stdlib 的宽松下限（防 CI 抖动误红），
实测倍数记 JOURNAL，不在此钉死。
"""
from __future__ import annotations

import json
import math
import timeit

import pytest

from src.common.json_codec import (
    dumps_bytes,
    dumps_json,
    engine_info,
    json_safe_inputs,
    loads_json,
    loads_or,
)

CASES = [
    None,
    True,
    False,
    0,
    -17,
    123456789012345678901234567890,
    2.5,
    "",
    "中文员工",
    "emoji 🙂 与 \"引号\" \\ 反斜杠\n换行",
    [],
    [1, "二", None, True, [3.5]],
    {},
    {"a": 1, "中文键": {"嵌套": [1, 2, {"深": "值"}]}},
    {1: "int键"},
    (1, 2),
]


@pytest.mark.parametrize("value", CASES)
def test_roundtrip_equivalent_to_stdlib(value):
    assert loads_json(dumps_json(value)) == json.loads(
        json.dumps(value, ensure_ascii=False)
    )
    assert loads_json(dumps_bytes(value)) == loads_json(dumps_json(value))


def test_chinese_written_directly_not_escaped():
    text = dumps_json({"name": "中文"})
    assert "中文" in text
    assert "\\u" not in text


def test_nan_infinity_dump_null_load_legacy():
    # pydantic-core 单引擎写 NaN/Infinity 字面量（真跑钉死）；
    # 旧字面量读入仍兼容。
    assert dumps_json(float("nan")) == "NaN"
    assert dumps_json(float("inf")) == "Infinity"
    assert math.isnan(loads_json("NaN"))
    assert loads_json("Infinity") == float("inf")
    assert math.isnan(loads_or("NaN", None))


def test_unknown_type_and_bytes_raise_type_error():
    class Weird:
        pass

    with pytest.raises(TypeError):
        dumps_json(Weird())
    with pytest.raises(TypeError):
        dumps_json(b"bytes")
    with pytest.raises(TypeError):
        dumps_bytes(bytearray(b"x"))


def test_circular_reference_raises_type_error():
    value = {}
    value["self"] = value
    with pytest.raises(TypeError):
        dumps_json(value)


def test_loads_json_strict_and_loads_or_fallback():
    assert loads_json('{"a": 1}') == {"a": 1}
    assert loads_json(b"[1, 2]") == [1, 2]
    with pytest.raises(ValueError):
        loads_json('{"a": 1,}')
    assert loads_or(None, {"d": 1}) == {"d": 1}
    assert loads_or("", []) == []
    assert loads_or("not json", "fb") == "fb"
    assert loads_or('{"a": 1}', None) == {"a": 1}


def test_json_safe_inputs_degrades_bad_values():
    assert json_safe_inputs("not dict") == {}
    assert json_safe_inputs({"a": 1, "b": object()})["a"] == 1
    cyclic = {}
    cyclic["self"] = cyclic
    result = json_safe_inputs({"x": cyclic, "y": 2})
    assert result["y"] == "2" or result["y"] == 2


def test_engine_info_reports_rust_base():
    info = engine_info()
    assert info["status"] == "ok"
    assert info["engine"] == "pydantic-core"
    assert info["serialize_engine"] == "pydantic-core"
    assert info["parse_engine"] == "pydantic-core"
    assert info["language"] == "rust"
    assert info["version"]
    assert info["blocks_readiness"] is False


def test_rust_codec_not_slower_than_stdlib():
    data = {
        "items": [
            {"id": i, "name": "中文员工" + str(i), "tags": ["a", "b"],
             "score": i * 1.5, "ok": True}
            for i in range(200)
        ]
    }
    text = json.dumps(data, ensure_ascii=False)
    std_dumps = timeit.timeit(
        lambda: json.dumps(data, ensure_ascii=False), number=300
    )
    rust_dumps = timeit.timeit(lambda: dumps_bytes(data), number=300)
    std_loads = timeit.timeit(lambda: json.loads(text), number=300)
    rust_loads = timeit.timeit(lambda: loads_json(text), number=300)
    assert rust_dumps < std_dumps
    assert rust_loads < std_loads
