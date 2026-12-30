import io

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from src.common.font_info import font_info


def _probe_font() -> bytes:
    fb = FontBuilder(1000, isTTF=True)
    names = [".notdef", "A", "B"]
    fb.setupGlyphOrder(names)
    fb.setupCharacterMap({65: "A", 66: "B"})
    glyphs = {}
    for glyph_name in names:
        pen = TTGlyphPen(None)
        pen.moveTo((0, 0))
        pen.lineTo((500, 0))
        pen.lineTo((500, 700))
        pen.lineTo((0, 700))
        pen.closePath()
        glyphs[glyph_name] = pen.glyph()
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (600, 0) for n in names})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({
        "familyName": "Probe Sans",
        "styleName": "Regular",
        "uniqueFontIdentifier": "ProbeSans-Regular",
        "fullName": "Probe Sans Regular",
        "psName": "ProbeSans-Regular",
        "version": "Version 1.000",
    })
    fb.setupOS2(
        sTypoAscender=800, sTypoDescender=-200,
        usWinAscent=800, usWinDescent=200,
    )
    fb.setupPost()
    buf = io.BytesIO()
    fb.save(buf)
    return buf.getvalue()


def test_font_info_reads_probe_font():
    info = font_info(_probe_font())
    assert info is not None
    assert info["family"] == "Probe Sans"
    assert info["subfamily"] == "Regular"
    assert info["full_name"] == "Probe Sans Regular"
    assert info["postscript_name"] == "ProbeSans-Regular"
    assert info["units_per_em"] == 1000
    assert info["glyph_count"] == 3
    assert info["mapped_codepoints"] == 2
    assert "glyf" in info["tables"]
    assert "GlyphOrder" not in info["tables"]


def test_font_info_fail_closed():
    assert font_info(b"not a font at all........") is None
    assert font_info(b"") is None
    assert font_info("ProbeSans.ttf") is None
    assert font_info(None) is None
    assert font_info(12345) is None
    assert font_info(b"ttcf" + b"\x00" * 64) is None
    assert font_info(b"\x00" * (32 * 1024 * 1024 + 1)) is None


def test_font_info_truncated_refused():
    data = _probe_font()
    assert font_info(data[:40]) is None
