"""mutex-check-d guards: variant punctuation, QP/entity secret, digests."""
from src.common.mutex_value import (
    clean_key_part, mutex_instance_digest, mutex_key_or_none,
    mutex_name_stem, mutex_path_key_or_none)

SECRET = "sk-" + "a" * 24
QP = "=73k-" + "a" * 24
QP2 = "sk=2D" + "a" * 24


def test_mutex_key_variant_punctuation_one_lock():
    # Ideographic dot / unicode hyphen / minus / colon variants
    # minted a second lock beside the ASCII spelling.
    assert mutex_key_or_none("alice.bob") == "alice.bob"
    assert mutex_key_or_none("alice。bob") == "alice.bob"
    assert mutex_key_or_none("alice｡bob") == "alice.bob"
    assert mutex_key_or_none("alice-bob") == "alice-bob"
    assert mutex_key_or_none("alice‐bob") == "alice-bob"
    assert mutex_key_or_none("alice−bob") == "alice-bob"
    assert mutex_key_or_none("human∶alice") == "alice"
    # Folding must not smuggle a reserved namespace past grant.
    assert mutex_key_or_none("agent∶alice") is None
    assert mutex_key_or_none("café") == "café"
    assert mutex_key_or_none("llama3:8b") == "llama3:8b"
    assert mutex_key_or_none("AT&T") == "AT&T"


def test_lease_name_qp_entity_secret_and_variant_spellings():
    # Quoted-printable secret rode verbatim into the lock filename
    # stem; entity identity rode beside the bare lease name.
    assert mutex_name_stem(QP) is None
    assert mutex_name_stem(QP2) is None
    assert mutex_name_stem("alice&ampbob") is None
    assert mutex_name_stem("alice&copybob") is None
    assert mutex_name_stem("caf&eacute;") is None
    # Variant / padding / double-space spellings are one lease.
    assert mutex_name_stem("alice。bob") == mutex_name_stem("alice.bob")
    assert mutex_name_stem("alice‐bob") == mutex_name_stem("alice-bob")
    assert mutex_name_stem("executor∶alice") == \
        mutex_name_stem("executor:alice")
    assert mutex_name_stem(" alice ") == mutex_name_stem("alice")
    assert mutex_name_stem("alice  bob") == mutex_name_stem("alice bob")
    assert mutex_name_stem("AT&T") is not None
    assert mutex_name_stem("a=20b") is not None
    assert mutex_name_stem("executor:alice") is not None


def test_clean_key_part_qp_entity_and_variant_spellings():
    assert clean_key_part(QP) is None
    assert clean_key_part(QP2) is None
    assert clean_key_part("alice&ampbob") is None
    assert clean_key_part("alice&copybob") is None
    assert clean_key_part("alice。bob") == "alice.bob"
    assert clean_key_part("alice‐bob") == "alice-bob"
    assert clean_key_part("AT&T") == "AT&T"
    assert clean_key_part("fish & chips") == "fish & chips"
    assert clean_key_part("a=20b") == "a=20b"
    assert clean_key_part("café") == "café"


def test_single_instance_digest_fullwidth_and_dot_segment():
    win = mutex_instance_digest(r"C:\Users\Alice\Data")
    assert win == mutex_instance_digest("C:／Users／Alice／Data")
    assert win == mutex_instance_digest("C：＼Users＼Alice＼Data")
    assert mutex_instance_digest("/tmp/data") == \
        mutex_instance_digest("/tmp/。/data")
    assert mutex_instance_digest("/tmp/data") == \
        mutex_instance_digest("/tmp/data/。")
    # Only OWS padding folds; an NBSP-edged directory is a
    # different directory, never merged into the plain one.
    assert mutex_instance_digest("/tmp/data") == \
        mutex_instance_digest(" /tmp/data ")
    assert mutex_instance_digest("\u00a0/tmp/data\u00a0") != \
        mutex_instance_digest("/tmp/data")
    assert mutex_instance_digest(None) is None


def test_path_key_unicode_whitespace_edge_is_distinct_file():
    assert mutex_path_key_or_none("/tmp/a.txt") == \
        mutex_path_key_or_none(" /tmp/a.txt ")
    # NBSP-edged filename is a different file: its write lock
    # must not merge into the plain file's lock.
    assert mutex_path_key_or_none("\u00a0/tmp/a.txt\u00a0") != \
        mutex_path_key_or_none("/tmp/a.txt")
    assert mutex_path_key_or_none("/tmp/x/./a.txt") == \
        mutex_path_key_or_none("/tmp/x/a.txt")
