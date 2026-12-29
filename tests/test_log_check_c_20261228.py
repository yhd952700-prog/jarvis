"""log-check-c residual shapes (2026-12-28)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.log_value import (  # noqa: E402
    judged_encoding_or_none, judged_jsonable, judged_level_name,
    judged_level_no, judged_log_lines, judged_log_path,
    judged_message_or_none, judged_space_id_or_none,
    judged_ts_or_none, log_tail_parts_or_none)


def test_secret_synonyms_and_numbered_keys_drop():
    for key in ("jwt", "signature", "csrf", "dsn", "database_url",
                "connection_string", "backup_code", "access_key",
                "master_key", "recovery_key", "auth_code",
                "verification_code", "one_time_code", "cookie",
                "authorization", "apikey2", "password2", "token2",
                "secret2"):
        assert judged_jsonable({key: "S"}) == {}, key
    # typed facts keep
    assert judged_jsonable({"token_count": 3, "country_code": "HK",
                            "author": "alice", "session_id": "s1",
                            "jwt_present": True}) == {
        "token_count": 3, "country_code": "HK", "author": "alice",
        "session_id": "s1", "jwt_present": True}


def test_garbage_prefix_does_not_hide_real_keys():
    garbage = {f"bad key {i}": i for i in range(1000)}
    garbage["real"] = 1
    assert judged_jsonable(garbage) == {"real": 1}
    secret = {f"api_key_{i}": "s" for i in range(1000)}
    secret["real"] = 2
    assert judged_jsonable(secret) == {"real": 2}


def test_total_budget_and_negative_zero():
    assert judged_jsonable(-0.0) == 0.0
    assert json.dumps(judged_jsonable({"x": -0.0})) == '{"x": 0.0}'
    big = [["x" * 20000] * 1000 for _ in range(20)]
    assert len(json.dumps(judged_jsonable(big))) < 9_000_000
    wide = [[1] * 1000 for _ in range(1000)]
    judged = judged_jsonable(wide)
    assert sum(len(row) for row in judged) <= 200_000


def test_evil_subclasses_and_shadow_level():
    class EvilStr(str):
        def upper(self):
            raise AssertionError("hook ran")

        def __len__(self):
            raise AssertionError("hook ran")

    assert judged_level_name(EvilStr("error")) == "ERROR"
    assert judged_level_name("ＥＲＲＯＲ") == "ERROR"
    assert judged_level_name("error") == "ERROR"
    assert judged_message_or_none(EvilStr("hello")) == "hello"
    assert judged_message_or_none("x" * 30000) is None
    assert judged_message_or_none("\x1b[31mred") is None
    assert judged_message_or_none("café 沉稳\nline2") == "café 沉稳\nline2"
    assert judged_space_id_or_none(EvilStr("alice")) == "alice"
    assert judged_space_id_or_none(" alice ") is None
    assert judged_space_id_or_none("a‮b") is None

    class EvilInt(int):
        def __le__(self, other):
            raise AssertionError("hook ran")

    judged = judged_level_no(EvilInt(30))
    assert judged == 30 and type(judged) is int
    assert judged_level_no(EvilInt(999)) is None


def test_ts_and_encoding_and_lines_do_not_crash():
    assert judged_ts_or_none(10 ** 400) is None
    assert judged_ts_or_none(1.5) == 1.5
    assert judged_ts_or_none("2026-12-28T00:00:00Z") == \
        "2026-12-28T00:00:00Z"
    assert judged_ts_or_none("2026‮evil") is None
    assert judged_encoding_or_none("utf-8") == "utf-8"
    assert judged_encoding_or_none("gbk") is not None
    for name in ("base64_codec", "hex_codec", "rot_13"):
        assert judged_encoding_or_none(name) is None, name

    def gen():
        yield "a"
        raise RuntimeError("boom")

    assert judged_log_lines(gen()) is None
    assert judged_log_lines(["a", 1, "b"]) == ["a", None, "b"]


def test_log_path_windows_aliases_refused():
    for bad in ("x.log:evil", "CON", "con.log", "x.log ", "x.log.",
                "a‮b.log", "logs/%2e%2e/evil.log"):
        try:
            judged_log_path(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)
    assert str(judged_log_path("logs/jarvis.log")) == "logs/jarvis.log"
    assert log_tail_parts_or_none(["%2e%2e", "evil"]) is None
    assert log_tail_parts_or_none(["．．", "evil"]) is None
    assert log_tail_parts_or_none(["x.log:ads"]) is None
    assert log_tail_parts_or_none(["CON"]) is None
    assert log_tail_parts_or_none(["logs", "jarvis.log"]) == \
        ["logs", "jarvis.log"]
