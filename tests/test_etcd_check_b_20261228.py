"""etcd-check-b 20261228 guards: shadow keys/envelopes fail closed."""
import base64

import pytest

from src.common import lease_value as L
from src.distribution.coordination import (
    CoordinationUnavailableError, EtcdLease, _EtcdHttpAdapter)


def _b64(text):
    return base64.b64encode(text.encode()).decode()


def test_etcd_key_second_identity():
    for bad in ("jarvis%3alease%3aalice", "jarvis:lease:alice%2fbob",
                "ｊａｒｖｉｓ:lease:alice", "jarvis:lease:alice:ads",
                "jarvis:lease:alice::$DATA", "jarvis:lease:CON",
                "jarvis:lease:alice.", "jarvis:lease:alice ",
                "jarvis:lease:../alice", "jarvis:lease:./alice"):
        assert L.etcd_key_or_none(bad) is None, bad
    for good in ("jarvis:lease:alice", "jarvis:lease:",
                 "/jarvis/lease/alice", "__jarvis_ping__",
                 "jarvis:lease:café", "jarvis:lease:100%"):
        assert L.etcd_key_or_none(good) == good, good


def test_etcd_kvs_duplicate_and_count():
    dup = {"kvs": [
        {"key": _b64("jarvis:lease:a"), "value": _b64("alice|1||[]")},
        {"key": _b64("jarvis:lease:a"), "value": _b64("mallory|2||[]")}]}
    assert L.etcd_kvs_or_none(dup) is None
    assert L.etcd_kvs_or_none({"count": "999", "kvs": []}) is None
    assert L.etcd_kvs_or_none({"count": 1, "kvs": []}) is None
    assert L.etcd_kvs_or_none({"more": True, "kvs": []}) is None
    assert L.etcd_kvs_or_none({"more": "false", "kvs": []}) is None
    ok = {"count": "1", "kvs": [
        {"key": _b64("jarvis:lease:a"), "value": _b64("alice|1||[]")}]}
    assert L.etcd_kvs_or_none(ok) == [("jarvis:lease:a", b"alice|1||[]")]
    assert L.etcd_kvs_or_none({"count": "0", "kvs": []}) == []


def test_etcd_version_other_key():
    adapter = _EtcdHttpAdapter("http://localhost:2379")
    adapter._post = lambda p, pl: {"kvs": [
        {"key": _b64("other:key"), "value": _b64("x"), "version": "7"}]}
    with pytest.raises(CoordinationUnavailableError):
        adapter.version("jarvis:lease:alice")
    adapter._post = lambda p, pl: {"kvs": [
        {"key": _b64("jarvis:lease:alice"), "version": "7"},
        {"key": _b64("jarvis:lease:bob"), "version": "9"}]}
    with pytest.raises(CoordinationUnavailableError):
        adapter.version("jarvis:lease:alice")
    adapter._post = lambda p, pl: {"kvs": [
        {"key": _b64("jarvis:lease:alice"), "version": "7"}]}
    assert adapter.version("jarvis:lease:alice") == 7
    adapter._post = lambda p, pl: {}
    assert adapter.version("jarvis:lease:alice") == 0


def test_etcd_count_live_shadow_exclusions():
    class _Fake:
        def ping(self):
            return True

        def get_prefix(self, prefix):
            return {
                "jarvis:lease:alice": b"x",
                "jarvis:lease:alice:CAPS": b"x",
                "jarvis:lease:alice:EPOCH": b"x",
                "jarvis:lease:__GLOBAL_TOKEN__": b"x",
                "jarvis:lease:CONSUMED:alice:1:c1": b"x",
                "jarvis:lease:alice:ads": b"x",
                "jarvis:lease:CON": b"x",
            }

    lease = EtcdLease("alice", client=_Fake())
    lease.connect()
    assert lease.count_live() == 1


def test_etcd_host_shadow_spellings():
    for bad in ("http://localhost.:2379", "http://0x7f000001:2379",
                "http://0177.0.0.1:2379", "http://2130706433:2379",
                "http://ｌｏｃａｌｈｏｓｔ:2379",
                "http://my_host:2379"):
        assert L.etcd_base_url_or_none(bad) is None, bad
    assert L.etcd_base_url_or_none(
        "HTTP://LOCALHOST:2379") == "http://localhost:2379"
    assert L.etcd_base_url_or_none(
        "https://etcd.example.com:2379/prefix") == \
        "https://etcd.example.com:2379/prefix"
    assert L.etcd_base_url_or_none("http://127.0.0.1:2379") == \
        "http://127.0.0.1:2379"
    assert L.etcd_base_url_or_none("http://[::1]:2379") == \
        "http://[::1]:2379"
    for bad in ("[::ffff:999.1.1.1]:2379", "[1:2:3:4:5:6:7:8:9]:2379",
                "[12345::]:2379", "0177.0.0.1:2379",
                "2130706433:2379"):
        assert L.etcd_endpoint_or_none(bad) is None, bad
    assert L.etcd_endpoint_or_none("LOCALHOST:2379") == \
        ("localhost", 2379)
    assert L.etcd_endpoint_or_none("[::1]:2379") == ("[::1]", 2379)
    assert L.etcd_endpoint_or_none("127.0.0.1:2379") == \
        ("127.0.0.1", 2379)
