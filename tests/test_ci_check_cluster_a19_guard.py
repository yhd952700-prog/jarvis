"""check a19: object-annotated non-value common faces evil-subclass fail-closed.

a18 probed Any/unannotated params; ``object``-annotated entry params
were missed, so isinstance(str/list/int/bytes) admitted evil
subclasses whose strip/bool/eq/len hooks crashed the judgement.
"""
import datetime
import inspect
from pathlib import Path

import pytest


def _boom(self, *args, **kwargs):
    raise RuntimeError("evil hook")


class EvilStr(str):
    strip = _boom
    __bool__ = _boom
    __eq__ = _boom
    __hash__ = _boom
    __len__ = _boom
    __iter__ = _boom
    encode = _boom
    startswith = _boom
    split = _boom
    lower = _boom
    upper = _boom


class EvilList(list):
    __bool__ = _boom
    __iter__ = _boom
    __len__ = _boom
    __contains__ = _boom
    __getitem__ = _boom


class EvilInt(int):
    __bool__ = _boom
    __eq__ = _boom
    __hash__ = _boom
    __lt__ = _boom
    __le__ = _boom


class EvilBytes(bytes):
    __bool__ = _boom
    __len__ = _boom
    __iter__ = _boom
    decode = _boom


EVIL = {"ES": EvilStr("x"), "EL": EvilList([1]),
        "EI": EvilInt(3), "EB": EvilBytes(b"x")}

FACES = [
    ('adoc_summary', 'summarize_adoc', 'value', 'ES'),
    ('amqp_url', 'amqp_url_check', 'url', 'ES'),
    ('cdp_protocol', 'check_cdp_method', 'name', 'ES'),
    ('chart_spec', 'chart_spec', 'rows', 'EL'),
    ('china_workday', 'is_china_workday', 'value', 'ES'),
    ('china_workday', 'china_workday_detail', 'value', 'ES'),
    ('creole_summary', 'summarize_creole', 'value', 'ES'),
    ('css_color', 'css_color_info', 'value', 'ES'),
    ('css_parse', 'parse_declarations', 'text', 'ES'),
    ('css_parse', 'parse_stylesheet', 'text', 'ES'),
    ('currency_convert', 'currency_bounds', 'code', 'ES'),
    ('diff_summary', 'summarize_patch', 'text', 'ES'),
    ('dns_name', 'dns_name_normalize', 'value', 'ES'),
    ('dns_name', 'dns_record_type_code', 'value', 'ES'),
    ('duration_parse', 'parse_duration_seconds', 'text', 'ES'),
    ('email_check', 'check_email', 'value', 'ES'),
    ('email_check', 'is_valid_email', 'value', 'ES'),
    ('english_inflect', 'plural_noun', 'word', 'ES'),
    ('english_inflect', 'singular_noun', 'word', 'ES'),
    ('fake_data', 'fake_people', 'seed', 'EI'),
    ('faststream_spec', 'faststream_spec_check', 'text', 'ES'),
    ('feed_parse', 'parse_feed', 'text', 'ES'),
    ('filename_sanitize', 'safe_filename', 'name', 'ES'),
    ('fountain_summary', 'summarize_fountain', 'value', 'ES'),
    ('gemtext_summary', 'summarize_gemtext', 'value', 'ES'),
    ('geojson_summary', 'summarize_geojson', 'value', 'ES'),
    ('gpx_summary', 'summarize_gpx', 'value', 'ES'),
    ('holiday_calendar', 'holiday_name', 'day', 'ES'),
    ('holiday_calendar', 'holidays_in_year', 'year', 'EI'),
    ('html_markdown', 'convert_html_to_markdown', 'text', 'ES'),
    ('ipynb_summary', 'summarize_ipynb', 'value', 'ES'),
    ('json_schema_check', 'validate_json_schema', 'text', 'ES'),
    ('kafka_bootstrap', 'kafka_bootstrap_check', 'text', 'ES'),
    ('kml_summary', 'summarize_kml', 'value', 'ES'),
    ('latex_mathml', 'convert_latex_to_mathml', 'text', 'ES'),
    ('markdown_convert', 'convert_to_markdown', 'raw', 'EB'),
    ('markdown_summary', 'summarize_markdown', 'value', 'ES'),
    ('mediawiki_summary', 'summarize_mediawiki', 'value', 'ES'),
    ('minio_endpoint', 'minio_endpoint_check', 'text', 'ES'),
    ('mongo_uri', 'mongo_uri_check', 'uri', 'ES'),
    ('musicxml_summary', 'summarize_musicxml', 'value', 'ES'),
    ('nats_url', 'nats_url_check', 'text', 'ES'),
    ('opml_summary', 'summarize_opml', 'value', 'ES'),
    ('org_summary', 'summarize_org', 'value', 'ES'),
    ('os_trash', 'send_to_trash', 'path', 'ES'),
    ('osm_summary', 'summarize_osm', 'value', 'ES'),
    ('pinyin_convert', 'to_pinyin', 'text', 'ES'),
    ('pinyin_convert', 'pinyin_initials', 'text', 'ES'),
    ('pod_summary', 'summarize_pod', 'value', 'ES'),
    ('postgres_dsn', 'postgres_dsn_check', 'dsn', 'ES'),
    ('rst_summary', 'summarize_rst', 'value', 'ES'),
    ('slug_text', 'slug_text', 'text', 'ES'),
    ('startup_manifest', 'startup_thread', 'key', 'ES'),
    ('svg_summary', 'summarize_svg', 'value', 'ES'),
    ('tcx_summary', 'summarize_tcx', 'value', 'ES'),
    ('template_parse', 'extract_fields', 'template', 'ES'),
    ('template_parse', 'extract_positional', 'template', 'ES'),
    ('tex_summary', 'summarize_tex', 'value', 'ES'),
    ('textile_summary', 'summarize_textile', 'value', 'ES'),
    ('toml_edit', 'edit_toml_value', 'text', 'ES'),
    ('vcard_summary', 'summarize_vcard', 'value', 'ES'),
]


