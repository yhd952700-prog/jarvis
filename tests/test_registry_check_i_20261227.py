"""registry-check-i guards: residual exact/secret/shadow shapes."""
import time

from src.common import registry_value as rv

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def strip(self, *args):
        return "admin"


class EvilKey(str):
    def __hash__(self):
        return hash(str(self))

    def __eq__(self, other):
        raise RuntimeError("eq hook")


class EvilInt(int):
    pass


def test_identity_shadow_secret_evil_refused():
    assert rv.registry_name_or_none(EvilStr("garbage")) is None
    assert rv.registry_name_or_none(SECRET) is None
    assert rv.registry_name_or_none("sk- " + "A" * 40) is None
    for bad in ("a\u202eb", "a\u034fb", "a\ufe0f", "a\ufffe",
                "a\ufdd0", "\u0301", "\u200d", "a\U000e0041b"):
        assert rv.registry_name_or_none(bad) is None, repr(bad)
    assert rv.registry_name_or_none("cafe\u0301") == "caf\u00e9"
    assert rv.registry_name_or_none("a\u00a0\u3000b") == "a b"
    assert rv.registry_name_or_none("a  b") == "a b"
    assert rv.registry_name_or_none("\u5c0f\u200c\u660e") is not None
    assert rv.error_code_or_none("E\u034f1") is None
    assert rv.error_code_or_none(SECRET) is None
    assert rv.error_code_or_none("E_AUTH") == "E_AUTH"


def test_body_text_secret_bidi_evil_refused_multiline_kept():
    assert rv.registry_text_or_none(EvilStr("x")) is None
    assert rv.registry_text_or_none(SECRET) is None
    assert rv.registry_text_or_none("x\u202ey") is None
    assert rv.registry_text_or_none("x\u034fy") is None
    assert rv.registry_text_or_none("\u0301") is None
    assert rv.registry_optional_text_or_none("") == ""
    assert rv.registry_optional_text_or_none(EvilStr("")) is None
    assert rv.registry_text_or_none("line1\nline2\t{detail}") == \
        "line1\nline2\t{detail}"
    assert rv.registry_text_or_none("ok \u2764\ufe0f") is not None


def test_timestamp_and_http_exact_bounded():
    assert rv.timestamp_or_none(10 ** 400) is None
    assert rv.timestamp_or_none(EvilInt(5)) is None
    assert rv.timestamp_or_none(time.time() + 86400) is None
    assert rv.timestamp_or_none(-0.0) == 0.0
    assert str(rv.timestamp_or_none(-0.0)) == "0.0"
    assert rv.timestamp_or_none(1700000000) == 1700000000.0
    assert rv.http_status_or_none(EvilInt(200)) is None
    assert rv.http_status_or_none(200) == 200


def test_egress_host_numeric_garbage_and_text_shadow():
    for bad in ("999.999.999.999", "1.2.3.4.5", "4294967296",
                "0xzz", "example.com:\u0664\u0664\u0663"):
        assert rv.egress_host_or_none(bad) is None, bad
    assert rv.egress_host_or_none("cafe") == "cafe"
    assert rv.egress_host_or_none("api.example.com:443") == \
        "api.example.com"
    assert rv.egress_text_or_none(SECRET) is None
    assert rv.egress_text_or_none("x\u202ey") is None
    assert rv.egress_text_or_none("cafe\u0301") == "caf\u00e9"
    assert rv.egress_text_or_none("a\u00a0b") == "a b"


def test_disclosed_paths_canonical_dedup_alias_refused():
    assert rv.egress_disclosed_in_or_none(
        ["docs/a.md", "docs/a.md"]) == ("docs/a.md",)
    assert rv.egress_disclosed_in_or_none(
        ["./docs/a.md", "docs/a.md"]) == ("docs/a.md",)
    assert rv.egress_disclosed_in_or_none(
        ["docs\\a.md"]) is None
    for bad in (["CON.txt"], ["a.md:ads"], ["C:\\x.md"],
                ["docs//a.md"], ["docs/a.md "], ["docs/./a.md"]):
        assert rv.egress_disclosed_in_or_none(bad) is None, bad
    assert rv.egress_disclosed_in_or_none(
        ["docs/a.md", "ui2-clean/index.html"]) == \
        ("docs/a.md", "ui2-clean/index.html")


def test_verdict_and_params_evil_keys_no_crash():
    assert rv.selected_verdict_or_none(
        {EvilKey("selected"): []}, []) is None
    assert rv.capability_verdict_or_none(
        {EvilKey("selected"): [], "compare_error_index": -1}, 0) is None
    assert rv.merge_verdict_or_none(
        {EvilKey("merged"): [], "by_provider": [], "by_status": [],
         "group_error_item": -1},
        id_tokens=set(), label_tokens=set(), item_count=0) is None
    assert rv.merge_verdict_or_none(
        {"merged": [], "by_provider": [], "by_status": [],
         "group_error_item": -1},
        id_tokens=set(), label_tokens=set(),
        item_count=10 ** 30) is None
    assert rv.judged_model_registry_params(
        "select_index", {EvilKey("present"): []}) is None
    assert rv.judged_model_registry_params(
        EvilStr("select_index"), {"present": []}) is None
    assert rv.selected_verdict_or_none({"selected": [0]}, [True]) == [0]
