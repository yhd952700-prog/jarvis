from src.common.dns_name import (
    dns_name_normalize,
    dns_record_type_code,
    dns_record_type_name,
)


def test_name_normalize():
    assert dns_name_normalize("Example.COM") == "example.com."
    assert dns_name_normalize("example.com.") == "example.com."
    assert dns_name_normalize("_dmarc.example.com") == "_dmarc.example.com."
    assert dns_name_normalize("xn--nxasmq5b.example") == "xn--nxasmq5b.example."


def test_name_fail_closed():
    assert dns_name_normalize("") is None
    assert dns_name_normalize(None) is None
    assert dns_name_normalize("a..b") is None
    assert dns_name_normalize("*.example.com") is None
    assert dns_name_normalize("exa mple.com") is None
    assert dns_name_normalize("例子.example") is None
    assert dns_name_normalize("x" * 64 + ".com") is None


def test_record_type_round_trip():
    assert dns_record_type_code("A") == 1
    assert dns_record_type_code("aaaa") == 28
    assert dns_record_type_name(15) == "MX"
    assert dns_record_type_code("BOGUS123") is None
    assert dns_record_type_name(65280) is None
    assert dns_record_type_name("A") is None
