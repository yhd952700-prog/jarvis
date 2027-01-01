"""envelope-check-c: encoded error beside ok, alias refill,
evil key hooks, sync envelope second payload / garbage ct."""
from src.common.aggregate_value import judged_aggregate_envelope
from src.common.audio_value import (
    playlist_envelope_or_none, playlist_outcome_or_none)
from src.common.sync_value import envelope_parts
from src.common.verdict_value import judged_verdict_envelope


class EvilStr(str):
    def __eq__(self, other):
        raise AssertionError("evil eq ran")

    def __hash__(self):
        return hash("ok")


def test_encoded_error_beside_ok_refused():
    for judge in (judged_verdict_envelope, judged_aggregate_envelope):
        for key in ("%65rror", "&#101;rror", "err&#111;r",
                    "\\u0065rror"):
            assert judge({"ok": True, "result": 1, key: "boom"}) is None
        # legit shapes keep passing, shadow spelling still reads
        assert judge({"ok": True, "result": {"a": 1}}) == {
            "ok": True, "result": {"a": 1}}
        assert judge({"ｏｋ": False, "error": {"name": "E"}}) is not None
        assert judge({}) is None
        assert judge({"ok": True}) is None
        assert judge({"ok": "true", "result": 1}) is None
        assert judge({"ok": True, "result": 1, "evil": 2}) is None


def test_envelope_result_not_live_alias():
    for judge in (judged_verdict_envelope, judged_aggregate_envelope):
        result = {"x": [1]}
        fields = judge({"ok": True, "result": result})
        result["x"].append(2)
        assert fields["result"] == {"x": [1]}
    result = {"x": [1]}
    env = playlist_envelope_or_none({"ok": True, "result": result})
    result["x"].append(2)
    assert env["result"] == {"x": [1]}
    outcome = {"x": [1]}
    judged = playlist_outcome_or_none({"outcome": outcome})
    outcome["x"].append(2)
    assert judged["outcome"] == {"x": [1]}


def test_playlist_evil_key_hooks_never_run():
    assert playlist_envelope_or_none(
        {EvilStr("zzz"): 1, "result": 2}) is None
    assert playlist_outcome_or_none({EvilStr("outcome"): 1}) is None
    assert playlist_envelope_or_none(
        {"ok": True, "result": {"title": "café ★"}}) == {
        "ok": True, "result": {"title": "café ★"}}


def test_sync_envelope_exact_shape_and_ct():
    good = {"v": 1, "pub": "QUJDREVG", "ct": "QUJD"}
    assert envelope_parts(good, 1) == ("QUJDREVG", "QUJD")
    assert envelope_parts({**good, "evil": "x"}, 1) is None
    assert envelope_parts({**good, "ｖ": 2}, 1) is None
    assert envelope_parts({**good, "%63t": "REVG"}, 1) is None
    assert envelope_parts({**good, "ct": "!!! not b64 !!!"}, 1) is None
    assert envelope_parts({**good, "ct": "QU JD"}, 1) is None
    assert envelope_parts({EvilStr("v"): 1, "pub": "QUJDREVG",
                           "ct": "QUJD"}, 1) is None
