"""store-check guard: IntelStore + license/proposal verdict backfill shapes.

Probe-proven defects (2026-12-27): allowed="false"/adoptable="false"
stored as 1, container fields raw ProgrammingError, limit garbage
crash/negative wrap, negative stars, bare-string topics, secret keys
in details ride into the DB, empty/container db_path accepted or raw
crash, unbounded text, verdict payload bool("false")/str(container)
backfill, adoptable indices -1 wrap.
"""
import pytest

from src.intel.licenses import _assessment, _decision
from src.intel.models import (
    Candidate,
    IntelSnapshot,
    LicenseRecord,
    ProposalRecord,
)
from src.intel.proposals import list_adoptable
from src.intel.store import IntelStore


@pytest.fixture()
def store(tmp_path):
    s = IntelStore(str(tmp_path / "osi.db"))
    yield s
    s.close()


def _license(**kw):
    base = dict(repo_url="https://x/r", license_id="GPL-3.0",
                source_url="https://x", verdict="copyleft",
                category="runtime", allowed=False,
                captured_at="2026-01-01")
    base.update(kw)
    return LicenseRecord(**base)


def test_false_string_flags_never_store_true(store):
    for bad in ("false", 1, "yes", None):
        with pytest.raises(ValueError):
            store.insert_license(_license(allowed=bad))
        with pytest.raises(ValueError):
            store.insert_license(_license(requires_note=bad))
        with pytest.raises(ValueError):
            store.insert_proposal(ProposalRecord(
                repo_url="https://x/r", strategy="采用", effort="低",
                risk="低", license_conclusion="x", adoptable=bad,
                summary="s", created_at="2026-01-01"))
    assert store.list_licenses() == []
    assert store.list_proposals() == []
    store.insert_license(_license(allowed=True))
    assert store.list_licenses()[0]["allowed"] == 1


def test_container_and_unbounded_fields_rejected(store):
    with pytest.raises(ValueError) as exc:
        store.upsert_candidate(Candidate(
            repo_url={"api_key": "SECRET"}, name="n",
            first_seen_at="t", last_assessed_at="t"))
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ValueError):
        store.upsert_candidate(Candidate(
            repo_url="https://x/big", name="n" * 100000,
            first_seen_at="t", last_assessed_at="t"))
    with pytest.raises(ValueError):
        store.get_candidate({"a": 1})
    with pytest.raises(ValueError):
        store.list_licenses(repo_url=["x"])
    assert store.list_candidates() == []


def test_limit_judged(store):
    for i in range(3):
        store.insert_snapshot(IntelSnapshot(
            repo_url="https://x/r", fetched_at="t",
            source_url="https://x", fetch_status="fetched",
            version=f"v{i}"))
    assert len(store.list_snapshots(limit=2)) == 2
    assert len(store.list_snapshots()) == 3
    for bad in ("false", -1, True, 0, 1.5):
        with pytest.raises(ValueError):
            store.list_snapshots(limit=bad)


def test_stars_topics_details_judged(store):
    with pytest.raises(ValueError):
        store.upsert_candidate(Candidate(
            repo_url="https://x/s", name="n", first_seen_at="t",
            last_assessed_at="t", stars=-5))
    with pytest.raises(ValueError):
        store.upsert_candidate(Candidate(
            repo_url="https://x/s", name="n", first_seen_at="t",
            last_assessed_at="t", topics="ai"))
    store.upsert_candidate(Candidate(
        repo_url="https://x/s", name="n", first_seen_at="t",
        last_assessed_at="t", stars=10, topics=["ai"]))
    assert store.get_candidate("https://x/s")["stars"] == 10
    store.insert_snapshot(IntelSnapshot(
        repo_url="https://x/s", fetched_at="t", source_url="https://x",
        fetch_status="fetched",
        details=[{"api_key": "SECRET", "note": "ok"}]))
    details = store.latest_snapshot("https://x/s")["details"]
    assert "SECRET" not in details and "ok" in details


def test_db_path_judged(tmp_path):
    for bad in ({"a": 1}, "", 123, "x" * 5000):
        with pytest.raises(ValueError):
            IntelStore(bad)
    s = IntelStore(str(tmp_path / "ok.db"))
    s.close()


def test_stock_flag_rows_cleaned_on_read(store):
    store.insert_license(_license(allowed=True))
    with store._lock:
        store._conn.execute(
            "UPDATE osi_licenses SET allowed = 'false',"
            " requires_note = 'false'")
        store._conn.commit()
    row = store.list_licenses()[0]
    assert row["allowed"] == 0 and row["requires_note"] == 0


def test_verdict_backfill_judged():
    payload = {"allowed": "false", "category": "runtime",
               "reason": "r", "requires_note": "false",
               "license_id": "GPL-3.0", "verdict": "copyleft"}
    with pytest.raises(ValueError):
        _decision(payload)
    payload.update(allowed=False, requires_note=False,
                   reason={"api_key": "SECRET"})
    with pytest.raises(ValueError) as exc:
        _decision(payload)
    assert "SECRET" not in str(exc.value)
    payload.update(reason="r")
    assert _decision(payload).allowed is False
    with pytest.raises(ValueError):
        _assessment({"license_id": {"x": 1}, "verdict": "permissive",
                     "raw_sha256": "a" * 64, "matched_evidence": "e"})


def test_adoptable_indices_judged():
    proposals = [ProposalRecord(
        repo_url=f"https://x/{i}", strategy="采用", effort="低",
        risk="低", license_conclusion="x", adoptable=True,
        summary="s", created_at="2026-01-01") for i in range(2)]

    class FakeClient:
        def __init__(self, indices):
            self.indices = indices

        def call(self, method, space, params):
            return {"indices": self.indices}

    assert list_adoptable(proposals, client=FakeClient([0])) == proposals[:1]
    for bad in ([-1], [2], ["0"], "0", [True], [0, 0]):
        with pytest.raises(ValueError):
            list_adoptable(proposals, client=FakeClient(bad))
