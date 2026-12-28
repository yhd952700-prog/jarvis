"""lease-check-e guards: residual shadow/second-identity shapes."""
from src.common import lease_value as L

SECRET = "sk-" + "a" * 24
SPLIT = "s.k-" + "a" * 24


def test_id_shadow_second_identity():
    for bad in ("alice\ue000", "\u0301alice", SPLIT, "%61lice",
                "alice%3aads", "CON", "con.txt", "alice:ads",
                "alice::$DATA", ".alice", "alice.", "-alice"):
        assert L.id_or_none(bad) is None, bad
    assert L.id_or_none("ａｌｉｃｅ") == "alice"
    assert L.id_or_none("café") == "café"
    assert L.id_or_none("jarvis:lease:") == "jarvis:lease:"
    assert L.id_or_none("localhost:2379") == "localhost:2379"
    assert L.id_or_none("llama3:8b") == "llama3:8b"
    assert L.id_or_none("host_command.submit") == "host_command.submit"
    # Holder namespace is a second identity beside the bare holder.
    assert L.redis_holder_or_none("agent:alice") is None
    assert L.redis_holder_or_none("human/alice") is None
    assert L.redis_holder_or_none("alice") == "alice"
    assert L.optional_text_or_none(SPLIT) is None
    assert L.decision_or_none("ａｃｑｕｉｒｅｄ") == "acquired"


def test_list_shadow_duplicates_fold():
    assert L.capabilities_or_none(["Admin", "admin"]) == ("Admin",)
    assert L.capabilities_or_none(["admin", "ａｄｍｉｎ"]) == ("admin",)
    assert L.id_list_or_none(["Alice", "alice", "bob"]) == ["Alice", "bob"]
    assert L.endpoint_list_or_none(
        ["localhost:2379", "LOCALHOST:2379"]) == ["localhost:2379"]


def test_mapping_sensitive_and_shadow():
    assert L.mapping_or_none({"csrf": "x"}) is None
    assert L.mapping_or_none({"jwt": "x"}) is None
    assert L.mapping_or_none({"pass_word": "x"}) is None
    assert L.mapping_or_none({"note": SPLIT}) is None
    assert L.mapping_or_none({"Holder": "a", "holder": "b"}) is None
    judged = L.mapping_or_none({"author": "alice", "x": -0.0})
    assert judged == {"author": "alice", "x": 0.0}
    assert str(judged["x"]) == "0.0"


def test_redis_counter_shadow_digits():
    for bad in ("１２３", "١٢٣", "²", "①", "+1", " 1", "1_0"):
        assert L.redis_counter_or_none(bad) is None, bad
    assert L.redis_counter_or_none("123") == 123
    assert L.redis_counter_or_none(b"123") == 123
    assert L.redis_text_or_none("alice\ue000") is None
    assert L.redis_text_or_none(SPLIT) is None
    assert L.redis_text_or_none("alice|1|") == "alice|1|"


def test_etcd_endpoint_shadow_host():
    for bad in ("my_host:2379", "localhost.:2379",
                "a" * 64 + ".local", "0x7f000001", "-host.local",
                "host-.local", "host..local"):
        assert L.etcd_endpoint_or_none(bad) is None, bad
    assert L.etcd_endpoint_or_none("localhost:2379") == ("localhost", 2379)
    assert L.etcd_endpoint_or_none("nextcloud.local") == (
        "nextcloud.local", 2379)
    assert L.etcd_endpoint_or_none("127.0.0.1:2379") == ("127.0.0.1", 2379)
    assert L.etcd_endpoint_or_none("[::1]:2379") == ("[::1]", 2379)


def test_etcd_key_value_shadow_secret():
    assert L.etcd_key_or_none("/lease/alice\ue000") is None
    assert L.etcd_key_or_none("/lease/" + SPLIT) is None
    assert L.etcd_key_or_none("/jarvis/lease/alice") == "/jarvis/lease/alice"
    assert L.etcd_value_or_none(SECRET) is None
    assert L.etcd_value_or_none(SECRET.encode()) is None
    assert L.etcd_value_or_none(SPLIT.encode()) is None
    assert L.etcd_value_or_none(b"alice|1||[]") == b"alice|1||[]"
