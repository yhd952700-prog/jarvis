from src.common.barcode_generate import generate_barcode_svg


def test_generate_known_formats():
    r = generate_barcode_svg("ean13", "590123412345")
    assert r["format"] == "ean13" and r["fullcode"] == "5901234123457"
    assert r["svg"].lstrip().startswith("<?xml") and "<svg" in r["svg"]
    assert generate_barcode_svg("upca", "12345678901")["fullcode"] == "123456789012"
    assert generate_barcode_svg("code128", "Jarvis-123")["fullcode"] == "Jarvis-123"


def test_generate_fail_closed():
    assert generate_barcode_svg("ean13", "123") is None
    assert generate_barcode_svg("ean13", "590123412345x") is None
    assert generate_barcode_svg("code128", "") is None
    assert generate_barcode_svg("code128", "bad\ncode") is None
    assert generate_barcode_svg("nope", "x") is None
    assert generate_barcode_svg(None, "x") is None
    assert generate_barcode_svg("ean13", None) is None
