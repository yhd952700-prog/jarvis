"""json_codec 单出口差分测试：pydantic-core 单引擎（2026-12-31）。

orjson 3.13.0 四条 PYSEC（含 CRITICAL CVE-2026-120506）无修复版，
2026-12-31 移除，序列化/解析全走 pydantic-core 单权威。逐项钉死
中文、NaN 字面量、datetime Z、未知类型、bytes、循环引用、大整数
与扩展类型语义，防静默漂移；性能门如实只断言不慢于 stdlib。
"""
from __future__ import annotations

import datetime
import decimal
import json
import math
import timeit
import uuid
from pathlib import Path

import pydantic_core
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
def test_plain_domain_roundtrip_and_stdlib_parse(value):
    # 普通 JSON 值域：紧凑写出，解析与 stdlib 等价。
    assert loads_json(dumps_json(value)) == json.loads(
        json.dumps(value, ensure_ascii=False)
    )
    assert loads_json(dumps_bytes(value)) == loads_json(dumps_json(value))


def test_chinese_written_directly_not_escaped():
    text = dumps_json({"name": "中文"})
    assert "中文" in text
    assert "\\u" not in text
    assert dumps_bytes({"name": "中文"}) == '{"name":"中文"}'.encode("utf-8")


def test_nan_infinity_dump_literals_load_legacy_literals():
    # 真跑钉死（2026-12-31）：pydantic-core 写 NaN/Infinity 字面量
    # （orjson 时代写 null）；读入面兼容，往返仍得非有限浮点。
    assert dumps_json(float("nan")) == "NaN"
    assert dumps_json(float("inf")) == "Infinity"
    assert dumps_json(float("-inf")) == "-Infinity"
    assert dumps_json({"score": float("nan")}) == '{"score":NaN}'
    assert math.isnan(loads_json(dumps_json(float("nan"))))
    assert loads_json(dumps_json(float("inf"))) == float("inf")
    # 旧落盘 NaN/Infinity 字面量仍兼容（pydantic-core 解析面）。
    assert math.isnan(loads_json("NaN"))
    assert loads_json("Infinity") == float("inf")
    assert math.isnan(loads_or("NaN", None))
    # json_safe_inputs 落盘降级不变：非有限浮点降为文本。
    assert json_safe_inputs({"score": float("nan")}) == {"score": "nan"}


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


def test_extended_types_via_pydantic_core():
    assert loads_json(dumps_json({1: "int键"})) == {"1": "int键"}
    big = 123456789012345678901234567890
    assert dumps_json(big) == str(big)
    assert loads_json(dumps_json(big)) == big  # 无精度损失
    assert loads_json(str(big)) == big
    assert loads_json(dumps_json(decimal.Decimal("1.5"))) == "1.5"
    assert loads_json(dumps_json(Path("/tmp/x"))) == "/tmp/x"
    assert sorted(loads_json(dumps_json({2, 1}))) == [1, 2]
    assert loads_json(dumps_json({"a": b"x"})) == {"a": "x"}


def test_native_datetime_uuid_z_suffix():
    moment = datetime.datetime(2026, 12, 19, 22, 0, tzinfo=datetime.timezone.utc)
    # pydantic-core 写 Z（orjson 时代写 +00:00），解析等价、字节钉死。
    assert dumps_json(moment) == '"2026-12-19T22:00:00Z"'
    assert dumps_json(datetime.date(2026, 12, 19)) == '"2026-12-19"'
    ident = uuid.UUID(int=1)
    assert loads_json(dumps_json(ident)) == str(ident)


def test_broken_custom_tz_still_refused():
    # _has_custom_tz 坏 tz 校验保留：巨大偏移底座会写垃圾偏移，
    # 抛错 utcoffset 统一 TypeError（a27 契约不随 orjson 移除失效）。
    class Boom(datetime.tzinfo):
        def utcoffset(self, dt):
            raise RuntimeError("boom")

        def tzname(self, dt):
            return "BOOM"

        def dst(self, dt):
            return None

    class Huge(datetime.tzinfo):
        def utcoffset(self, dt):
            return datetime.timedelta(hours=100)

        def tzname(self, dt):
            return "HUGE"

        def dst(self, dt):
            return None

    class Fixed(datetime.tzinfo):
        def utcoffset(self, dt):
            return datetime.timedelta(hours=8)

        def tzname(self, dt):
            return "+08"

        def dst(self, dt):
            return None

    with pytest.raises(TypeError):
        dumps_json(datetime.datetime(2026, 1, 1, tzinfo=Boom()))
    with pytest.raises(TypeError):
        dumps_json({"nested": [datetime.datetime(2026, 1, 1, tzinfo=Huge())]})
    # 负巨大偏移的 lone time 同样拒绝（无 T/+ 的输出面）。
    class NegHuge(datetime.tzinfo):
        def utcoffset(self, dt):
            return datetime.timedelta(hours=-25)

        def tzname(self, dt):
            return "NEG"

        def dst(self, dt):
            return None

    with pytest.raises(TypeError):
        dumps_json(datetime.time(12, 0, tzinfo=NegHuge()))
    # 合法自定义 tz 照常序列化。
    assert dumps_json(
        datetime.datetime(2026, 1, 1, 12, 0, tzinfo=Fixed())
    ) == '"2026-01-01T12:00:00+08:00"'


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


def test_engine_info_reports_single_engine():
    info = engine_info()
    assert info["status"] == "ok"
    assert info["engine"] == "pydantic-core"
    assert info["serialize_engine"] == "pydantic-core"
    assert info["serialize_version"] == pydantic_core.__version__
    assert info["parse_engine"] == "pydantic-core"
    assert info["parse_version"] == pydantic_core.__version__
    assert info["version"] == pydantic_core.__version__
    assert info["language"] == "rust"
    assert info["blocks_readiness"] is False


def test_codec_dumps_not_slower_than_stdlib():
    # 诚实性能门：pydantic-core 单引擎实测约 2 倍于 stdlib（慢于
    # 已移除的 orjson），只断言不慢于 stdlib，取三轮最优防抖动。
    data = {
        "items": [
            {"id": i, "name": "中文员工" + str(i), "tags": ["a", "b"],
             "score": i * 1.5, "ok": True}
            for i in range(200)
        ]
    }
    std_dumps = min(
        timeit.timeit(lambda: json.dumps(data, ensure_ascii=False), number=300)
        for _ in range(3)
    )
    codec_dumps = min(
        timeit.timeit(lambda: dumps_bytes(data), number=300)
        for _ in range(3)
    )
    assert codec_dumps < std_dumps
