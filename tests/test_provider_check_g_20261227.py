"""provider-check-g guards: secret/bidi ride, evil hooks, unbounded."""
from src.common import provider_value as pv

SECRET = "sk-proj-" + "A" * 40


def test_secret_bidi_text_rejected():
    assert pv.name_or_default(SECRET) == "provider"
    assert pv.model_or_none("gpt\u202e-4") is None
    assert pv.text_or_default(SECRET) == ""
    assert pv.credential_ref_or_none(SECRET) is None
    assert pv.provider_or_none(SECRET) is None
    assert pv.health_key_or_empty(SECRET) == ""
    assert pv.name_or_default(" " * 200000 + "x") == "provider"
    assert pv.name_or_default("OpenAI") == "OpenAI"
    assert pv.model_or_none("gpt-4o") == "gpt-4o"
    assert pv.api_key_or_empty("abc\u202edef") == ""
    assert pv.api_key_or_empty(" " * 200000 + "abc") == ""


def test_evil_int_hooks_never_run():
    class EvilInt(int):
        def __lt__(self, other):
            raise AssertionError("hook")

        __le__ = __lt__
        __ge__ = __lt__

    assert pv.retries_or_default(EvilInt(2)) == 3
    assert pv.threshold_or_none(EvilInt(2)) is None
    assert pv.capability_count(EvilInt(2), 1, 0, 10) == 1
    assert pv.capability_count(5, 1, EvilInt(0), 10) == 1
    assert pv.generation_or_zero(EvilInt(2)) == 0
    assert pv.generation_or_zero(10**400) == 0
    assert pv.generation_or_zero(7) == 7
    try:
        pv.token_count_or_raise(EvilInt(2), "x")
        raise SystemExit("evil accepted")
    except ValueError:
        pass
    assert pv.token_count_or_raise(5, "x") == 5


def test_evil_containers_never_run():
    class EvilDict(dict):
        def get(self, k, d=None):
            raise AssertionError("hook")

    assert pv.hints_or_empty(EvilDict()) == {
        "retryable": False, "should_compress": False,
        "should_rotate_credential": False, "should_fallback": False}
    assert pv.hints_or_empty({"retryable": True})["retryable"] is True

    class EvilList(list):
        def __iter__(self):
            raise AssertionError("hook")

    assert pv.labels_or_derived(EvilList(), ["a", "b"]) == ["a", "b"]
    assert pv.labels_or_derived(["x", "y"], ["a", "b"]) == ["x", "y"]
    assert pv.judged_kwargs(EvilDict(a=1)) == {}


def test_kwargs_secret_shapes():
    out = pv.judged_kwargs({"apiKey": "abc", "accessToken": "x",
                            "passwd": "y", "note": SECRET,
                            "mode": "fast", "temperature": 0.5})
    assert out == {"mode": "fast", "temperature": 0.5}
    big = {f"api_key_{i}": "x" for i in range(5000)}
    assert pv.judged_kwargs(big) == {}


def test_blocks_and_capabilities_no_alias_secret():
    rows = pv.judged_chat_messages(
        [{"role": "user", "content": [
            {"type": "text", "text": "hi", "api_key": SECRET}]}],
        ["user"], allow_block_content=True)
    assert SECRET not in repr(rows)
    ok = pv.judged_chat_messages(
        [{"role": "user", "content": [{"type": "text", "text": "hi"}]}],
        ["user"], allow_block_content=True)
    assert ok[0]["content"][0]["text"] == "hi"
    caps = {"x": {"nested": 1}, "supports_vision": True}
    out = pv.capabilities_or_empty(caps)
    assert out == {"supports_vision": True}
    assert caps["x"]["nested"] == 1


def test_urls_and_price():
    assert SECRET not in pv.database_url_for_display(
        f"postgres://u:p@h/{SECRET}")
    assert pv.database_url_for_display("javascript://h/x") == ""
    assert pv.database_url_for_display(
        "postgres://u:p@db:5432/app") == "postgres://db:5432/app"
    assert pv.base_url_or_none("https://exa\u202emple.com/v1") is None
    assert pv.price_or_none(1e308) is None
    assert pv.price_or_none(0.01) == 0.01
    assert pv.provider_type_or_none(" " * 200000 + "openai") is None
    assert pv.provider_type_or_none("openai") == "openai"
