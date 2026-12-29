"""trace-check-d guards (2026-12-28): residual trace shapes.

Filler-glyph names/attrs, quoted-printable secrets, synonym
sensitive keys (database_url/connection_string), garbage-prefix
caps hiding true attrs/ids, and Unicode-dot/entity/hex-IP OTLP
endpoints must fail closed; legitimate shapes keep.
"""
from src.common import trace_value as tr
from src.common import tracing_value as tv

FILLER = "\u3164\u3164"
QP_SECRET = "=73k-" + "A" * 24


def test_filler_and_qp_secret_never_ride():
    assert tv.name(FILLER) == "unknown"
    assert tv.name("op" + FILLER) == "unknown"
    assert tv.name(QP_SECRET) == "unknown"
    attrs = tv.attributes({"note": QP_SECRET, "blank": FILLER,
                           FILLER: "v", "ok": "café"})
    assert QP_SECRET not in repr(attrs)
    assert "note" not in attrs and "blank" not in attrs
    assert attrs["ok"] == "café"
    assert tv.error_text(ValueError(QP_SECRET)) == "REDACTED"
    assert tv.error_text(ValueError(FILLER)) == ""
    assert tr.judged_text_or_none(FILLER) is None
    assert "h/" + FILLER not in tv.scrub_url("https://h/" + FILLER)
    assert QP_SECRET not in tv.scrub_url(
        "https://h/p/" + QP_SECRET + "/end")


def test_synonym_sensitive_keys_redacted():
    for key in ("database_url", "connection_string", "database&#95;url"):
        assert tv.sensitive_key(key), key
        assert tv.attributes({key: "plainvalue123"})[
            key if "&#" not in key else key] == "REDACTED"
        assert list(tv.redact_for_repr({key: "plainvalue123"}).values()) \
            == ["••••••••"]
    assert "plainvalue123" not in tv.scrub_url(
        "https://h/p?database_url=plainvalue123&x=1")
    assert tv.attributes({"token_count": 3}) == {"token_count": 3}


def test_garbage_prefix_never_hides_true_rows():
    attrs = tv.attributes(
        {f"x{i}": None for i in range(70)} | {"real": "yes"})
    assert attrs == {"real": "yes"}
    assert tr.judged_id_list([None] * 1000 + ["real1"]) == ["real1"]
    assert tr.judged_id_list(["bad id!"] * 1000 + ["real1"]) == ["real1"]


def test_endpoint_shadow_spellings_refused():
    for bad in ("http://localhost\u3002:4318",
                "http://127\u30020\u30020\u30021:4318",
                "http://alice&ampbob:4318",
                "http://0x7f.0.0.1:4318",
                "http://ho\u3164st:4318",
                "https://host/sk-" + "A" * 24):
        assert tv.endpoint_or_none(bad) is None, bad
    for ok in ("http://localhost:4318", "https://collector.example.com:4318/v1",
               "http://127.0.0.1:4318", "my_host:4318"):
        assert tv.endpoint_or_none(ok) == ok, ok
