"""etcd-check 20261227 guards: garbage stock/replies fail closed."""
import pytest

from src.distribution.coordination import (
    CoordinationUnavailableError, EtcdLease, _EtcdHttpAdapter)

SECRET = "sk-" + "A" * 40
KEY = "jarvis:lease:n1"


class _Fake:
    def __init__(self, store=None, **kw):
        self.store = store or {}
        self.kw = kw

    def ping(self):
        return self.kw.get("ping", True)

    def get(self, k):
        return self.store.get(k)

    def version(self, k):
        return self.kw.get("version", 1 if k in self.store else 0)

    def grant_ttl(self, ttl):
        return self.kw.get("grant", 7)

    def put(self, k, v, lease_id=None):
        self.store[k] = v

    def delete(self, k):
        self.store.pop(k, None)

    def cas_version(self, k, ver, v, lease_id=None):
        if "cas" in self.kw:
            return self.kw["cas"]
        self.store[k] = v
        return True

    def cas_absent(self, k, v, lease_id=None):
        if "cas" in self.kw:
            return self.kw["cas"]
        if k in self.store:
            return False
        self.store[k] = v
        return True

    def get_prefix(self, p):
        return self.kw.get(
            "prefix_items",
            {k: v for k, v in self.store.items() if k.startswith(p)})


def _lease(store=None, **kw):
    lease = EtcdLease(name="n1", client=_Fake(store, **kw))
    lease.connect()
    return lease


def test_garbage_stock_row_reads_free_never_crashes_or_rides():
    for raw in (b"owner|garbage||[]", b"owner|-5||[]",
                b"owner|99999999999999999999999||[]",
                b"owner|1|garbage|[]", b"owner|1||notjson",
                b'owner|1||"admin"', b'owner|1||{"admin":1}',
                ('owner|1||["' + SECRET + '"]').encode(),
                (SECRET + "|1||[]").encode(), b"\xff\xfe|1||[]"):
        lease = _lease({KEY: raw})
        view = lease.current()
        assert view.state == "free" and view.holder is None
        assert lease.validate("owner", 1) is False
        assert lease.renew("owner", 1, 30) is None
        assert lease.release("owner", 1) is False
    good = _lease({KEY: b'owner|3|2|["read"]', KEY + ":epoch": b"4"})
    view = good.current()
    assert (view.state, view.holder, int(view.token), view.era,
            view.granted_capabilities, view.epoch) == (
                "held", "owner", 3, 2, ("read",), 4)


def test_garbage_counter_epoch_token_fail_closed():
    for raw in (b"garbage", b"-3", b"1.5",
                b"99999999999999999999999"):
        lease = _lease({KEY + ":epoch": raw})
        assert lease.current().state == "free"
        with pytest.raises(CoordinationUnavailableError):
            lease.current_epoch()
        with pytest.raises(CoordinationUnavailableError):
            lease.force_new_era()
        tok = _lease({"jarvis:lease:__global_token__": raw})
        with pytest.raises(CoordinationUnavailableError):
            tok.acquire("owner")


def test_garbage_replies_never_read_success():
    with pytest.raises(CoordinationUnavailableError):
        _lease(ping="false")
    with pytest.raises(CoordinationUnavailableError):
        _lease(cas="false").consume("ex", 1, "corr1")
    with pytest.raises(CoordinationUnavailableError):
        _lease(cas="false").acquire("owner")
    with pytest.raises(CoordinationUnavailableError):
        _lease({KEY: b"owner|1||[]"}, cas="false").renew("owner", 1, 30)
    with pytest.raises(CoordinationUnavailableError):
        _lease(grant="false").acquire("owner")
    with pytest.raises(CoordinationUnavailableError):
        _lease(version="false").acquire("owner")
    # Real flow still works end to end.
    lease = _lease()
    ok, token = lease.acquire("owner", granted_capabilities=["read"])
    assert ok and lease.validate("owner", token)
    lease.consume("ex", token, "corr1")
    with pytest.raises(ValueError):
        lease.consume("ex", token, "corr1")


def test_count_live_and_endpoint_shapes():
    with pytest.raises(CoordinationUnavailableError):
        _lease().count_live(prefix=["x"])
    with pytest.raises(CoordinationUnavailableError):
        _lease().count_live(prefix=SECRET)
    lease = _lease(prefix_items={
        123: b"1", "other:lease": b"1", "jarvis:lease:zz": b"1",
        "jarvis:lease:consumed:x": b"1"})
    assert lease.count_live() == 1
    for bad in (["host:garbage"], ["host:99999"], ["http://h:2379"],
                ["user@host:2379"]):
        with pytest.raises(ValueError):
            EtcdLease(endpoints=bad)
    assert EtcdLease(endpoints=["[::1]:2379"])._endpoints == ["[::1]:2379"]


def test_adapter_garbage_envelope_and_no_echo():
    def adapter(resp):
        a = _EtcdHttpAdapter("http://localhost:2379")
        a._post = lambda path, payload: resp
        return a

    for resp in ({"kvs": "garbage"}, {"kvs": [123]},
                 {"kvs": [{"value": 123}]},
                 {"kvs": [{"value": "!!!notb64!!!"}]},
                 {"kvs": [{"key": "Lw==", "value": "QQ=="}]}):
        with pytest.raises(CoordinationUnavailableError):
            adapter(resp).get("k")
    assert adapter({"kvs": [{"key": "aw==", "value": "dg=="}]}).get("k") == b"v"
    assert adapter({}).get("missing") is None
    for bad_url in ("file:///etc/passwd",
                    "http://user:" + SECRET + "@h:2379", ["x"]):
        with pytest.raises(ValueError):
            _EtcdHttpAdapter(bad_url)
    with pytest.raises(ValueError):
        _EtcdHttpAdapter("http://localhost:2379",
                         connect_timeout=float("nan"))
    with pytest.raises(CoordinationUnavailableError):
        adapter({}).put(["x"], b"v")

    a = _EtcdHttpAdapter("http://localhost:2379")

    class _Resp:
        status_code = 500
        text = "boom " + SECRET

        def json(self):
            return {}

    class _Client:
        def post(self, *args, **kw):
            return _Resp()

    a._client = _Client()
    with pytest.raises(CoordinationUnavailableError) as caught:
        a.get("k")
    assert SECRET not in str(caught.value)
