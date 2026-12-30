"""shard42: same-second snapshot sort key must not use random suffix.

CI 52734254767 test_retention_prunes_oldest: ids[0]/ids[1] shared
the second stamp, random suffixes 309905 vs 20dc0d; full-id sort
kept the older snapshot and pruned the newer. meta_sort_key doc
says timestamp only, so same-stamp keys must tie and let the
caller's mtime tie-break decide true creation order.
"""
from src.common.snapshot_value import meta_sort_key


def test_same_stamp_random_suffix_ties():
    older = {"snapshot_id": "snap-20261230T110019Z-309905"}
    newer = {"snapshot_id": "snap-20261230T110019Z-20dc0d"}
    assert meta_sort_key(older) == meta_sort_key(newer)


def test_stamp_orders_and_garbage_last():
    old = {"snapshot_id": "snap-20261230T110019Z-ffffff"}
    new = {"snapshot_id": "snap-20261230T110020Z-000000"}
    assert meta_sort_key(new) > meta_sort_key(old)
    assert meta_sort_key({"snapshot_id": "garbage"}) == ""
    assert meta_sort_key(None) == ""