def test_evil_fail_closed():
    checked = 0
    for mod_name, func_name, param, evil in FACES:
        mod = pytest.importorskip(f"src.common.{mod_name}")
        func = getattr(mod, func_name)
        kwargs = {name: (EVIL[evil] if name == param else None)
                  for name in inspect.signature(func).parameters}
        try:
            result = func(**kwargs)
        except KeyError:
            result = None
        assert result is None or result is False, (mod_name, func_name)
        checked += 1
    assert checked >= 40


def test_benign_preserved():
    from src.common.css_color import css_color_info
    from src.common.dns_name import dns_name_normalize, dns_record_type_name
    from src.common.email_check import is_valid_email
    from src.common.os_trash import send_to_trash

    assert dns_name_normalize("Example.COM.") == "example.com."
    assert dns_record_type_name(1) == "A"
    assert is_valid_email("a@example.com") is True
    assert css_color_info("red")["hex"] == "#ff0000"
    assert css_color_info((255, 0, 0))["hex"] == "#ff0000"
    assert send_to_trash(Path("/nonexistent-a19-xyz")) is False
    assert send_to_trash("/nonexistent-a19-xyz") is False

def test_benign_optional_deps():
    pytest.importorskip("slugify")
    pytest.importorskip("parse")
    pytest.importorskip("tomlkit")
    pytest.importorskip("chinese_calendar")
    pytest.importorskip("holidays")
    pytest.importorskip("pytimeparse2")
    from src.common.china_workday import is_china_workday
    from src.common.duration_parse import parse_duration_seconds
    from src.common.holiday_calendar import holiday_name
    from src.common.slug_text import slug_text
    from src.common.template_parse import extract_fields
    from src.common.toml_edit import edit_toml_value

    assert slug_text("Hello World") == "hello-world"
    assert extract_fields("id {n:d}", "id 42") == {"n": 42}
    assert edit_toml_value("a = 1\n", ("a",), 2) == "a = 2\n"
    assert is_china_workday(datetime.date(2026, 12, 30)) in (True, False)
    assert holiday_name("CN", datetime.date(2026, 1, 1)) is not None
    assert parse_duration_seconds("1h30m") == 5400
