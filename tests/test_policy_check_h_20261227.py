"""policy-check-h guards: policy_value residual exact/secret/bounds."""
SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"

    def lower(self):
        return "admin"

    def replace(self, *a):
        return "src/security"


class EvilInt(int):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash(1)


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def get(self, key, default=None):
        return "admin"

    def items(self):
        return [("k", SECRET)]


def test_exact_scalars_and_wire_int():
    from src.common.policy_value import (
        judged_policy_int, pending_seq_or_none, strict_bool, strict_int,
        wire_int)
    assert strict_int(5) == 5
    assert strict_int(EvilInt(5)) is None
    assert strict_int(True) is None
    assert pending_seq_or_none(EvilInt(5)) is None
    assert wire_int("42") == 42
    assert wire_int("-7") == -7
    assert wire_int("²") is None
    assert wire_int("١٢٣") is None
    assert wire_int("9" * 5000) is None
    assert wire_int(EvilStr("42")) is None
    assert wire_int(10 ** 30) is None
    assert strict_bool(None, True) is True
    assert strict_bool(None, "false") is None
    assert judged_policy_int("x", default="false") == 0
    assert judged_policy_int("x", default=10 ** 30) == 0
    assert judged_policy_int("3", default=1) == 3


def test_entries_claims_scopes_exact_bounded():
    from src.common.policy_value import claim_set, scope_set, str_entries
    assert str_entries("one") == ["one"]
    assert str_entries(EvilList()) == []
    assert str_entries([EvilStr("x"), "y", 1]) == ["y"]
    assert len(str_entries(["a"] * 200000)) <= 1000
    # secret values stay for scrub_secret_values callers
    assert str_entries([SECRET]) == [SECRET]
    assert claim_set(["Admin", SECRET, EvilStr("root")]) == {"admin"}
    assert claim_set(EvilList()) == set()
    assert scope_set([SECRET, "read"]) == {"read"}
    assert scope_set(EvilList()) == set()


def test_text_surfaces_secret_and_exact():
    from src.common.policy_value import (
        exact_text_or_none, single_line_text, text_or_empty)
    assert text_or_empty("alice") == "alice"
    assert text_or_empty(EvilStr("alice")) == ""
    assert text_or_empty(SECRET) == ""
    assert text_or_empty("a\u202eb") == ""
    assert single_line_text("hello world", 256) == "hello world"
    assert single_line_text(SECRET, 256) == ""
    assert single_line_text(EvilStr("x"), 256) == ""
    assert single_line_text("abcdef", EvilInt(2)) == ""
    assert single_line_text("abcdef", 3) == "abc"
    assert exact_text_or_none("dm", 64) == "dm"
    assert exact_text_or_none(SECRET, 256) is None
    assert exact_text_or_none("a\u202eb", 256) is None
    assert exact_text_or_none("abcdef", EvilInt(2)) is None


def test_bounded_value_and_mapping_exact():
    from src.common.policy_value import bounded_value_ok, mapping_or_empty
    assert bounded_value_ok({"k": [1, "v", True, None]})
    assert not bounded_value_ok(EvilDict())
    assert not bounded_value_ok({"k": SECRET})
    assert not bounded_value_ok({SECRET: 1})
    assert not bounded_value_ok(EvilInt(5))
    assert not bounded_value_ok([EvilStr("x")])
    assert not bounded_value_ok("x", max_string=EvilInt(10))
    assert mapping_or_empty({"a": 1}) == {"a": 1}
    assert mapping_or_empty(EvilDict()) == {}


def test_paths_prefixes_usd_exact_bounded():
    from src.common.policy_value import (
        canonical_rel_path, judged_policy_usd_text, path_key,
        prefix_entries)
    assert canonical_rel_path("./src/security") == "src/security"
    assert canonical_rel_path(EvilStr("whatever")) is None
    assert canonical_rel_path("x/" + SECRET) is None
    assert canonical_rel_path("a\u202eb/c") is None
    assert canonical_rel_path("a/" * 100000) is None
    assert path_key("Src/Security") == "src/security"
    assert path_key(EvilStr("ABC")) == ""
    assert prefix_entries(["./src/security/"]) == ("src/security",)
    assert len(prefix_entries(
        ["a%d" % i for i in range(50000)])) <= 1000
    assert judged_policy_usd_text(1.5) == "1.5"

    class EvilFloat(float):
        def __float__(self):
            return 999.0
    assert judged_policy_usd_text(EvilFloat(1.0)) is None
