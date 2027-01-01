"""CI shard25 (run 53184780013): generated artifact path
randomly refused by the upgrade ledger.

The downloader writes to an mkdtemp dir
(``jarvis-upgrade-download-<pid>-<8 random>``); judging the
whole artifact path compacted across ``/`` fabricated a
long token that the secret/PII battery randomly read as
secret-shaped (measured 1/300 random tails, e.g.
``e7UQqPmk``), so ``ledger.record`` raised "升级账本字段无效"
for a download that had already verified, and the stored
path read back as None.  Exact generated shapes are masked
before judging (generated-id precedent); a real secret in
or beside a generated segment still refuses.
"""
from src.common.ledger_value import (
    ledger_detail_or_none, ledger_path_or_none,
    ledger_reason_text, stored_text_or_none)
from src.upgrade.ledger import UpgradeLedger

# Random tail measured to refuse before the fix.
GENERATED = (
    "/tmp/jarvis-upgrade-download-12345-e7UQqPmk"
    "/jarvis-0.2.0.zip")
SECRET = "sk-" + "A1b2C3d4" * 6


def test_generated_artifact_path_accepted_and_read_back():
    assert ledger_path_or_none(GENERATED) == GENERATED
    assert stored_text_or_none(GENERATED) == GENERATED
    assert ledger_detail_or_none({"path": GENERATED}) == {
        "path": GENERATED}
    assert ledger_reason_text(
        f"failed at {GENERATED}") is not None
    for path in (
            "/tmp/jarvis-upgrade-stage-12345-e7UQqPmk"
            "/jarvis-0.2.0.zip",
            "/tmp/jarvis-selfcheck-12345-e7UQqPmk/state.json",
            "20270101T123456Z-e7a1b2c3",
            "/tmp/pytest-of-runner/pytest-12"
            "/test_http_source_real_manifest0/app"
            "/jarvis-0.2.0.zip"):
        assert ledger_path_or_none(path) == path
        assert stored_text_or_none(path) == path


def test_ledger_record_roundtrip_generated_path(tmp_path):
    ledger = UpgradeLedger(tmp_path / "upgrade.db")
    try:
        record = ledger.record(
            kind="download", status="verified",
            to_version="0.2.0", artifact_path=GENERATED,
            backup_id="20270101T123456Z-e7a1b2c3")
    finally:
        ledger.close()
    assert record["artifact_path"] == GENERATED
    assert record["backup_id"] == "20270101T123456Z-e7a1b2c3"


def test_real_secret_path_still_refused():
    for path in (
            f"/tmp/{SECRET}/jarvis-0.2.0.zip",
            "/tmp/jarvis-upgrade-download-12345-e7UQqPmk"
            f"/{SECRET}.zip",
            # 9-char tail is not the generated shape.
            "/tmp/jarvis-upgrade-download-12345-e7UQqPmkX"
            "/jarvis-0.2.0.zip",
            "docs/magic_link-abc123.txt"):
        assert ledger_path_or_none(path) is None
        assert stored_text_or_none(path) is None
    assert ledger_reason_text("magic_link-abc123") is None
    assert ledger_path_or_none(
        "docs/password-manager.txt") == \
        "docs/password-manager.txt"
