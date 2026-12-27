"""filename-check guards (20261226): filename surfaces not covered by
sanitize/validation checks must judge shape, never repr-ride containers,
never return traversal/reserved/header-injection names."""
import pytest
from fastapi import HTTPException


def test_assert_safe_new_name_judges_shape_and_separators():
    from src.gateway.files import _assert_safe_new_name
    for bad in ["a/b.txt", r"a\b.txt", "../x.txt", "a\x7fb.txt",
                123, True, ["a.txt"], b"a.txt", None, ""]:
        with pytest.raises(HTTPException):
            _assert_safe_new_name(bad)
    _assert_safe_new_name("报告 v2.txt")
    # file flag garbage must fail closed (still checks executable suffix)
    with pytest.raises(HTTPException):
        _assert_safe_new_name("a.exe", file="false")
    _assert_safe_new_name("run.sh", file=False)


def test_weights_safe_filename_refuses_traversal_reserved_illegal():
    from src.model_hub.weights import WeightsError, _safe_filename
    for bad in [r"..\..\evil.gguf", "../evil.gguf", "CON.gguf",
                "a<b>.gguf", 'a"b.gguf', "a\x00b.gguf", "a|b.gguf",
                "a?b.gguf", "a" * 300 + ".gguf", ["a.gguf"], 123, True]:
        with pytest.raises(WeightsError) as exc:
            _safe_filename(bad)
        assert "['a.gguf']" not in str(exc.value)
    assert _safe_filename("模型 v2.gguf") == "模型 v2.gguf"


def test_generate_safe_filename_prefix_and_ext_judged():
    from src.security.input_sanitizer import FileUploadSecurity
    g = FileUploadSecurity()
    out = g.generate_safe_filename("a.txt", "../../evil")
    assert "/" not in out and "\\" not in out and out.endswith(".txt")
    out = g.generate_safe_filename("a.\r\nSet-Cookie: x")
    assert "\r" not in out and "\n" not in out and ":" not in out
    out = g.generate_safe_filename(["a.txt"], ["p"])
    assert "[" not in out and "]" not in out
    out = g.generate_safe_filename("a." + "x" * 300)
    assert len(out) <= 80
    assert g.generate_safe_filename("a.exe").endswith(".txt")
    assert g.generate_safe_filename("photo.PNG").endswith(".png")


def test_documents_filename_reserved_capped_and_header_safe():
    from src.gateway.documents import _download, _filename
    assert _filename("CON", "pdf") != "CON.pdf"
    assert _filename("aux", "pdf").lower() != "aux.pdf"
    assert len(_filename("a" * 300, "pdf")) <= 200
    with pytest.raises(ValueError):
        _filename("a", 'pdf"\r\nX: y')
    resp = _download(b"x", 'a"\r\nX-Evil: 1.pdf', "application/pdf")
    header = resp.headers["content-disposition"]
    assert "\r" not in header and "\n" not in header
    assert header.count('"') == 2


def test_browser_download_name_cleaned():
    from src.common.filename_value import clean_download_name
    assert clean_download_name("CON.txt") != "CON.txt"
    assert clean_download_name("evil.exe. ") == "evil.exe"
    assert clean_download_name(r"..\..\x.txt") == "x.txt"
    assert len(clean_download_name("a" * 300 + ".txt").encode()) <= 255
    assert clean_download_name(["x.txt"]) == "download"
    assert clean_download_name("") == "download"
    assert clean_download_name("报告.pdf") == "报告.pdf"


def test_skill_import_filename_shape_and_error_echo():
    from src.gateway.skill_import import (
        SkillImportError, _filename_stem, parse_upload)
    assert _filename_stem(["x.md"]) == ""
    assert _filename_stem(123) == ""
    assert _filename_stem("...md") == ""
    assert _filename_stem("my-skill.md") == "my-skill"
    for bad in [["x.md"], 123, None]:
        with pytest.raises(SkillImportError):
            parse_upload(bad, "hi")
    with pytest.raises(SkillImportError) as exc:
        parse_upload("x.exe\r\ntoken=abc", "hi")
    assert "\r" not in str(exc.value) and "\n" not in str(exc.value)
