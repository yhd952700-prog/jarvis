"""ci-other-cluster-a25: lone-surrogate / str-subclass XML input
stays inside the XmlParseError contract (Hughes 2026-12-30 backlog).

parse_xml documents "失败/被拒一律 XmlParseError", yet a lone
surrogate (JSON "\\ud800") crashed UnicodeEncodeError out of the
encode, taking eight summarize_* faces (contract: garbage -> None)
with it; a str subclass encode() hook parsed different XML than
the declared text.  Sibling b19 fixed the same surrogate class in
filename/mutex/trial/migration faces; xml_parse was the remainder.
"""
import pytest

from src.common.xml_parse import XmlParseError, local_name, parse_xml

SURROGATE = "\ud800"


def test_surrogate_xml_refused_as_parse_error():
    with pytest.raises(XmlParseError):
        parse_xml("<gpx>" + SURROGATE + "</gpx>")
    with pytest.raises(XmlParseError):
        parse_xml(SURROGATE)


def test_str_subclass_hooks_cannot_forge_or_crash():
    class Forging(str):
        def encode(self, *args, **kwargs):
            return b"<evil/>"

        def strip(self, *args, **kwargs):
            return "x"

    class Crashing(str):
        def encode(self, *args, **kwargs):
            raise RuntimeError("boom")

    assert parse_xml(Forging("<ok/>")).tag == "ok"
    assert parse_xml(Crashing("<ok/>")).tag == "ok"


def test_local_name_exact_text():
    class Lying(str):
        def rsplit(self, *args, **kwargs):
            return ["", "forged"]

    assert local_name(Lying("{urn:x}gpx")) == "gpx"
    assert local_name("{urn:x}gpx") == "gpx"
    assert local_name(None) == ""


def test_summaries_read_surrogate_as_none():
    from src.common.gpx_summary import summarize_gpx
    from src.common.kml_summary import summarize_kml
    from src.common.musicxml_summary import summarize_musicxml
    from src.common.opml_summary import summarize_opml
    from src.common.osm_summary import summarize_osm
    from src.common.pod_summary import summarize_pod
    from src.common.svg_summary import summarize_svg
    from src.common.tcx_summary import summarize_tcx

    for summarize in (summarize_gpx, summarize_kml,
                      summarize_musicxml, summarize_opml,
                      summarize_osm, summarize_pod,
                      summarize_svg, summarize_tcx):
        assert summarize("<x>" + SURROGATE + "</x>") is None


def test_benign_xml_unchanged():
    root = parse_xml('<gpx version="1.1"><trk/></gpx>')
    assert root.tag == "gpx"
    assert parse_xml(b"<ok/>").tag == "ok"
    with pytest.raises(XmlParseError):
        parse_xml("<!DOCTYPE x><x/>")
    with pytest.raises(XmlParseError):
        parse_xml("   ")
