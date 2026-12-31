"""jsonschema 唯一 IPC 契约校验权威：等价/负测（全球扩展第七批分片 B）。

替换前 src/dual_engine/protocol.py 手写 JSON Schema 子集校验器
（validate 递归 + _type_matches），schemas 本就是标准 JSON Schema。
本文件钉住公共契约：通过静默、违规抛 SidecarError(CONTRACT_INVALID)
且消息带 $.path 定位；替换后必须全过。权威钉（jsonschema 真 import、
手写校验体删除）替换前应红。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.dual_engine.protocol import (
    METHOD_SCHEMAS,
    REQUEST_ENVELOPE_SCHEMA,
    ErrorCode,
    SidecarError,
    validate,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _reject(schema, value, path="$"):
    with pytest.raises(SidecarError) as excinfo:
        validate(schema, value, path)
    assert excinfo.value.code is ErrorCode.CONTRACT_INVALID
    return excinfo.value.message


# ---------------------------------------------------------------- 权威钉


def test_jsonschema_is_the_sole_contract_validator():
    import importlib

    importlib.import_module("jsonschema")  # 已在锁的成熟库必须可真 import

    text = (REPO_ROOT / "src/dual_engine/protocol.py").read_text(
        encoding="utf-8"
    )
    assert "jsonschema" in text, "protocol.py 未真接 jsonschema"
    assert "_type_matches" not in text, "手写类型判定仍在"
    assert "def validate(" in text  # 公共出口保留，内部委托权威


# ---------------------------------------------------------------- 通过面


def test_valid_envelope_and_method_shapes_pass():
    validate(
        REQUEST_ENVELOPE_SCHEMA,
        {
            "protocol": 1,
            "id": "req-1",
            "method": "health",
            "params": {},
            "timestamp_ms": 123,
            "nonce": "n" * 16,
        },
    )
    validate(METHOD_SCHEMAS["health"]["params"], {})
    validate(
        METHOD_SCHEMAS["probe.echo"]["params"],
        {"message": "x", "delay_ms": 10_000},
    )
    validate(
        METHOD_SCHEMAS["handshake"]["result"],
        {
            "protocol": 1,
            "sidecar_version": "1.0.0",
            "node_version": "v24.22.1",
            "pid": 42,
            "methods": ["health"],
            "stateless": True,
            "uptime_ms": 0,
        },
    )


def test_union_type_and_pattern_search_semantics_pass():
    validate({"type": ["string", "null"]}, None)
    validate({"type": ["string", "null"]}, "s")
    # pattern 是 search 语义（手写版 re.search），非 fullmatch。
    validate({"type": "string", "pattern": "b"}, "abc")


# ---------------------------------------------------------------- 负测面


def test_unknown_field_and_missing_required_rejected_with_path():
    msg = _reject(METHOD_SCHEMAS["health"]["params"], {"surprise": True})
    assert msg.startswith("$:")
    msg = _reject(
        METHOD_SCHEMAS["probe.echo"]["params"], {"delay_ms": 1}
    )
    assert msg.startswith("$:")
    assert "message" in msg


def test_type_strictness_bool_float_tuple_rejected():
    # bool 不是 integer/number（手写版显式排除，契约不得放宽）。
    _reject({"type": "integer"}, True)
    _reject({"type": "number"}, False)
    # float 即使整数值也不是 integer（IPC timestamp_ms 等不得被 1.0 蒙混）。
    _reject({"type": "integer"}, 1.0)
    # tuple 不是 JSON array，dict 以外不是 object。
    _reject({"type": "array"}, (1, 2))
    _reject({"type": "object"}, [("a", 1)])
    _reject({"type": "string"}, 123)
    _reject({"type": ["string", "null"]}, 0)


def test_const_enum_bounds_and_lengths_rejected():
    _reject({"const": 1}, 2)
    _reject({"enum": ["ok"]}, "degraded")
    _reject({"type": "integer", "minimum": 0}, -1)
    _reject({"type": "integer", "maximum": 10_000}, 10_001)
    _reject({"type": "string", "minLength": 16}, "short")
    _reject({"type": "string", "maxLength": 4}, "toolong")
    _reject({"type": "string", "pattern": r"^[A-Z][A-Z_]*$"}, "lower")
    _reject({"type": "array", "minItems": 1}, [])
    _reject({"type": "array", "maxItems": 2}, [1, 2, 3])


def test_nested_path_locates_offending_field():
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"n": {"type": "integer"}},
                    "additionalProperties": False,
                },
            }
        },
        "additionalProperties": False,
    }
    msg = _reject(schema, {"items": [{"n": 1}, {"n": "x"}]})
    assert msg.startswith("$.items[1].n:")
    msg = _reject(schema, {"items": [{"n": 1, "extra": 2}]})
    assert msg.startswith("$.items[0]:")


def test_error_schema_path_prefix_preserved():
    # verify_response 以 $.error 前缀调用，定位前缀不得丢。
    msg = _reject(
        {
            "type": "object",
            "required": ["code", "message", "retryable"],
            "properties": {
                "code": {"type": "string", "pattern": r"^[A-Z][A-Z_]*$"},
                "message": {"type": "string", "maxLength": 512},
                "retryable": {"type": "boolean"},
            },
            "additionalProperties": False,
        },
        {"code": "bad-code", "message": "m", "retryable": False},
        "$.error",
    )
    assert msg.startswith("$.error.code:")


def test_unknown_schema_type_fails_closed_not_leaks():
    # schema 写错类型名时手写版判定不匹配而拒绝；替换后同样必须
    # fail-closed 成 CONTRACT_INVALID，绝不把库异常漏给调用方。
    _reject({"type": "bogus"}, 1)
