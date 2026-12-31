"""lease-check-f guards: entity/injection/QP/filler residual shapes."""
import base64

from src.common import lease_value as L

QP_SECRET = "=73k-" + "a" * 24


def test_id_entity_injection_second_identity():
    for bad in ("alice&ampbob", "alice&copybob", "caf&eacute;",
                "alice&#97;bob", "alice;bob", "alice|bob",
                "alice,bob", "alice?bob", "alice#bob",
                "alice\u3002bob", "alice\u2010bob", "alice\u00b7bob",
                "=61lice", "alice=20bob", QP_SECRET,
                "sk=2D" + "a" * 24, "\u1d00lice",
                "\U0001f1e6lice", "alice\u3164bob",
                "alice\u2800bob", "alice\ufffcbob"):
        assert L.id_or_none(bad) is None, bad
        assert L.redis_holder_or_none(bad) is None, bad
    assert L.id_or_none("AT&T") == "AT&T"
    assert L.id_or_none("café") == "café"
    assert L.id_or_none("alice.bob") == "alice.bob"
    assert L.id_or_none("mary-ann") == "mary-ann"
    assert L.id_or_none("jarvis:lease:") == "jarvis:lease:"
    assert L.id_or_none("read:all") == "read:all"
    assert L.capabilities_or_none(["read", "re&#97;d"]) is None
    assert L.etcd_row_or_none(
        'alice|5|1|["re&#97;d"]') is None
    assert L.etcd_row_or_none(
        'alice|5|1|["' + QP_SECRET + '"]') is None


def test_text_filler_and_qp_secret():
    assert L.optional_text_or_none(QP_SECRET) is None
    assert L.optional_text_or_none("/tmp/" + QP_SECRET) is None
    assert L.optional_text_or_none("\u3164\u3164") is None
    assert L.optional_text_or_none("alice\u3164bob") is None
    assert L.optional_text_or_none("alice&ampbob") is None
    assert L.optional_text_or_none("/tmp/lease") == "/tmp/lease"
    assert L.optional_text_or_none("fish & chips") == "fish & chips"
    assert L.redis_text_or_none(QP_SECRET) is None
    assert L.etcd_value_or_none(QP_SECRET.encode()) is None
    assert L.etcd_base_url_or_none(
        "http://localhost:2379/" + QP_SECRET) is None
    assert L.etcd_base_url_or_none(
        "http://localhost:2379") == "http://localhost:2379"


def test_mapping_shadow_encoded_keys_and_synonyms():
    assert L.mapping_or_none({"name": "a", "n&#97;me": "b"}) is None
    assert L.mapping_or_none({"n&#97;me": "b"}) is None
    assert L.mapping_or_none({"n=61me": "b"}) is None
    assert L.mapping_or_none({"database_url": "postgres://x"}) is None
    assert L.mapping_or_none({"connection_string": "x"}) is None
    assert L.mapping_or_none({"note": QP_SECRET}) is None
    assert L.mapping_or_none({"note": "alice\u3164bob"}) is None
    assert L.mapping_or_none({"note": "alice&ampbob"}) is None
    assert L.mapping_or_none({"author": "alice"}) == {"author": "alice"}
    assert L.mapping_or_none({"note": "a=20b"}) == {"note": "a=20b"}


def test_etcd_key_entity_injection():
    for bad in ("jarvis/lease/alice&ampbob", "jarvis/lease/alice;bob",
                "jarvis/lease/alice|bob", "jarvis/lease/alice?bob",
                "jarvis/lease/alice\u3002bob",
                "jarvis/lease/=61lice",
                "jarvis/lease/" + QP_SECRET):
        assert L.etcd_key_or_none(bad) is None, bad
    assert L.etcd_key_or_none(
        "/jarvis/lease/alice") == "/jarvis/lease/alice"
    assert L.etcd_key_or_none(
        "jarvis:lease:alice") == "jarvis:lease:alice"


def _b64(text):
    return base64.b64encode(text.encode()).decode()


def test_etcd_kvs_shadow_envelope():
    row = {"key": _b64("jarvis/lease/alice"),
           "value": _b64("alice|5|1|[]")}
    assert L.etcd_kvs_or_none({"kvs": [row], "count": 1}) == [
        ("jarvis/lease/alice", b"alice|5|1|[]")]
    # Shadow envelope keys hid truncation/count mismatch.
    assert L.etcd_kvs_or_none({"kvs": [row], "More": True}) is None
    assert L.etcd_kvs_or_none({"kvs": [row], "Count": 99}) is None
    # etcd-check-c: count is proto3 int64 text on the real
    # gateway; canonical "1" reads true, garbage text refuses.
    assert L.etcd_kvs_or_none({"kvs": [row], "count": "1"}) == [
        ("jarvis/lease/alice", b"alice|5|1|[]")]
    assert L.etcd_kvs_or_none({"kvs": [row], "count": "01"}) is None
    assert L.etcd_kvs_or_none({"kvs": [row], "count": " 1"}) is None
    shadow_value = {"key": _b64("jarvis/lease/alice"),
                    "Value": _b64("mallory|9|1|[]")}
    assert L.etcd_kvs_or_none({"kvs": [shadow_value]}) is None
    # Shadow kvs key read as absence (version 0) beside the row.
    version_row = {"key": _b64("jarvis/lease/alice"), "version": "3"}
    assert L.etcd_version_or_none(
        {"kvs": [version_row]}, "jarvis/lease/alice") == 3
    assert L.etcd_version_or_none(
        {"Kvs": [version_row]}, "jarvis/lease/alice") is None


def test_redis_counter_negative_zero():
    assert L.redis_counter_or_none("-0") is None
    assert L.redis_counter_or_none("-1") is None
    assert L.redis_counter_or_none("0") == 0
    assert L.etcd_counter_or_none("-0") is None
