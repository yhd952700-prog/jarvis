"""Failover-check-b guards (20261227): failover_value residual
exact/secret/unbounded shapes. Evil subclasses must not forge
endpoint identity, secret/bidi text must not ride notices/ledger,
giant ints must not crash, metadata must be a bounded plain copy.
"""
SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self):
        return "admin"


class EvilInt(int):
    def __lt__(self, other):
        return False

    def __gt__(self, other):
        return False

    def __float__(self):
        return 999.0


class EvilFloat(float):
    def __float__(self):
        return 999.0


class EvilDict(dict):
    def items(self):
        return [("admin", "x")]


def test_text_shapes_exact_secret_unsafe():
    from src.common import failover_value as fv

    assert fv.endpoint_id(EvilStr("junk")) == ""
    assert fv.endpoint_id(SECRET) == ""
    assert fv.endpoint_id("e\u202egnp") == ""
    assert fv.endpoint_id("e1") == "e1"
    assert fv.model_id(SECRET) == ""
    assert fv.provider_name(SECRET) == ""
    assert fv.region(SECRET) == "default"
    assert fv.served_owner(SECRET) == ""
    assert fv.kind_text(SECRET) == ""
    assert fv.known_reason(SECRET) is None
    assert fv.known_reason("rate_limit") == "rate_limit"
    assert fv.cancel_mode(SECRET) == "client_disconnected"
    assert fv.request_key(SECRET) == ""
    assert fv.detail_text("err " + SECRET) == ""
    assert "\u202e" not in fv.detail_text("err\u202e x")
    assert fv.detail_text("hello", "x") == "hello"
    assert fv.detail_text("hello world", 5) == "hello"
    # Giant padding rejected on raw length, not strip-scanned.
    assert fv.endpoint_id(" " * 200000 + "e1") == ""


def test_numeric_shapes_exact_bounded():
    from src.common import failover_value as fv

    assert fv.status_code(EvilInt(99999)) is None
    assert fv.status_code(401) == 401
    assert fv.retry_after(10 ** 400) is None
    assert fv.retry_after(EvilFloat(1.0)) is None
    assert fv.retry_after(2.5) == 2.5
    assert fv.latency_ms(10 ** 400) == 0.0
    assert fv.timestamp(10 ** 400) == 0.0
    assert fv.timestamp(1e308) <= 253402300799.0
    assert fv.weight(EvilInt(10 ** 30)) == 100
    assert fv.count(EvilInt(-5)) == 0
    assert fv.count(7) == 7
    assert fv.threshold("x", SECRET) == 1
    assert fv.threshold("x", 3) == 3
    assert fv.threshold(EvilInt(3), 5) == 5
    assert fv.seconds("x", SECRET) == 0.01
    assert fv.seconds(10 ** 400, 30.0) == 30.0
    assert fv.seconds(5.0, 30.0, EvilFloat(0.01), EvilFloat(10)) == 5.0
    assert fv.seconds(5.0, 30.0) == 5.0


def test_fingerprint_and_cancel_token():
    from src.common import failover_value as fv

    assert fv.fingerprint_part(EvilStr("k")) == ""
    assert fv.fingerprint_part("x" * 100000) == ""
    assert fv.fingerprint_part(SECRET) == SECRET  # equality-only, internal

    class Tok:
        @property
        def cancelled(self):
            raise RuntimeError(SECRET)

    assert fv.is_cancelled(Tok()) is False

    class Tok2:
        cancelled = True

    assert fv.is_cancelled(Tok2()) is True
    assert fv.is_cancelled(None) is False


def test_metadata_bounded_plain_copy():
    from src.common import failover_value as fv

    assert fv.metadata(EvilDict(a=1)) == {}
    out = fv.metadata({
        "api_key": SECRET, "apiKey": SECRET, "note": SECRET,
        "region": "us", "nested": {"password": SECRET, "tier": "gold"},
        "huge": "y" * 100000, "evil": EvilStr("v"), "n": EvilInt(3),
        "lst": [1, SECRET, "ok"],
    })
    assert SECRET not in repr(out)
    assert out["region"] == "us"
    assert out["nested"] == {"tier": "gold"}
    assert "huge" not in out and "evil" not in out and "n" not in out
    assert out["lst"] == [1, "ok"]
    total = sum(len(v) for v in fv.metadata(
        {str(i): "y" * 100000 for i in range(100)}).values()
        if isinstance(v, str))
    assert total <= 65536


def test_health_transition_judged():
    from src.common import failover_value as fv

    assert fv.health_transition("healthy", "false", 1, 0, 3, 2) == "degraded"
    assert fv.health_transition("healthy", True, 0, 1, 3, 2) == "healthy"
    assert fv.health_transition("unhealthy", True, 0, 1, 3, 2) == "unhealthy"
    assert fv.health_transition("unhealthy", True, 0, 1, "x", "y") == "unhealthy"
    assert fv.health_transition(EvilStr("unhealthy"), True, 0, 1, 3, 2) == "healthy"
    assert fv.health_transition("healthy", False, EvilInt(99), 0, 3, 2) == "degraded"
    assert fv.health_transition("healthy", False, 3, 0, 3, 2) == "unhealthy"


def test_consumers_do_not_ride_secret():
    from src.ai.providers import ProviderHTTPError
    from src.model_gateway.load_balancer import ModelEndpoint

    pe = ProviderHTTPError("m", status_code=401,
                           upstream_detail="err " + SECRET,
                           upstream_kind=SECRET)
    assert SECRET not in pe.upstream_detail
    assert pe.upstream_kind is None
    ep = ModelEndpoint(endpoint_id=SECRET, model_id=SECRET,
                       metadata={"api_key": SECRET, "region": "us"})
    assert ep.endpoint_id != SECRET
    assert ep.model_id == ""
    assert ep.metadata == {"region": "us"}
