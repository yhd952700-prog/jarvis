"""mutex-check-c guards: shadow identities, secret stems, lock-table races."""
import os
import threading

from src.common.mutex_value import (
    clean_key_part, mutex_instance_digest, mutex_key_or_none,
    mutex_name_stem, mutex_path_key_or_none, mutex_stem_or_none)

SECRET = "sk-" + "a" * 24
SPLIT = "s.k-" + "a" * 24


def test_mutex_key_shadow_second_identities():
    assert mutex_key_or_none("alice") == "alice"
    assert mutex_key_or_none("ａｌｉｃｅ") == "alice"
    assert mutex_key_or_none("human:alice") == "alice"
    assert mutex_key_or_none("café") == "café"
    assert mutex_key_or_none("llama3:8b") == "llama3:8b"
    for bad in ("agent:alice", "alice:ads", "alice::$DATA", "%61lice",
                "alice%2fbob", "CON", "con.txt", "alice\ue000",
                "al\u200bice", "alice\u202e", "\u0301alice", SECRET,
                SPLIT, ".alice", "-alice", "alice.", "a..b",
                "../alice", "alice/bob", "...", "___"):
        assert mutex_key_or_none(bad) is None, bad


def test_mutex_stem_and_name_secret_never_rides_filename():
    assert mutex_stem_or_none("lease-1") == "lease-1"
    assert mutex_stem_or_none(SECRET) is None
    assert mutex_stem_or_none(SPLIT) is None
    assert mutex_name_stem("executor:alice") is not None
    assert mutex_name_stem(SECRET) is None
    assert mutex_name_stem(SPLIT) is None
    assert mutex_name_stem("alice\ue000") is None
    # Fullwidth spelling is the same lease identity, one lock file.
    assert mutex_name_stem("ａｌｉｃｅ") == mutex_name_stem("alice")


def test_clean_key_part_shadow_secret_and_separator():
    assert clean_key_part("session-1") == "session-1"
    assert clean_key_part("ｓｅｓｓｉｏｎ-1") == "session-1"
    assert clean_key_part("café") == "café"
    for bad in (SECRET, SPLIT, "alice\ue000", "al\u200bice",
                "\u0301alice", "%61lice", "a\x00b", ""):
        assert clean_key_part(bad) is None, bad


def test_mutex_path_key_canonical_spellings_one_lock():
    base = mutex_path_key_or_none("/tmp/x/a.txt")
    assert base == mutex_path_key_or_none("/tmp/x/./a.txt")
    assert base == mutex_path_key_or_none("/tmp/x/sub/../a.txt")
    assert base == mutex_path_key_or_none("/tmp//x//a.txt")
    rel = mutex_path_key_or_none("relative/a.txt")
    assert rel == mutex_path_key_or_none("./relative/a.txt")
    assert rel == os.path.join(os.getcwd(), "relative", "a.txt")
    assert mutex_path_key_or_none("/tmp/" + "a" * 5000) is None
    assert mutex_path_key_or_none("a\x00b") is None
    assert mutex_path_key_or_none("") is None
    assert mutex_path_key_or_none(None) is None


def test_single_instance_digest_spellings_one_mutex():
    win = mutex_instance_digest(r"C:\Users\Alice\Data")
    assert win == mutex_instance_digest("C:/Users/Alice/Data")
    assert win == mutex_instance_digest("c:\\users\\alice\\data\\")
    assert win == mutex_instance_digest(r"C:\Users\Alice\.\Data")
    assert mutex_instance_digest("/tmp/Data") == \
        mutex_instance_digest("/tmp/./data/")
    assert mutex_instance_digest(None) is None
    assert mutex_instance_digest(123) is None
    assert mutex_instance_digest("") is None


def test_file_write_queue_refcount_no_split_and_path_identity():
    from src.gateway.a2a import FileWriteQueue

    queue = FileWriteQueue(timeout_seconds=0.2)
    first = queue._lock_for("/tmp/x/./a.txt")
    second = queue._lock_for("/tmp/x/a.txt")
    assert first is second
    # Holder finishing must not evict while another writer holds a
    # reference it has not yet waited on (the split-lock race).
    queue._release_ref("/tmp/x/a.txt", first)
    third = queue._lock_for("/tmp/x/sub/../a.txt")
    assert third is first
    queue._release_ref("/tmp/x/a.txt", second)
    queue._release_ref("/tmp/x/a.txt", third)
    assert queue._locks == {}
    # Concurrent writers on spelling variants serialise.
    queue = FileWriteQueue(timeout_seconds=5)
    order = []
    entered = threading.Event()
    release = threading.Event()

    def slow():
        order.append("slow-in")
        entered.set()
        release.wait(5)
        order.append("slow-out")
        return 1

    def fast():
        order.append("fast")
        return 2

    t1 = threading.Thread(
        target=lambda: queue.write_queued("/tmp/x/a.txt", slow))
    t1.start()
    assert entered.wait(5)
    t2 = threading.Thread(
        target=lambda: queue.write_queued("/tmp/x/./a.txt", fast))
    t2.start()
    t2.join(0.3)
    assert order == ["slow-in"]
    release.set()
    t1.join(5)
    t2.join(5)
    assert order == ["slow-in", "slow-out", "fast"]
    assert queue._locks == {}


def test_tus_lock_refcount_discard_never_splits():
    from src.gateway import tus_uploads as tus

    uid = "a" * 32
    first = tus._lock_for(uid)
    second = tus._lock_for(uid)
    assert first is second
    tus._discard(uid)
    third = tus._lock_for(uid)
    assert third is first
    tus._release_lock(uid, first)
    tus._release_lock(uid, second)
    tus._release_lock(uid, third)
    assert uid not in tus._locks
