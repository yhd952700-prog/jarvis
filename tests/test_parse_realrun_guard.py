from src.common.template_parse import extract_fields, extract_positional


def test_named_fields_chinese_template():
    got = extract_fields("订单 {id:d} 金额 {amt:f} 元", "订单 42 金额 1234.5 元")
    assert got == {"id": 42, "amt": 1234.5}
    got = extract_fields(
        "{name} 于 {y:d}-{mo:d}-{d:d}", "贾维斯 于 2026-12-29"
    )
    assert got == {"name": "贾维斯", "y": 2026, "mo": 12, "d": 29}


def test_positional_fields():
    assert extract_positional("{} {}", "hello world") == ("hello", "world")
    assert extract_positional("{:d} 件", "7 件") == (7,)


def test_garbage_fail_closed():
    assert extract_fields("订单 {id:d}", "无关文本") is None
    assert extract_fields("", "x") is None
    assert extract_fields(None, "x") is None
    assert extract_fields("{id:d}", None) is None
    assert extract_fields("{id:d}", True) is None
    assert extract_positional("{}", "") is None
    assert extract_positional(123, "x") is None
