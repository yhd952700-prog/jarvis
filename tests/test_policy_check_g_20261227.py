"""policy-check-g: group-guard policy residual shapes fail closed."""

S = "SECRETXYZ"


class EvilStr(str):
    def __str__(self):
        raise RuntimeError(S)


def test_garbage_channel_never_reads_dm():
    from src.gateway.a3s import check_group_message

    for channel in ([], {}, 0, False, None, 123, b"group", EvilStr("group")):
        result = check_group_message(channel, "secret", "x")
        assert result["allowed"] is False, channel
        assert S not in str(result)
    # documented shapes keep judgement
    assert check_group_message("", "secret", "x")["allowed"] is True
    assert check_group_message("dm", "secret", "x")["allowed"] is True
    assert check_group_message(" GROUP ", "text", "hi")["allowed"] is True
    assert check_group_message("group", "secret", "x")["allowed"] is False


def test_container_shapes_never_repr_ride():
    from src.gateway.a3s import check_group_message, classify_group_message

    for result in (
        check_group_message({"api_key": S}, "text", "hi"),
        check_group_message("group", {"api_key": S}, "hi"),
        check_group_message("group", "text", "hi", sender={"api_key": S}),
        check_group_message("x" * 100000, "text", "hi"),
        check_group_message("group", "x" * 100000, "hi"),
    ):
        assert result["allowed"] is False or result["sender"] == ""
        assert S not in str(result)
        assert len(str(result)) < 1000
    for kind, text in ((EvilStr("text"), "hi"), ("text", EvilStr("hi")),
                       ([], "hi"), (None, "hi"), ("text", ["hi"]),
                       ("text", {"note": S}), ("text", None),
                       ("text", b"api_key: abc12345")):
        allowed, reason = classify_group_message(kind, text)
        assert allowed is False, (kind, text)
        assert S not in reason
    # documented empty kind is plain text
    assert classify_group_message("", "hello")[0] is True
    assert classify_group_message("text", "")[0] is True


def test_secret_scan_delegates_leak_authority():
    from src.gateway.a3s import classify_group_message

    for body in (
        "Authorization: Bearer abcdefgh12345678",
        "api\u200b_key: abc12345",
        "api_key\uff1aabc12345",
        "sk_" "live_abcdefgh12345678",
        "-----BEGIN " "PRIVATE KEY----- abc",
        "api_key: abc12345",
        "恢复码: abc12345",
    ):
        assert classify_group_message("text", body)[0] is False, body
    assert classify_group_message("text", "hello group")[0] is True


def test_blocked_kinds_tamper_does_not_open_gate(monkeypatch):
    import src.gateway.a3s as a3s

    monkeypatch.setitem(a3s.GROUP_BLOCKED_KINDS, "text", "tampered")
    monkeypatch.delitem(a3s.GROUP_BLOCKED_KINDS, "secret", raising=False)
    assert a3s.classify_group_message("secret", "hi")[0] is False
    assert a3s.classify_group_message("text", "hi")[0] is True
    kinds = [row["kind"] for row in a3s.group_guard_policy()["blocked"]]
    assert kinds == ["approval", "secret", "draft", "sensitive"]


def test_policy_value_exact_text():
    from src.common.policy_value import exact_text_or_none

    assert exact_text_or_none("group", 32) == "group"
    assert exact_text_or_none(EvilStr("group"), 32) is None
    assert exact_text_or_none({"api_key": S}, 32) is None
    assert exact_text_or_none("x" * 33, 32) is None
    assert exact_text_or_none(None, 32) is None
