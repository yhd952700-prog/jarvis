"""encoding-sweep 2026-12-26: true encoding-judgement gaps."""
import pytest


def test_b64_decode_rejects_junk_instead_of_discarding():
    from src.common.base64_codec import b64_decode

    assert b64_decode("AP8=") == b"\x00\xff"
    assert b64_decode("AP8=\n") == b"\x00\xff"  # wrapped values still ok
    with pytest.raises(Exception):
        b64_decode("AP8=!!!")
    with pytest.raises(Exception):
        b64_decode("AP8=AP8=")


def test_staged_package_non_utf8_manifest_is_install_error(tmp_path):
    from src.gateway.skill_install import SkillInstallError, StagedPackage

    (tmp_path / "SKILL.md").write_bytes(b"\xff\xfe\x00bad")
    staged = StagedPackage(str(tmp_path), "test", "md", "SKILL.md")
    with pytest.raises(SkillInstallError):
        staged.read_text()


def test_skill_output_truncate_mid_char_keeps_utf8(tmp_path):
    from src.gateway.skill_runtime import _truncate

    path = tmp_path / "out.txt"
    path.write_bytes("中文中文".encode("utf-8"))
    text, truncated = _truncate(str(path), 4)  # cuts second char
    assert text == "中"
    assert truncated == 8


def test_http_body_charset_and_gbk_fallback():
    from src.ai.web_research import _decode_http_body

    gbk = "中文页面".encode("gbk")
    assert _decode_http_body(gbk, "text/html; charset=gbk") == "中文页面"
    assert _decode_http_body(gbk, "text/html") == "中文页面"
    assert _decode_http_body("héllo".encode("utf-8"), "") == "héllo"
    # unknown charset label must not crash the fetch
    assert _decode_http_body(b"abc", "text/html; charset=x-bogus-9") == "abc"


