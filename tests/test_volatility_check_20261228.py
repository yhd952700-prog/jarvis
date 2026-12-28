"""volatility-check guards (20261228): over-accounted volatile chains
never read healthy; HWM file never poisoned/rolled back by shape."""
import collections
import json
import logging
import threading

from src.security.hwm_counter import load_hwm, save_hwm
from src.security.persistence_health import (
    PersistenceHealth, PersistenceHealthMixin,
    resolve_persistence_health as resolve, unaccounted_loss as loss)

LOG = logging.getLogger("volatility-check-test")
LOG.disabled = True


def test_over_accounted_chain_alerts_never_healthy():
    # More buffered/evicted than written this epoch is fabrication or
    # counter rollback -- unexplained, never EXPECTED_EVICTION.
    assert resolve(2, 0, 99) is PersistenceHealth.TRUNCATED
    assert resolve(5, 0, 5, high_water_mark_at_epoch_start=5) \
        is PersistenceHealth.TRUNCATED
    assert resolve(5, 99, 1, high_water_mark_at_epoch_start=5) \
        is PersistenceHealth.TRUNCATED
    assert resolve(10, 8, 8) is PersistenceHealth.TRUNCATED
    assert resolve(-5, 0, 3) is PersistenceHealth.TRUNCATED
    assert resolve(5, 0, 5, high_water_mark_at_epoch_start=99) \
        is PersistenceHealth.TRUNCATED
    # Honest shapes preserved (incl. documented negative clamp).
    assert resolve(10, 3, 7) is PersistenceHealth.EXPECTED_EVICTION
    assert resolve(15, 0, 5, high_water_mark_at_epoch_start=10) \
        is PersistenceHealth.EXPECTED_EVICTION
    assert resolve(-1, -1, -1) is PersistenceHealth.IDLE
    assert resolve(5, 0, 0) is PersistenceHealth.DESTROYED
    # Loss magnitude matches the verdict both directions.
    assert loss(10, 0, 9) == 1
    assert loss(2, 0, 99) == 97
    assert loss(10, 8, 8) == 6


def test_hwm_load_judged_never_bool_huge_or_rolled_back(tmp_path):
    def load(text):
        p = tmp_path / "h.json"
        p.write_text(text, encoding="utf-8")
        return load_hwm(str(p), LOG)

    assert load('{"entries_ever_written": 5}') == 5
    assert load('{"entries_ever_written": true}') == 0
    assert load('{"entries_ever_written": %d}' % (10 ** 400)) == 0
    assert load('{"entries_ever_written": 5.0}') == 0
    # Duplicate keys: monotonic max, never last-write rollback.
    assert load('{"entries_ever_written": 999,'
                ' "entries_ever_written": 1}') == 999
    assert load('{"entries_ever_written": 1,'
                ' "entries_ever_written": 999}') == 999


def test_hwm_save_never_poisons_file_or_breaks_fail_open(tmp_path):
    p = str(tmp_path / "h.json")
    for garbage in (2.5, True, "9", 10 ** 400, None, {"s": "SECRET"}):
        assert save_hwm(p, garbage, threading.Lock(), LOG) is garbage \
            or save_hwm(p, garbage, threading.Lock(), LOG) == garbage
        assert load_hwm(p, LOG) == 0  # nothing poisoned onto disk
    assert save_hwm(p, 7, threading.Lock(), LOG) == 7
    assert load_hwm(p, LOG) == 7
    # Garbage current never overwrites a good counter.
    save_hwm(p, 2.5, threading.Lock(), LOG)
    assert load_hwm(p, LOG) == 7
    # Evil/None lock: telemetry fail-open, never crash audit writes.
    assert save_hwm(p, 9, object(), LOG) == 9
    assert save_hwm(p, 9, None, LOG) == 9
    assert json.loads((tmp_path / "h.json").read_text()) == \
        {"entries_ever_written": 7}


def test_mixin_only_real_ring_buffers_count_as_held():
    class M(PersistenceHealthMixin):
        _persistence_buffer_attr = "_buf"

    class EvilList(list):
        def __len__(self):
            return 3

    m = M()
    m._lock = threading.RLock()
    m._entries_ever_written = 3
    m._dropped_count = 0
    m._hwm_at_epoch_start = 0
    for buf in (EvilList(), {1, 2, 3}, frozenset([1, 2, 3]), range(3)):
        m._buf = buf
        assert m.persistence_health() is PersistenceHealth.TRUNCATED
    for buf in (collections.deque([1, 2, 3]), [1, 2, 3], (1, 2, 3)):
        m._buf = buf
        assert m.persistence_health() is PersistenceHealth.EXPECTED_EVICTION


def test_crypto_stats_snapshot_is_one_consistent_reading(tmp_path):
    from src.security.audit_logger import CryptoAuditLogger, CryptoOperation

    logger = CryptoAuditLogger(hwm_path=str(tmp_path / "h.json"))
    logger.log(CryptoOperation.KEY_GENERATE, "comp")
    logger.log(CryptoOperation.KEY_GENERATE, "comp")
    stats = logger.stats()
    assert stats["buffered_entries"] == 2
    assert stats["persistence_health"] == \
        resolve(stats["high_water_mark"], stats["dropped_count"],
                stats["buffered_entries"]).value
    assert stats["unaccounted_loss"] == 0
    assert stats["evidence_destroyed"] is False
