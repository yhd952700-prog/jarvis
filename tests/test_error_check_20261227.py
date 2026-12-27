"""error-check 2026-12-27 guards: CodedError / safe_error_message /
account deny residual shapes fail closed, never ride repr/secrets."""
from src.common.coded_error import CodedError
from src.common.error_detail import safe_error_message

S = "SECRETXYZ"


def test_coded_error_garbage_status_code_message():
    for status in ("404", True, 99999, 99, {"k": S}, None, 404.0):
        err = CodedError(status, "some_code", "中性文案")
        assert err.status_code == 500
        assert err.detail() == {"code": "some_code", "message": "中性文案"}
    for code in ({"k": S}, "", "  ", "a b", "x" * 500, None, 7):
        err = CodedError(404, code, "中性文案")
        assert err.code == "internal_error"
        assert S not in repr(err.detail())
    for message in ({"k": S}, "", "  ", "line1\n" + S, "A" * 5000, None, 7):
        err = CodedError(404, "some_code", message)
        assert err.message == "服务内部错误"
        assert str(err) == "服务内部错误"
        assert S not in repr(err.detail())


def test_coded_error_extra_cleaned():
    err = CodedError(403, "denied", "无权访问",
                     payload={"api_key": S}, token=S,
                     hint="重试", count=3, ratio=float("nan"),
                     blob="B" * 5000)
    assert err.extra == {"hint": "重试", "count": 3}
    assert S not in repr(err.extra)


def test_coded_error_tampered_attrs_rejudged():
    err = CodedError(404, "not_found", "不存在")
    err.status_code = {"k": S}
    err.code = {"k": S}
    err.message = {"k": S}
    assert err.detail() == {"code": "internal_error",
                            "message": "服务内部错误"}
    http = err.http_exception()
    assert http.status_code == 500
    assert S not in repr(http.detail)


def test_coded_error_legit_unchanged():
    err = CodedError(422, "bad_cron", "坏例程")
    assert (err.status_code, err.code, err.message) == (422, "bad_cron", "坏例程")
    assert err.detail() == {"code": "bad_cron", "message": "坏例程"}
    assert err.http_exception().status_code == 422


def test_safe_error_message_garbage_exc_and_code():
    assert safe_error_message({"k": S}) == "服务内部错误"
    assert safe_error_message(None) == "服务内部错误"

    class Crash(Exception):
        def __str__(self):
            raise RuntimeError(S)

    assert safe_error_message(Crash()) == "服务内部错误"
    # garbage code must not ride / crash; safe message still judged
    out = safe_error_message(ValueError("标题不能为空"), code={"k": S})
    assert S not in out


def test_safe_error_message_huge_bounded():
    # huge message: fallback without building unbounded class list
    assert safe_error_message(ValueError("文" * 100000), "conflict") == \
        "操作冲突，请刷新后重试"


def test_account_deny_and_structured_body_judged():
    from src.gateway.account_context import deny, structured_error_body

    http = deny({"k": S}, {"k": S}, {"k": S}, payload={"api_key": S},
                hint="重试")
    assert http.status_code == 500
    assert http.detail == {"code": "internal_error",
                           "message": "服务内部错误", "hint": "重试"}
    assert S not in repr(http.detail)
    assert structured_error_body({"code": {"k": S}, "message": {"k": S},
                                  "payload": {"api_key": S}}) == {
        "code": "internal_error", "message": "服务内部错误",
        "detail": "服务内部错误"}
    assert structured_error_body("plain") is None
    assert structured_error_body({"code": "x_code", "message": "文案"}) == {
        "code": "x_code", "message": "文案", "detail": "文案"}
