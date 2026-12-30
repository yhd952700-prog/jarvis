from src.common.file_sniff import sniff_file_type

PNG = bytes.fromhex("89504e470d0a1a0a") + b"\x00" * 32
JPG = bytes.fromhex("ffd8ffe0") + b"\x00" * 32
PDF = b"%PDF-1.7\n" + b"0" * 32
ZIP = b"PK\x03\x04" + b"\x00" * 32


def test_sniff_known_types():
    assert sniff_file_type(PNG) == {"extension": "png", "mime": "image/png"}
    assert sniff_file_type(JPG) == {"extension": "jpg", "mime": "image/jpeg"}
    assert sniff_file_type(PDF) == {"extension": "pdf", "mime": "application/pdf"}
    assert sniff_file_type(ZIP) == {"extension": "zip", "mime": "application/zip"}


def test_sniff_unknown_is_none_not_guess():
    assert sniff_file_type(b"hello world plain text here") is None
    assert sniff_file_type(b"") is None
    assert sniff_file_type(b"\x89P") is None


def test_sniff_fail_closed():
    assert sniff_file_type(None) is None
    assert sniff_file_type("not bytes") is None
    assert sniff_file_type(123) is None
    assert sniff_file_type(bytearray(PNG))["extension"] == "png"
    assert sniff_file_type(b"\x00" * (1024 * 1024 + 1)) is None
