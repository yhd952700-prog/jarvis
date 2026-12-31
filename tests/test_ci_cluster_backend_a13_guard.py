"""Backend A13 guard: non-*_value src/common evil-subclass faces.

Probe (2026-12-30): every public function in src/common/*.py that is
not a *_value module, Any/object params fed evil str/dict/list/int/
bytes subclasses (bool/eq/hash/repr/str/len/iter/contains/strip/
replace hooks raising) crashed 71 faces -- the *_value batches fixed
judgement modules, the summary/check/parse single exits next door
still let isinstance(x, str) wave evil subclasses through to
.strip()/.replace()/len(). Exact-type first, fail-closed; benign
exact values unchanged. idna_host/json_codec/safe_math were fixed
by check-a18 in the same window and are not re-pinned here.
"""
import pytest


class _Boom(Exception):
    pass


def _evil(cls, val):
    class E(cls):
        def __bool__(self):
            raise _Boom("bool")

        def __eq__(self, other):
            raise _Boom("eq")

        def __hash__(self):
            raise _Boom("hash")

        def __repr__(self):
            raise _Boom("repr")

        def __str__(self):
            raise _Boom("str")

        def __len__(self):
            raise _Boom("len")

        def __iter__(self):
            raise _Boom("iter")

        def __contains__(self, other):
            raise _Boom("contains")

        def strip(self, *a):
            raise _Boom("strip")

        def replace(self, *a):
            raise _Boom("replace")

    return E(val)


ES = _evil(str, "x")
EL = _evil(list, [])
ED = _evil(dict, {})
EB = _evil(bytes, b"x")
EI = _evil(int, 1)


def test_evil_subclasses_fail_closed():
    from src.common.adoc_summary import summarize_adoc
    from src.common.chart_spec import chart_spec
    from src.common.china_workday import is_china_workday
    from src.common.cosine import cosine_similarity_batch
    from src.common.css_color import css_color_info
    from src.common.css_parse import parse_stylesheet
    from src.common.currency_convert import convert_currency, currency_bounds
    from src.common.dns_name import dns_name_normalize
    from src.common.email_check import check_email, is_valid_email
    from src.common.filename_sanitize import safe_filename
    from src.common.global_legacy import parse_iso
    from src.common.markdown_convert import convert_to_markdown
    from src.common.os_trash import send_to_trash
    from src.common.payment_id import is_valid_card_number, is_valid_iban
    from src.common.pinyin_convert import to_pinyin
    from src.common.redirect_guard import credential_safe_urlopen
    from src.common.slug_text import slug_text
    from src.common.startup_manifest import startup_thread
    from src.common.template_parse import extract_fields
    from src.common.toml_edit import edit_toml_value

    assert summarize_adoc(ES) is None
    assert chart_spec(EL, "x", "y") is None
    assert chart_spec([{"x": 1, "y": 2}], ES, "y") is None
    assert chart_spec([ED], "x", "y") is None
    assert is_china_workday(ES) is None
    assert cosine_similarity_batch([1, 0], ES) == []
    assert cosine_similarity_batch([1, 0], EL) == []
    assert css_color_info(ES) is None
    assert css_color_info(EL) is None
    assert css_color_info((EI, 0, 0)) is None
    assert parse_stylesheet(ES) is None
    assert currency_bounds(ES) is None
    assert convert_currency(ES, "USD", "EUR", "2026-01-02") is None
    assert convert_currency(EI, "USD", "EUR", "2026-01-02") is None
    assert dns_name_normalize(ES) is None
    assert check_email(ES) is None
    assert is_valid_email(ES) is False
    assert safe_filename(ES) is None
    assert parse_iso(ES) is None
    assert convert_to_markdown(EB, "pdf") is None
    assert convert_to_markdown(b"%PDF-", ES) is None
    assert send_to_trash(ES) is False
    assert is_valid_iban(ES) is False
    assert is_valid_card_number(ES) is False
    assert to_pinyin(ES) is None
    with pytest.raises(ValueError):
        credential_safe_urlopen(ES)
    assert slug_text(ES) is None
    with pytest.raises(KeyError):
        startup_thread(ES)
    assert extract_fields(ES, "id 42") is None
    assert extract_fields("id {id:d}", ES) is None
    assert edit_toml_value(ES, ("a",), 1) is None


def test_benign_exact_values_preserved():
    from src.common.cosine import cosine_similarity_batch
    from src.common.css_color import css_color_info
    from src.common.dns_name import dns_name_normalize
    from src.common.email_check import is_valid_email
    from src.common.filename_sanitize import safe_filename
    from src.common.startup_manifest import startup_thread

    assert is_valid_email("a@example.com") is True
    assert css_color_info("red")["hex"] == "#ff0000"
    assert css_color_info((255, 0, 0))["name"] == "red"
    assert cosine_similarity_batch([1, 0], [[1, 0], [0, 1]]) == [1.0, 0.0]
    assert dns_name_normalize("Example.COM.") == "example.com."
    assert safe_filename("a/b.txt") == "ab.txt"
    assert startup_thread("metrics_evaluator").key == "metrics_evaluator"
