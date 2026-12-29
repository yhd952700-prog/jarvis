"""etcd-check-c 20261228 guards: error/synonym envelopes fail closed."""
import base64

import pytest

from src.common import lease_value as L
from src.distribution.coordination import (
    CoordinationUnavailableError, _EtcdHttpAdapter)


def _b64(text):
    return base64.b64encode(text.encode()).decode()


def test_etcd_error_envelope_not_absence():
    for bad in ({"code": 14, "message": "unavailable"},
                {"error": "down"}, {"Error": "down", "kvs": []},
                {"CODE": 14, "kvs": [], "count": 0},
                {"rows": []}, {"keys": []}, {"items": []},
                {"kvs": [], "count": 0, "api_key": "sk-x"}):
        assert L.etcd_kvs_or_none(bad) is None, bad
        assert L.etcd_version_or_none(
            bad, "jarvis:lease:alice") is None, bad
    # Real gateway shape: header + canonical text count.
    ok = {"header": {"revision": "5"}, "count": "1", "kvs": [
        {"key": _b64("jarvis:lease:a"), "value": _b64("alice|1||[]"),
         "version": "3", "create_revision": "4",
         "mod_revision": "5", "lease": "0"}]}
    assert L.etcd_kvs_or_none(ok) == [
        ("jarvis:lease:a", b"alice|1||[]")]
    assert L.etcd_kvs_or_none(
        {"header": {"revision": "5"}, "count": "0"}) == []


def test_etcd_version_envelope_consistency():
    row = {"key": _b64("jarvis:lease:alice"), "version": "3"}
    for bad in ({"kvs": [row], "more": True},
                {"kvs": [row], "count": 99},
                {"kvs": [row], "count": "99"},
                {"kvs": [], "count": "5"},
                {"kvs": [dict(row, api_key="sk-x")]}):
        assert L.etcd_version_or_none(
            bad, "jarvis:lease:alice") is None, bad
    assert L.etcd_version_or_none(
        {"header": {"revision": "5"}, "kvs": [row], "count": "1"},
        "jarvis:lease:alice") == 3


def test_etcd_item_extra_fields_judged():
    base = {"key": _b64("jarvis:lease:a"),
            "value": _b64("alice|1||[]")}
    for extra in ({"api_key": "sk-x"}, {"version": "garbage"},
                  {"lease": "garbage"}, {"mod_revision": -5},
                  {"create_revision": "01"}):
        assert L.etcd_kvs_or_none(
            {"kvs": [dict(base, **extra)], "count": 1}) is None, extra


def test_etcd_adapter_error_reply_fails_closed():
    adapter = _EtcdHttpAdapter("http://localhost:2379")
    adapter._post = lambda p, pl: {"code": 14, "message": "down"}
    assert adapter.ping() is False
    with pytest.raises(CoordinationUnavailableError):
        adapter.put("jarvis:lease:alice", b"x")
    with pytest.raises(CoordinationUnavailableError):
        adapter.delete("jarvis:lease:alice")
    with pytest.raises(CoordinationUnavailableError):
        adapter.grant_ttl(30)
    adapter._post = lambda p, pl: {
        "code": 14, "message": "down", "succeeded": True}
    with pytest.raises(CoordinationUnavailableError):
        adapter.cas_absent("jarvis:lease:alice", b"x")
    adapter._post = lambda p, pl: {"id": "123", "ID": "456"}
    with pytest.raises(CoordinationUnavailableError):
        adapter.grant_ttl(30)
    adapter._post = lambda p, pl: {"Succeeded": True}
    with pytest.raises(CoordinationUnavailableError):
        adapter.cas_absent("jarvis:lease:alice", b"x")
    adapter._post = lambda p, pl: {"header": {"revision": "5"}}
    assert adapter.ping() is True
    adapter.put("jarvis:lease:alice", b"x")


def test_etcd_endpoint_zone_and_v4_mapped():
    for bad in ("[fe80::1%eth0]:2379", "[::ffff:127.0.0.1]:2379",
                "[::127.0.0.1]:2379"):
        assert L.etcd_endpoint_or_none(bad) is None, bad
    assert L.etcd_endpoint_or_none("[::1]:2379") == ("[::1]", 2379)
    assert L.etcd_endpoint_or_none(
        "[2001:db8::1]:2379") == ("[2001:db8::1]", 2379)
