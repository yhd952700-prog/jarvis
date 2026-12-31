"""errorcode-check-b guards: residual shapes after 2026-12-27 batch.

Labelled/space-token text, shadow severity/kind vocab, evil str
subclasses, giant retry_after, negated/substring classify phrases.
CodedError / ErrorDefinition faces not redone.
"""
import error_types as et


class EvilStr(str):
    def strip(self, *args):
        raise RuntimeError("evil strip")


class FakeStr(str):
    def strip(self, *args):
        return "high"


def test_labelled_and_space_token_text_falls_back():
    for bad in ("my pin is 1234", "bank_account 123456789",
                "credit score 750", "teacher account:alice",
                "team nu11", "magiclinkabc123",
                "hello\u202eworld", "hello\u2800"):
        assert "1234" not in et.JarvisError(bad).message
        assert et.JarvisError(bad).message == "服务内部错误", bad
    for good in ("token count 5", "bank account explained",
                 "read:docs guide", "rate limit exceeded",
                 "invalid api key", "boom"):
        assert et.JarvisError(good).message == good
    # Secret-shaped phrase still classifies by phrase, text judged.
    out = et.classify_error(Exception("invalid api key sk-SECRET123"), "p")
    assert out.status_code == 401 and "SECRET123" not in str(out)


def test_shadow_severity_reads_true_word():
    for raw, want in (("【high】", "high"), ("h1gh", "high"),
                      ("severity:high", "high"),
                      ("ErrorSeverity.HIGH", "high"),
                      ("high。", "high"), ("critica1", "critical"),
                      ("LOW", "low"), ("garbage", "medium"),
                      ("false", "medium")):
        assert et.JarvisError("x", severity=raw).severity == want, raw


def test_evil_str_subclass_never_crashes_or_fabricates():
    assert et.JarvisError(EvilStr("hello")).message == "服务内部错误"
    assert et.JarvisError("x", severity=EvilStr("high")).severity == "medium"
    assert et.JarvisError("x", severity=FakeStr("low")).severity == "medium"

    class Kind(Exception):
        upstream_kind = EvilStr("rate_limited")

    out = et.classify_error(Kind("boom"), "p")
    assert isinstance(out, et.ProviderError)
    assert not isinstance(out, et.ProviderRateLimitError)


def test_giant_retry_after_never_crashes():
    assert et.ProviderRateLimitError("p", 10 ** 400).retry_after is None
    assert et.ProviderRateLimitError("p", 30).retry_after == 30
    assert et.ProviderRateLimitError("p", 0).retry_after is None


def test_shadow_kind_reads_true_word():
    class E(Exception):
        pass

    for raw in ("RATE_LIMITED", "rate-limited", "【rate_limited】",
                "rate_1imited", "kind:rate_limited",
                " rate_limited "):
        exc = E("boom")
        exc.upstream_kind = raw
        exc.retry_after = 30
        out = et.classify_error(exc, "p")
        assert isinstance(out, et.ProviderRateLimitError), raw
        assert out.retry_after == 30
    exc = E("boom")
    exc.upstream_kind = "【quota_exhausted】"
    assert et.classify_error(exc, "p").status_code == 402
    exc = E("boom")
    exc.upstream_kind = "server_error"
    out = et.classify_error(exc, "p")
    assert isinstance(out, et.ProviderAPIError)


def test_classify_phrase_negation_and_substring():
    for msg in ("not a rate limit issue", "connectionless protocol",
                "this is not unauthorized", "rate limiting is disabled"):
        out = et.classify_error(Exception(msg), "p")
        assert isinstance(out, et.ProviderError), msg
        assert not isinstance(out, et.ProviderRateLimitError), msg
        assert getattr(out, "status_code", None) is None, msg
    out = et.classify_error(Exception("rate limit exceeded"), "p")
    assert isinstance(out, et.ProviderRateLimitError)
    out = et.classify_error(Exception("connection error"), "p")
    assert isinstance(out, et.ProviderAPIError)
    out = et.classify_error(Exception("model not found"), "p")
    assert out.status_code == 404
