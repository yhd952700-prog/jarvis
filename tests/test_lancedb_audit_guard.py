from src.common.vector_value import (
    judged_table_version,
    table_version_may_read,
)


def test_pinned_version_reads_read_only_when_older():
    judged = judged_table_version(3, latest_version=5, reproducible=True)
    assert judged == {"version": 3, "pinned": True, "read_only": True}
    assert judged_table_version(
        5, latest_version=5, reproducible=True)["read_only"] is False
    assert table_version_may_read(3, latest_version=5, reproducible=True)


def test_latest_is_never_a_reproducible_pin():
    assert judged_table_version(
        "latest", latest_version=5, reproducible=True) is None
    judged = judged_table_version(
        "latest", latest_version=5, reproducible=False)
    assert judged == {"version": 5, "pinned": False, "read_only": False}


def test_tag_must_resolve_to_a_real_version():
    judged = judged_table_version(
        "tag:train-v1", latest_version=5, reproducible=True, tag_version=3)
    assert judged["version"] == 3 and judged["pinned"] is True
    assert judged_table_version(
        "tag:train-v1", latest_version=5, reproducible=True) is None
    assert judged_table_version(
        "tag:train-v1", latest_version=5, reproducible=True,
        tag_version=6) is None
    assert judged_table_version(
        "tag:", latest_version=5, reproducible=True, tag_version=3) is None


def test_garbage_and_future_versions_never_read():
    for bad in (0, 6, -1, True, "3", "Latest", "", None, 3.0, []):
        assert judged_table_version(
            bad, latest_version=5, reproducible=False) is None
    assert judged_table_version(
        3, latest_version=True, reproducible=True) is None
    assert judged_table_version(
        3, latest_version=5, reproducible="yes") is None
    assert table_version_may_read(
        "latest", latest_version=5, reproducible=True) is False
