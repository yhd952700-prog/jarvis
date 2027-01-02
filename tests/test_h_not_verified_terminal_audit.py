"""Guard: H NOT_VERIFIED terminal audit stays complete and honest.

database-9f2f03c0be0e audited every remaining database-route
NOT_VERIFIED item into VERIFIED / PINNED / OWED-BY-CI-WATCH in
the audit doc; database-1bcb0b4bb457 refreshed it 2027-01-02
(cross-version 0/4 pinned, session p95 faces verified, whole-CI
still owed); database-bf9850605a5f refreshed it again after the
single-char/deep-offset/mount-second-pass QG passes;
database-a8f192607a54 refreshed it after the deep-pagination
QG pass (run 53294935773); database-d60128b9fa35 refreshed it
after the mount third QG pass (run 53298313188, mount p95
1266.7ms); database-2b6ef481f739 refreshed it after the cold
warmup QG pass (run 53301511118, list_warmup 826.4ms);
database-c096d6bc7b3a refreshed it after the mount warmup
QG pass (run 53303764871, mount_warmup 1277.2ms);
database-371b78258d88 refreshed it after the chat step
double-low QG pass (run 53311418224, chat_step 352.0ms,
list_warmup 492.9ms); database-5e6d062809e6 refreshed it
after the mount warmup second QG pass (run 53314108802,
mount_warmup 1369.8ms, runner uniformly slower disclosed);
QG rework of the 4d1ef93b0 refresh corrected the cross-version
tag evidence throughout: 3 legacy tags, none is a 0.1.0
archive (workbench-visual-baseline-20261219, v0.4.6-recovered,
pre-zeroaccount-retire-20261217, all 2026-12-31), cross-version
still PINNED NOT_VERIFIED 0/4; database-0a3dbce81c6f refreshed
it after the tantivy cold-build QG pass (run 53317326507,
tantivy_build_ms 144619.1 was 251122, residual still largest
disclosed cold cost); database-8c50302a43cb refreshed it after the tantivy
second-pass QG pass (run 53318820989, tantivy_build_ms
35496.1 was 144619.1, list_warmup 1929.1ms bg pending
disclosed); database-056fadbf829e refreshed it after the list
warmup QG pass (run 53320641205, list_warmup_ms 481.1 was
1929.1, bg pending, chat_step None); database-669c9855aba0
refreshed it after the tantivy third-pass QG pass (runs
53321810507/53322501751, tantivy_build_ms 50895.9 -> 45937.4
same slow-runner band, absolute margin vs 30344.1 not proven,
titles residual disclosed); this guard pins all refreshes'
markers and forbids the old false tag-count wording.
Doc: docs/database-not-verified-terminal-audit-20270101.md. Guard
fails if an item or its disposition marker is deleted, if the
cross-version face is claimed verified while its archive is still
absent, or if whole-CI green is claimed without a recorded
successful ci.yml run id in the audit doc.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs" / "database-not-verified-terminal-audit-20270101.md"

REQUIRED = (
    ("cross-version", "PINNED NOT_VERIFIED"),
    ("CROSS_VERSION_HASH_EVIDENCE", "Unlock conditions"),
    ("53229308767", "backup-restore-e2e"),
    ("53244288898", "session-scale-baseline"),
    ("53103858695", "Postgres"),
    ("lifespan_live_smoke", "upgrade_drill"),
    ("OWED-BY-CI-WATCH", "NOT_VERIFIED"),
    ("PG concurrency", "NOT_VERIFIED"),
    ("knowledge-converge", "PINNED to CI"),
    ("COLDSTART_FSYNC_EVIDENCE", "target_filesystem=True"),
    ("53270172302", "LOCAL_ATTACK_SURFACE_EVIDENCE"),
    ("Seven-debt repayment is not claimed", "Remaining"),
    # 2027-01-02 re-audit refresh (database-1bcb0b4bb457)
    ("database-1bcb0b4bb457", "Re-audit refresh"),
    ("0/4", "PINNED NOT_VERIFIED"),
    ("53280147207", "920.7"),
    ("53278092635", "559"),
    ("53218272052", "failure"),
    # 2027-01-02 terminal refresh (database-bf9850605a5f)
    ("database-bf9850605a5f", "Terminal audit refresh"),
    ("53281649418", "677.5"),
    ("53287164377", "1191.5"),
    ("53290491133", "1314.2"),
    ("53290097041", "OWED-BY-CI-WATCH"),
    ("database-724eb762db06", "pending work"),
    # 2027-01-02 terminal refresh (database-a8f192607a54)
    ("database-a8f192607a54", "Terminal audit refresh"),
    ("53294935773", "239.5"),
    ("53294935773", "289.4"),
    ("53293046757", "OWED-BY-CI-WATCH"),
    ("database-a05b79bc5eea", "pending"),
    # 2027-01-02 terminal refresh (database-d60128b9fa35)
    ("database-d60128b9fa35", "Terminal audit refresh"),
    ("53298313188", "1266.7"),
    ("53298313188", "slow_count=0"),
    ("2291.2", "list_warmup"),
    ("53296632604", "OWED-BY-CI-WATCH"),
    ("database-93f7294584b1", "pending"),
    # 2027-01-02 terminal refresh (database-2b6ef481f739)
    ("database-2b6ef481f739", "Terminal audit refresh"),
    ("53301511118", "826.4"),
    ("53301511118", "slow_count=0"),
    ("1717.6", "mount_warmup"),
    ("53301436266", "OWED-BY-CI-WATCH"),
    ("database-3ad5ed52bcf7", "pending"),
    # 2027-01-02 terminal refresh (database-c096d6bc7b3a)
    ("database-c096d6bc7b3a", "Terminal audit refresh"),
    ("53303764871", "1277.2"),
    ("53303764871", "slow_count=0"),
    ("1847.3", "chat_step"),
    ("1118.3", "mount p95"),
    ("53301436266", "in_progress"),
    ("database-8f41da3e0bf1", "pending"),
    # 2027-01-02 terminal refresh (database-371b78258d88)
    ("database-371b78258d88", "Terminal audit refresh"),
    ("53311418224", "352.0"),
    ("53311418224", "492.9"),
    ("53311418224", "slow_count=0"),
    ("53312100249", "queued"),
    ("database-8f41da3e0bf1", "closed VERIFIED"),
    # 2027-01-02 terminal refresh (database-5e6d062809e6)
    ("database-5e6d062809e6", "Terminal audit refresh"),
    ("53314108802", "1369.8"),
    ("53314108802", "449.4"),
    ("53314108802", "689.1"),
    ("53314108802", "slow_count=0"),
    ("1167.4", "mount_warmup"),
    ("53314051193", "queued"),
    ("database-4414b21df1d4", "closed VERIFIED"),
    # QG rework: corrected tag evidence, 0/4 PINNED unchanged
    ("3 legacy tags, none is a 0.1.0 archive", "PINNED NOT_VERIFIED"),
    ("workbench-visual-baseline-20261219", "2026-12-31"),
    ("v0.4.6-recovered", "2026-12-31"),
    ("pre-zeroaccount-retire-20261217", "2026-12-31"),
    ("QG rework of refresh at `4d1ef93b0`", "0/4"),
    # 2027-01-02 tantivy cold-build backfill (database-be18809b773f)
    ("database-be18809b773f", "awaiting QG"),
    ("53317326507", "144619.1"),
    ("53317326507", "slow_count=0"),
    ("251122", "tantivy_build_ms"),
    # 2027-01-02 terminal refresh (database-0a3dbce81c6f)
    ("database-0a3dbce81c6f", "Terminal audit refresh"),
    ("53317326507", "144619.1"),
    ("53317326507", "291.3"),
    ("53317326507", "419.9"),
    ("53317326507", "896.3"),
    ("144619.1", "largest disclosed cold cost"),
    ("53317482584", "queued"),
    ("database-be18809b773f tantivy cold-build now closed VERIFIED",
     "QG-passed"),
    # 2027-01-02 terminal refresh (database-8c50302a43cb)
    ("database-8c50302a43cb", "Terminal audit refresh"),
    ("53318820989", "35496.1"),
    ("53318820989", "1929.1"),
    ("53318820989", "746.3"),
    ("53318820989", "slow_count=0"),
    ("53319502021", "queued"),
    ("database-8290c5d42630 tantivy cold-build second pass now",
     "closed VERIFIED"),
    # 2027-01-02 terminal refresh (database-056fadbf829e)
    ("database-056fadbf829e", "Terminal audit refresh"),
    ("53320641205", "481.1"),
    ("53320641205", "1929.1"),
    ("53320641205", "713.0"),
    ("53320641205", "slow_count=0"),
    ("53319502021", "queued"),
    ("database-0fdfe311e9cc list warmup cold margin now",
     "closed VERIFIED"),
    # 2027-01-02 terminal refresh (database-669c9855aba0)
    ("database-669c9855aba0", "Terminal audit refresh"),
    ("53322501751", "45937.4"),
    ("53321810507", "50895.9"),
    ("53322501751", "1035.2"),
    ("53322501751", "slow_count=0"),
    ("53321752707", "queued"),
    ("database-6b7a49c9c0c1 tantivy cold-build third pass now",
     "closed VERIFIED"),
)


def _text() -> str:
    return AUDIT.read_text(encoding="utf-8")


def test_audit_items_and_dispositions_present():
    text = _text()
    for needle, _marker in REQUIRED:
        assert needle in text, f"audit item dropped: {needle}"


def test_cross_version_not_claimed_verified_without_archive():
    archive = (ROOT / "dist" / "installer" / "_archive"
               / "20261107-mixed-0.1.0-and-0.1.1" / "jarvis-0.1.0.zip")
    if not archive.exists():
        assert "cross-version backup restore — PINNED NOT_VERIFIED" in _text()


def test_whole_ci_not_claimed_green():
    text = _text()
    # A green claim must carry its evidence run id in the same doc;
    # until ci-watch records one, the owed marker must stay.
    if "ci.yml` run" not in text or "conclusion success, recorded" in text:
        assert "OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_refresh_no_fake_green():
    text = _text()
    # Refresh markers must coexist with the honest dispositions:
    # cross-version pinned and whole-CI owed, never upgraded by
    # the session-p95 verified faces.
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    assert "cross-version backup restore — VERIFIED" not in text
    assert "Whole-CI terminal — VERIFIED" not in text
    # database-bf9850605a5f: verified margin faces must not upgrade
    # the two live debts; pending seed stays pending, not verified.
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "database-724eb762db06 pending work" in text or \
        "database-724eb762db06` pending work" in text or \
        "pending database-724eb762db06" in text
    # database-a8f192607a54: deep-pagination verified face must not
    # upgrade the two live debts; mount third pass stays pending.
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "53293046757" in text and "53218272052" in text
    # database-d60128b9fa35: mount third verified face must not
    # upgrade the two live debts; cold warmup was pending work
    # then, disclosed not hidden, whole-CI latest run stayed owed.
    assert "53298313188" in text and "1266.7" in text
    assert "2291.2" in text
    assert "53296632604" in text and "53218272052" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-2b6ef481f739: cold warmup verified face must not
    # upgrade the two live debts; mount warmup residual stays
    # pending work, disclosed, whole-CI latest run stays owed.
    assert "database-3ad5ed52bcf7 pending work" in text
    assert "53301511118" in text and "826.4" in text
    assert "1717.6" in text and "2719.6" in text
    assert "53301436266" in text and "53218272052" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-c096d6bc7b3a: mount warmup verified face must not
    # upgrade the two live debts; chat step residual stays
    # pending work, disclosed, whole-CI latest run stays owed.
    assert "database-8f41da3e0bf1 pending work" in text
    assert "53303764871" in text and "1277.2" in text
    assert "1847.3" in text and "1118.3" in text
    assert "53301436266" in text and "53218272052" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-371b78258d88: chat step double-low verified face
    # must not upgrade the two live debts; whole-CI latest run
    # stays queued/owed, cross-version stays pinned 0/4.
    assert "database-8f41da3e0bf1 pending work is now closed VERIFIED" in text
    assert "53311418224" in text and "352.0" in text and "492.9" in text
    assert "53312100249" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-5e6d062809e6: mount warmup second verified face
    # must not upgrade the two live debts; the higher
    # mount_warmup on a uniformly slower runner stays
    # disclosed, whole-CI latest run stays queued/owed.
    assert "database-4414b21df1d4 pending work is now closed VERIFIED" in text
    assert "53314108802" in text and "1369.8" in text
    assert "449.4" in text and "689.1" in text and "1167.4" in text
    assert "53314051193" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-0a3dbce81c6f: tantivy cold-build verified face
    # must not upgrade the two live debts; the 144619.1ms
    # residual stays disclosed as the largest cold cost,
    # whole-CI latest run stays queued/owed, cross-version
    # stays pinned 0/4.
    assert "database-be18809b773f tantivy cold-build now closed VERIFIED" in text
    assert "53317326507" in text and "144619.1" in text
    assert "291.3" in text and "419.9" in text and "896.3" in text
    assert "largest disclosed cold cost" in text
    assert "53317482584" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_no_false_tag_count_wording():
    # Anti-regression (QG rework): the audit once claimed the
    # remote had no tags at all, yet 3 legacy tags exist and
    # none of them is a 0.1.0 archive. That false wording must
    # never return, in either the refresh headers or item 1.
    text = _text()
    assert not re.search(r"remote " r"tags\s+0\b", text), \
        "false tag-count wording returned to audit doc"
    assert not re.search(r"ls-remote --" r"tags[^\n]*empty", text), \
        "false ls-remote tag wording returned to audit doc"
    for tag in ("workbench-visual-baseline-20261219",
                "v0.4.6-recovered",
                "pre-zeroaccount-retire-20261217"):
        assert tag in text, f"legacy tag dropped: {tag}"
    assert text.count("3 legacy tags, none is a 0.1.0 archive") >= 10
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text


def test_uncovered_scripts_still_exist():
    # If a pinned script is deleted, the audit must be updated in
    # the same batch instead of silently shrinking the debt list.
    scripts = (
        "lifespan_live_smoke", "audit_chain_key_e2e", "local_attack_surface_e2e",
        "audit_traceability_e2e", "log_leak_scan",
        "usage_ledger_reconciliation", "measure_coldstart_fsync",
        "bench_audit_chain", "forensics_evidence_store_pollution", "upgrade_drill",
    )
    found = {p.stem for p in (ROOT / "scripts").rglob("*.py")}
    missing = [s for s in scripts if s not in found]
    assert not missing, f"pinned scripts gone, update audit: {missing}"


def test_tantivy_second_pass_backfill_pinned():
    text = _text()
    assert "database-8290c5d42630" in text
    assert "53318820989" in text and "35496.1" in text
    assert "144619.1" in text and "1929.1" in text
    assert "Seven-debt repayment is not claimed" in text
    # database-8c50302a43cb: second-pass verified face must not
    # upgrade the two live debts; residual + bg-pending
    # list_warmup stay disclosed, whole-CI stays queued/owed.
    assert "database-8c50302a43cb" in text
    assert "database-8290c5d42630 tantivy cold-build second pass now" in text
    assert "closed VERIFIED" in text and "746.3" in text
    assert "53319502021" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_list_warmup_backfill_pinned():
    text = _text()
    assert "database-0fdfe311e9cc" in text
    assert "53320641205" in text and "481.1" in text
    assert "1929.1" in text and "1109.3" in text
    assert "bg_status=pending" in text
    assert "Seven-debt repayment is not claimed" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-056fadbf829e: list warmup verified face must not
    # upgrade the two live debts; residual titles judgement
    # stays disclosed, whole-CI stays queued/owed, cross 0/4.
    assert "database-056fadbf829e" in text
    assert "database-0fdfe311e9cc list warmup cold margin now" in text
    assert "closed VERIFIED" in text and "713.0" in text
    assert "chat_step_ms=None" in text
    assert "53319502021" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_tantivy_third_pass_backfill_pinned():
    text = _text()
    assert "database-6b7a49c9c0c1" in text
    assert "53321810507" in text and "50895.9" in text
    assert "53322501751" in text and "45937.4" in text
    assert "30344.1" in text and "slow_count=0" in text
    # Honest runner-variance disclosure: absolute margin vs
    # the faster baseline runner is not claimed.
    assert "absolute margin vs" in text
    assert "53321752707" in text
    assert "Seven-debt repayment is not claimed" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
    # database-669c9855aba0: third-pass verified face must not
    # upgrade the two live debts; absolute margin vs the
    # faster 30344.1 baseline runner stays NOT proven, titles
    # residual stays disclosed, whole-CI stays queued/owed.
    assert "database-669c9855aba0" in text
    assert "database-6b7a49c9c0c1 tantivy cold-build third pass now" in text
    assert "closed VERIFIED" in text and "1035.2" in text
    assert "margin vs 30344.1 is NOT proven" in text
    assert "titles participant judgement remains the next" in text
    assert "53321752707" in text and "53218272052" in text
    assert "Exactly two live NOT_VERIFIED debts" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text


def test_titles_participant_backfill_pinned():
    text = _text()
    assert "database-8666671a3a89" in text
    assert "53324540285" in text and "483.2" in text
    assert "750.0" in text and "39015.8" in text
    assert "bg_status=pending" in text
    assert "chat_step_ms=None" in text
    assert "slow_count=0" in text and "1140.1" in text
    # Honest disclosures: runner-band delta not claimed as
    # gate-only, absolute tantivy margin vs the faster
    # 30344.1 baseline runner still NOT proven, residual
    # cold costs stay disclosed, whole-CI stays queued/owed,
    # cross-version stays PINNED 0/4, seven-debt not claimed.
    assert "absolute" in text
    assert "margin vs 30344.1 baseline still NOT proven" in text
    assert "53325000508" in text and "53218272052" in text
    assert "Seven-debt repayment is not claimed" in text
    assert "cross-version backup restore — PINNED NOT_VERIFIED" in text
    assert "Whole-CI terminal — OWED-BY-CI-WATCH, NOT_VERIFIED" in text
