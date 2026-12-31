"""version-check e guards: local-segment second identity + dataversion."""
from src.common.version_value import judged_version_text


def test_local_segment_labelled_namespace_reserved_refused():
    for bad in (
            "1.0+bank.account.123456789",
            "1.0+teacher.account.alice",
            "1.0+account.alice",
            "1.0+tenant.alice",
            "1.0+team.nu11",
            "1.0+null",
            "1.0+global.legacy"):
        assert judged_version_text(bad) is None, bad
    for good in ("1.0+build.42", "1.0+ubuntu.1", "1.0+alice.bob",
                 "1.0", "1.0a1"):
        assert judged_version_text(good) == good, good


def test_target_data_schema_judged_no_crash():
    from src.upgrade.dataversion import (
        DATA_SCHEMA_VERSION, target_data_schema)
    assert target_data_schema(
        None, release_version="1.0",
        current_version="9" * 5000 + ".0") == 1
    assert target_data_schema(
        None, release_version="1.0+bank.account.123456789",
        current_version="2.0") == 1
    assert target_data_schema(
        None, release_version="2.0",
        current_version="1.0") == DATA_SCHEMA_VERSION
    assert target_data_schema(
        None, release_version="1.0", current_version="2.0") == 1
