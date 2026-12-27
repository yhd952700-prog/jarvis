"""errorcode-check 2026-12-27 guards: error_types + registry lock/default.

Residual surface only: CodedError (error-check) and
ErrorDefinition/JarvisErrorCodeError/register_many/create_error
(definition-check) already judged, not redone.
"""
import error_types as et
from src.errors import error_codes as ec

SECRET = "SECRET123"
BOX = {"api_key": SECRET}


def test_jarvis_error_garbage_fail_closed():
    e = et.JarvisError(BOX, BOX, BOX)
    assert SECRET not in str(e) and SECRET not in e.message
    assert e.error_code == "UNKNOWN" and e.severity == "medium"
    assert len(str(et.JarvisError("x" * 200000))) <= 2100
    assert et.JarvisError("m", severity="false").severity == "medium"
    ok = et.JarvisError("boom", "MY_CODE", "high")
    assert (str(ok), ok.error_code, ok.severity) == ("boom", "MY_CODE", "high")


def test_provider_shapes_judged():
    e = et.ProviderError(BOX, BOX, BOX, BOX)
    assert SECRET not in str(e) and e.provider == "unknown"
    assert e.error_code == "PROVIDER_ERROR"
    for bad in (True, "429", 99999, BOX, 0):
        assert et.ProviderAPIError("p", "e", bad).status_code is None
    assert et.ProviderAPIError("p", "e", 429).status_code == 429
    assert SECRET not in str(et.ProviderAPIError(BOX, BOX, 500))
    for bad in (-5, BOX, float("inf"), float("nan"), True, "30"):
        assert et.ProviderRateLimitError("p", bad).retry_after is None
    assert et.ProviderRateLimitError("p", 30).retry_after == 30


def test_empty_response_shapes_judged():
    e = et.ProviderEmptyResponseError(BOX, BOX, BOX)
    assert SECRET not in str(e) and e.attempts == 1 and e.provider == "unknown"
    assert et.ProviderEmptyResponseError("p", "d", 0).attempts == 1
    ok = et.ProviderEmptyResponseError("deepseek", detail="blank", attempts=3)
    assert "deepseek" in str(ok) and "3" in str(ok) and ok.attempts == 3


def test_config_memory_shapes_judged():
    c = et.ConfigurationError(BOX, BOX)
    assert SECRET not in str(c) and c.config_key is None
    assert et.ConfigurationError("m", "api_key").config_key == "api_key"
    m = et.MemoryError(BOX, BOX)
    assert SECRET not in str(m) and m.backend == "unknown"


def test_classify_garbage_never_crashes_or_leaks():
    class Evil(Exception):
        @property
        def upstream_kind(self):
            raise RuntimeError(SECRET)

    class EvilStr(Exception):
        def __str__(self):
            raise RuntimeError(SECRET)

    for exc in (Evil("x"), EvilStr(), None, "garbage", 42):
        out = et.classify_error(exc, BOX)
        assert isinstance(out, et.ProviderError) and SECRET not in str(out)

    class Kind(Exception):
        upstream_kind = "rate_limited"
        retry_after = BOX

    out = et.classify_error(Kind("x"), "p")
    assert isinstance(out, et.ProviderRateLimitError) and out.retry_after is None

    class BoolStatus(Exception):
        status_code = True

    out = et.classify_error(BoolStatus("x"), "p")
    assert getattr(out, "status_code", None) is None

    out = et.classify_error(Exception("invalid api key sk-" + SECRET), "p")
    assert SECRET not in str(out) and out.status_code == 401
    out = et.classify_error(TimeoutError("x"), "p")
    assert isinstance(out, et.ProviderAPIError)


def test_registry_tampered_lock_never_crashes():
    r = ec.ErrorCodeRegistry()
    r.register(ec.ErrorDefinition(
        code="MY_CODE", category=ec.ErrorCategory.SYSTEM,
        severity=ec.ErrorSeverity.HIGH))
    r._lock = "garbage"
    assert r.get("MY_CODE") is not None
    assert r.has("MY_CODE") is True
    assert r.count == 1
    assert r.list_codes() == ["MY_CODE"]
    assert r.unregister("MY_CODE") is True


def test_default_registry_tampered_rebuilds(monkeypatch):
    monkeypatch.setattr(ec, "_default_registry", "garbage")
    reg = ec.get_default_registry()
    assert isinstance(reg, ec.ErrorCodeRegistry) and reg.count > 0
    monkeypatch.setattr(ec, "_registry_lock", "garbage")
    monkeypatch.setattr(ec, "_default_registry", None)
    reg = ec.get_default_registry()
    assert isinstance(reg, ec.ErrorCodeRegistry) and reg.count > 0
