"""config-check-e guards: residual exact/secret/unbounded shapes."""
from src.common import config_value as cv

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *args):
        return "admin"


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def items(self):
        return [("admin", True)]


class EvilInt(int):
    def __le__(self, other):
        return True


def test_text_and_key_exact_bounded_no_secret_or_unsafe():
    assert cv.text_or_none(EvilStr("bogus")) is None
    assert cv.text_or_none(SECRET) is None
    assert cv.text_or_none("hello", cap="x") is None
    assert cv.text_or_none("hello", cap=EvilInt(1)) is None
    assert cv.text_or_none("hello", cap=10 ** 12) is None
    assert cv.text_or_none(" " * 100000 + "hello") is None
    assert cv.text_or_none(" hello ") == "hello"
    assert cv.key_or_none(EvilStr("bogus")) is None
    assert cv.key_or_none(SECRET) is None
    assert cv.key_or_none("a\u202eb") is None
    assert cv.key_or_none("a\ud800b") is None
    assert cv.key_or_none("ai_provider_type") == "ai_provider_type"


def test_entries_exact_list_and_judged_limits():
    assert cv.entries_or_none(EvilList()) is None
    assert cv.entries_or_none(["a"], limit="x") is None
    assert cv.entries_or_none(["a"], limit=10 ** 9) is None
    assert cv.entries_or_none(["a"], cap=EvilInt(1)) is None
    assert cv.entries_or_none(["a", "b", "a"]) == ["a", "b"]
    assert cv.stored_entries(EvilList()) == []
    assert cv.stored_entries(["a", SECRET, "b"]) == ["a", "b"]


def test_copy_exact_types_budget_and_key_judgement():
    assert cv.judged_config_mapping(EvilDict()) == {}
    assert cv.copy_config_value(EvilList()) is cv._MISSING
    assert cv.copy_config_value(EvilStr("bogus")) is cv._MISSING
    assert cv.copy_config_value(EvilInt(10 ** 30)) is cv._MISSING
    assert cv.copy_config_value({"a": 1}, _depth="x") is cv._MISSING
    # Secret-shaped VALUES are legitimate config (provider keys);
    # secret/unsafe-shaped KEYS are not identifiers and drop.
    judged = cv.judged_config_mapping(
        {SECRET: 1, "k\u202e": 2, "api_key": SECRET})
    assert judged == {"api_key": SECRET}
    dag = ["a"]
    for _ in range(18):
        dag = [dag, dag]
    assert cv.copy_config_value(dag) is cv._MISSING
    big = {str(i): "x" * 100000 for i in range(100)}
    assert cv.judged_config_mapping(big) == {}


def test_env_exact_and_key_judgement_value_preserved():
    assert cv.judged_env_text(EvilStr("A=1")) is None
    assert cv.judged_env_text("A=1\x00B=2") is None
    assert cv.judged_env_entries(EvilDict()) == {}
    judged = cv.judged_env_entries(
        {SECRET: "v", "A\u202e": "v", "API_KEY": SECRET,
         "B": EvilStr("bogus")})
    assert judged == {"API_KEY": SECRET}


def test_json_config_exact_and_nonfinite_rejected():
    assert cv.parse_json_config_mapping(EvilStr('{"a": 1}')) is None
    assert cv.parse_json_config_mapping('{"k": NaN}') is None
    assert cv.parse_json_config_mapping('{"k": [Infinity]}') is None
    judged = cv.parse_json_config_mapping(
        '{"' + SECRET + '": 1, "api_key": "' + SECRET + '"}')
    assert judged == {"api_key": SECRET}
