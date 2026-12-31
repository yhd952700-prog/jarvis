"""orjson 真装入 json_codec 单出口差分测试（2026-12-19 触发候选分片 C）。

分工契约：序列化 orjson 主底座、扩展类型回落 pydantic-core；
解析 pydantic-core 唯一权威。逐项钉死中文、NaN、未知类型、
bytes、循环引用、大整数与扩展类型语义，防静默漂移。
"""
from __future__ import annotations

import datetime
import decimal
import json
import math
import timeit
import uuid
from pathlib import Path

import orjson
import pytest

from src.common.json_codec import (
    dumps_bytes,
    dumps_json,
    engine_info,
    json_safe_inputs,
    loads_json,
    loads_or,
)

PLAIN_CASES = [
    None,
    True,
    False,
    0,
    -17,
    2.5,
    "",
    "中文员工",
    "emoji 🙂 与 \"引号\" \\ 反斜杠\n换行",
    [],
    [1, "二", None, True, [3.5]],
    {},
    {"a": 1, "中文键": {"嵌套": [1, 2, {"深": "值"}]}},
    (1, 2),
]


@pytest.mark.parametrize("value", PLAIN_CASES)
def test_plain_domain_matches_orjson_and_stdlib_parse(value):
    # 普通 JSON 值域：字节与 orjson 直出一致，解析与 stdlib 等价。
    assert dumps_bytes(value) == orjson.dumps(value)
    assert loads_json(dumps_json(value)) == json.loads(
        json.dumps(value, ensure_ascii=False)
    )


def test_chinese_written_directly_not_escaped():
    text = dumps_json({"name": "中文"})
    assert "中文" in text
    assert "\\u" not in text
    assert dumps_bytes({"name": "中文"}) == '{"name":"中文"}'.encode("utf-8")


def test_nan_infinity_dump_as_null_load_legacy_literals():
    # 写出：orjson 严格 JSON 语义，NaN/Infinity -> null（合法 JSON）。
    assert dumps_json(float("nan")) == "null"
    assert dumps_json(float("inf")) == "null"
    assert dumps_json({"score": float("nan")}) == '{"score":null}'
    assert loads_json(dumps_json(float("nan"))) is None
    # 读入：旧落盘 NaN/Infinity 字面量仍兼容（pydantic-core 解析面）。
    assert math.isnan(loads_json("NaN"))
    assert loads_json("Infinity") == float("inf")
    assert math.isnan(loads_or("NaN", None))


def test_unknown_type_bytes_circular_raise_type_error():
    class Weird:
        pass

    with pytest.raises(TypeError):
        dumps_json(Weird())
    with pytest.raises(TypeError):
        dumps_json({"nested": Weird()})
    with pytest.raises(TypeError):
        dumps_json(b"bytes")
    with pytest.raises(TypeError):
        dumps_bytes(bytearray(b"x"))
    cyclic = {}
    cyclic["self"] = cyclic
    with pytest.raises(TypeError):
        dumps_json(cyclic)
    cyclic_list = []
    cyclic_list.append(cyclic_list)
    with pytest.raises(TypeError):
        dumps_bytes(cyclic_list)


def test_extended_types_fall_back_to_pydantic_core():
    # orjson 契约外类型域回落 pydantic-core，旧能力面不丢。
    assert loads_json(dumps_json({1: "int键"})) == {"1": "int键"}
    big = 123456789012345678901234567890
    assert dumps_json(big) == str(big)
    assert loads_json(dumps_json(big)) == big
    assert loads_json(str(big)) == big  # 解析不走 orjson，无精度损失
    assert loads_json(dumps_json(decimal.Decimal("1.5"))) == "1.5"
    assert loads_json(dumps_json(Path("/tmp/x"))) == "/tmp/x"
    assert sorted(loads_json(dumps_json({2, 1}))) == [1, 2]
    assert loads_json(dumps_json({"a": b"x"})) == {"a": "x"}


def test_native_datetime_uuid_via_orjson():
    moment = datetime.datetime(2026, 12, 19, 22, 0, tzinfo=datetime.timezone.utc)
    # orjson 写 +00:00（pydantic 写 Z），解析等价、字节钉死防漂移。
    assert dumps_json(moment) == '"2026-12-19T22:00:00+00:00"'
    assert dumps_json(datetime.date(2026, 12, 19)) == '"2026-12-19"'
    ident = uuid.UUID(int=1)
    assert loads_json(dumps_json(ident)) == str(ident)


def test_loads_strict_and_fallback_unchanged():
    assert loads_json('{"a": 1}') == {"a": 1}
    assert loads_json(b"[1, 2]") == [1, 2]
    with pytest.raises(ValueError):
        loads_json('{"a": 1,}')
    assert loads_or(None, {"d": 1}) == {"d": 1}
    assert loads_or("", []) == []
    assert loads_or("not json", "fb") == "fb"


def test_json_safe_inputs_semantics_unchanged():
    assert json_safe_inputs("not dict") == {}
    assert json_safe_inputs({"a": 1, "b": object()})["a"] == 1
    cyclic = {}
    cyclic["self"] = cyclic
    result = json_safe_inputs({"x": cyclic, "y": 2})
    assert result["y"] == "2" or result["y"] == 2


def test_engine_info_reports_both_engines():
    info = engine_info()
    assert info["status"] == "ok"
    assert info["engine"] == "orjson+pydantic-core"
    assert info["serialize_engine"] == "orjson"
    assert info["serialize_version"] == orjson.__version__
    assert info["parse_engine"] == "pydantic-core"
    assert info["parse_version"]
    assert info["language"] == "rust"
    assert info["blocks_readiness"] is False


def test_orjson_dumps_not_slower_than_stdlib():
    data = {
        "items": [
            {"id": i, "name": "中文员工" + str(i), "tags": ["a", "b"],
             "score": i * 1.5, "ok": True}
            for i in range(200)
        ]
    }
    std_dumps = timeit.timeit(
        lambda: json.dumps(data, ensure_ascii=False), number=300
    )
    codec_dumps = timeit.timeit(lambda: dumps_bytes(data), number=300)
    assert codec_dumps < std_dumps
