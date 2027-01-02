"""H remaining census disposition + FK ondelete audit (database-b0bff93a01df).

Bare-connect census previously guarded only src/ (3 files: single-entry
body x2 + chaos-drill exemption). This guard extends the census to all
production code (src + alembic + scripts; tests/ excluded as fixture
seeders) and registers every remaining bare ``sqlite3.connect`` call
with a per-file authority category. Measured 2027-01-01: src 3 files /
5 calls, alembic 0, scripts 35 files / 82 calls; after
database-ac7affb01753 migrated the last operator-writer
(backfill_knowledge_space) to the connection entry: scripts 34 files /
80 calls, operator-writer category zero; after
database-b696517ebb52 migrated six 1-call scripts (verify x4,
forensic-probe log_leak_scan, acceptance usage_ledger) to the
connection entry: scripts 28 files / 74 calls, total 79; after
database-96c25808668c migrated six more scripts (local_attack_surface
+ bench_audit_append/scale readonly faces, audit_traceability +
verify_hc11 tamper + candidate_stock16 fixture via writer entry):
scripts 22 files / 66 calls, total 71; after
database-264820f3ba18 migrated four more scripts (verify_audit_chain
_no_fork, lifespan_live_smoke, audit_chain_key_e2e, candidate_tech
_e2e): total 62; after database-abf407fa497e migrated both verify
matrix scripts (verify_p08_final_status_matrix +
verify_p08b_chain_matrix, readonly probes + tamper writers +
snapshot backup faces): total 46, verify category zero; after
database-f35addaac233 migrated the three acceptance backup e2e
scripts (cross_version readonly probes, migration readonly poll,
routes_diff immutable archive count + checkpoint writer + readonly
path scan): total 39, acceptance category zero; after
database-63c395c53b0f migrated the ops drill scripts
(backup_restore_drill all 5 faces; db_migration_drill 7 of 9, the
concurrent-WAL writer face deliberately bare -- the sole writer
entry switches journal back to DELETE and would destroy the WAL
concurrency under test): total 27; after
database-6d3b1e4247f8 migrated the forensic-probe scripts
(multiuser_concurrency_e2e readonly probes, derive_audit_view
immutable source + backup target + readonly copy,
derive_decision_basis_view readonly source/copy/load, e6b_check
seed writer) -- 10 calls, total 17; the sole remaining
forensic-probe, forensics_evidence_store_pollution, stays bare by
disposition: its evidence contract is NEVER imports src/*, so
importing the connection entry would break the contract for zero
gain on a throwaway byte-copy; after
database-5c1ee2677767 migrated the bench scripts' non-ceiling faces
(backup_scale_bench readonly db_facts probe, session_scale_baseline
seed writer + index-stats probe) -- 3 calls, total 14; the two
remaining bench faces stay bare by disposition: bench_audit_chain's
raw-batch ceiling and measure_coldstart_fsync's raw journal/
synchronous matrix are raw-ceiling measurements whose bare-sqlite
shape is the measurement definition itself; after
database-0840cb322792 terminal-disposition-audited all 14: the
chaos-drill holder had no short-timeout need and migrated to the
sole entry (14 -> 13), the other 13 are terminal (entry bodies x4,
chaos writer short-timeout, scheduler stdlib own-DB, bench raw
ceilings x2, forensics NEVER-imports-src, db_migration WAL face
x2, upgrade_drill cross-tree stdlib-only x3), each pinned in
source and proven on real DBs in
test_terminal_disposition_audit_real_db. Any new
file, new
call, or alias import turns red; migrating a file to
``src.common.sqlite_connection`` shrinks the registry in the same diff.

Categories (authority for staying bare):
- entry-body: the single connection entry itself / scheduler own-DB
  stdlib entry mirroring the same pragmas inline.
- drill-exemption: deliberate short-timeout lock contention (chaos).
- acceptance/bench/verify/drill: throwaway or snapshot DBs created by
  the script itself; no live-store dual-write. Bench sole remainders
  after batch 8: bench_audit_chain + measure_coldstart_fsync
  (raw-ceiling measurement definitions, pinned in source).
- forensic-probe: read-only/immutable/copy-first inspection of a live
  DB; never writes the source. Sole remainder after batch 7:
  forensics_evidence_store_pollution (NEVER-imports-src contract).
- operator-writer: none left -- backfill_knowledge_space migrated to
  src.common.sqlite_connection in database-ac7affb01753 (enterprise
  source readonly entry; vector mirror readonly on dry-run, writer
  entry on --apply). A new operator-writer bare connect turns red.

FK ondelete audit (policy set by migration 010, now checked over ORM
+ raw-SQL DDL together, 37 FKs): NOT NULL owned-child -> CASCADE;
nullable reference -> NO ACTION / SET NULL / RESTRICT; SET NULL only
on nullable columns. Documented exceptions: workflow_execution_logs
.workflow_definition_id retention (010) and company_space 8 NOT NULL
NO ACTION FKs acting as a fail-loud safety net under delete_company's
explicit child-first deletes (proven on a real DB below).
"""
import importlib.util
import pathlib
import re
import sqlite3

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

# path -> (bare sqlite3.connect( call count, authority category)
BARE_CONNECT_REGISTRY = {
    "src/common/sqlite_connection.py": (2, "entry-body"),
    "src/common/sqlite_no_mmap.py": (1, "entry-body"),
    "src/reliability/chaos_drill.py": (1, "drill-exemption"),
    "scripts/autonomous_scheduler.py": (1, "entry-body"),
    "scripts/bench_audit_chain.py": (1, "bench"),
    "scripts/forensics_evidence_store_pollution.py": (1, "forensic-probe"),
    "scripts/measure_coldstart_fsync.py": (1, "bench"),
    "scripts/ops/db_migration_drill.py": (2, "drill"),
    "scripts/upgrade_drill.py": (3, "drill"),
    "scripts/assistant_ui_anarlog_poc.py": (1, "bench"),
    "scripts/owner_approval.py": (1, "entry-body"),
}

_CONNECT_RE = re.compile(r"\bsqlite3\.connect\s*\(")
_ALIAS_RE = re.compile(
    r"import sqlite3 as \w+|from sqlite3 import[^\n]*\bconnect\b")


def _census():
    found = {}
    aliases = set()
    for base in ("src", "alembic", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            text = p.read_text(errors="ignore")
            n = len(_CONNECT_RE.findall(text))
            if n:
                found[str(p.relative_to(ROOT))] = n
            if _ALIAS_RE.search(text):
                aliases.add(str(p.relative_to(ROOT)))
    return found, aliases


def test_bare_connect_census_exactly_registered():
    found, aliases = _census()
    expected = {k: v[0] for k, v in BARE_CONNECT_REGISTRY.items()}
    assert found == expected, (
        f"unregistered: {sorted(set(found) - set(expected))}, "
        f"stale: {sorted(set(expected) - set(found))}, "
        f"count drift: {[(k, found[k], expected[k]) for k in found.keys() & expected.keys() if found[k] != expected[k]]}")
    # Alias imports bypass the census shape; only the fault-injection
    # harness in backup_migration_e2e may use one, and only inside
    # the sitecustomize.py string it writes for the disk-full child
    # gateway (monkeypatching sqlite3.connect there is the harness
    # semantics itself, not a bare connect in this process; the
    # script's own poll migrated to the readonly entry in batch 5).
    assert aliases == {"scripts/acceptance/backup_migration_e2e.py"}
    harness = (ROOT / "scripts/acceptance/backup_migration_e2e.py").read_text()
    assert '"sitecustomize.py"' in harness
    assert "_sqlite3.connect = connect" in harness
    assert sum(expected.values()) == 13
    cats = {}
    for _, cat in BARE_CONNECT_REGISTRY.values():
        cats[cat] = cats.get(cat, 0) + 1
    # Batch 3 (database-264820f3ba18): audit_chain_key_e2e (forge
    # writer + backup ro-source/target), candidate_tech fixture,
    # lifespan_live_smoke (ro probe + seed/periodic writers),
    # verify_audit_chain_no_fork (immutable ro + fork tamper) --
    # 9 calls migrated, 71 -> 62. Deliberately not migrated:
    # session_scale WAL/synchronous seed measurement semantics,
    # upgrade_drill cross-tree (--repo) no-src-import design,
    # forensic-probe never-imports-src, bench raw ceilings.
    # Batch 4 (database-abf407fa497e): both verify matrix scripts --
    # readonly stored-row/persisted/snapshot probes, writer tamper
    # UPDATEs, readonly backup source (query_only off) + backup
    # target; 16 calls migrated, 62 -> 46, verify category zero.
    # Batch 5 (database-f35addaac233): acceptance backup e2e trio --
    # cross_version readonly facts/kernel/marker probes (killed WAL
    # non-immutable, live marker), migration readonly memory poll
    # (alias only in disk-full sitecustomize harness string),
    # routes_diff immutable archive-byte count + checkpoint writer
    # (seed DBs already DELETE via sole entry) + readonly live
    # path scan; 7 calls migrated, 46 -> 39, acceptance zero.
    # Deliberately not migrated: session_scale WAL/synchronous,
    # upgrade_drill cross-tree, forensic-probe never-imports-src,
    # bench raw ceilings, backup_scale WAL-recovery.
    # Batch 6 (database-63c395c53b0f): ops drill scripts --
    # backup_restore_drill readonly counts/approval probes + seed
    # writers (5), db_migration_drill readonly stats/probes, seed/
    # bogus-revision writers, readonly backup source (query_only
    # off) + backup target (7); 12 calls migrated, 39 -> 27.
    # Deliberately not migrated: db_migration_drill section-7
    # concurrent-WAL face (2 calls: WAL creation + multi-process
    # writers; sole writer entry forces journal DELETE, backup-
    # target entry is not a generic WAL writer), upgrade_drill
    # cross-tree, forensic-probe never-imports-src, bench raw
    # ceilings, session_scale/backup_scale WAL faces.
    # Batch 7 (database-6d3b1e4247f8): forensic-probe scripts --
    # multiuser readonly duplicate-turn/integrity/usage probes (3),
    # derive_audit_view immutable readonly backup source (query_only
    # off) + backup target + readonly copy load (3; importing the
    # dependency-free src.common entry cannot touch the frozen
    # source), derive_decision_basis_view readonly backup source +
    # backup target + readonly load (3; already imports src.kernels
    # in --self-test), e6b_check seed writer via writer entry (1;
    # ledger already DELETE, goal_id has no FK, steps follow tasks);
    # 10 calls migrated, 27 -> 17. Deliberately not migrated:
    # forensics_evidence_store_pollution (NEVER-imports-src evidence
    # contract, pinned below), db_migration_drill WAL face,
    # upgrade_drill cross-tree, bench/session_scale/backup_scale
    # WAL faces.
    # Batch 8 (database-5c1ee2677767): bench scripts -- backup_scale
    # readonly db_facts probe (mode=ro reads a hot WAL; retry loop and
    # 15s patience preserved, missing DB never created), session_scale
    # seed writer (single transaction + synchronous=NORMAL preserved;
    # transient WAL seed accelerator dropped, the real store/gateway
    # serve journal DELETE and the gated numbers are HTTP p95s, not
    # seed_ms; conversation_turns has no FK) + readonly index-stats
    # probe (wal_checkpoint dropped: no WAL to fold, and checkpoint on
    # a mode=ro WAL connection raises disk I/O error, verified);
    # 3 calls migrated, 17 -> 14. Deliberately not migrated:
    # bench_audit_chain raw-batch ceiling (bare DELETE/FULL defaults
    # define the ceiling; entry NORMAL would inflate it) and
    # measure_coldstart_fsync raw journal/synchronous matrix
    # (PERSIST/TRUNCATE faces cannot ride the DELETE-forcing entry),
    # both disposition-pinned below; db_migration_drill WAL face,
    # upgrade_drill cross-tree, forensics never-imports-src.
    # Batch 9 (database-0840cb322792): terminal disposition audit
    # of all 14 -- chaos holder migrated (no short-timeout need),
    # 14 -> 13; remaining 13 terminal, per-call reasons pinned in
    # source + real-DB proven in
    # test_terminal_disposition_audit_real_db below.
    assert cats == {"entry-body": 3, "drill-exemption": 1,
                    "bench": 2, "forensic-probe": 1,
                    "drill": 2}, cats
    assert "verify" not in cats
    assert "acceptance" not in cats
    # Acceptance (database-ac7affb01753): operator-writer zero.
    assert "operator-writer" not in cats
    assert "scripts/backfill_knowledge_space.py" not in found


def test_census_regex_catches_new_bare_connect_shapes():
    # Negative control: the guard shapes really fire on new code.
    assert _CONNECT_RE.search("c = sqlite3.connect(db)")
    assert _ALIAS_RE.search("import sqlite3 as _s")
    assert _ALIAS_RE.search("from sqlite3 import connect")
    assert not _CONNECT_RE.search("c = connect_sqlite(db)")


def test_scheduler_entry_body_discipline(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "autonomous_scheduler", ROOT / "scripts/autonomous_scheduler.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    conn = mod.connect(str(tmp_path / "sched.db"))
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 30000
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete"
    finally:
        conn.close()


def test_backfill_vector_mirror_via_connection_entry(tmp_path):
    # Real DBs: dry-run must not mutate either file (readonly entry,
    # WAL journal untouched); --apply writes through the writer entry
    # (journal disciplined to DELETE), syncs metadata, idempotent.
    import hashlib
    import json

    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_readonly,
    )

    spec = importlib.util.spec_from_file_location(
        "backfill_knowledge_space",
        ROOT / "scripts/backfill_knowledge_space.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    enterprise_db = tmp_path / "enterprise.db"
    conn = connect_sqlite(str(enterprise_db))
    try:
        conn.execute(
            "CREATE TABLE kb_documents (id TEXT PRIMARY KEY, space_id TEXT)")
        conn.execute("INSERT INTO kb_documents VALUES ('doc-1', 'sp-a')")
        conn.commit()
    finally:
        conn.close()

    vector_db = tmp_path / "vectors.db"
    conn = connect_sqlite(str(vector_db))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE knowledge_vectors"
            " (doc_id TEXT PRIMARY KEY, metadata TEXT)")
        conn.execute(
            "INSERT INTO knowledge_vectors VALUES ('mirror#0', ?)",
            (json.dumps({"enterprise_document_id": "doc-1",
                         "space_id": ""}),))
        conn.commit()
    finally:
        conn.close()

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    before = (digest(enterprise_db), digest(vector_db))
    dry = mod._sync_vector_mirror(enterprise_db, vector_db, apply=False)
    assert dry == {"scanned": 1, "updated": 1}
    assert (digest(enterprise_db), digest(vector_db)) == before

    applied = mod._sync_vector_mirror(enterprise_db, vector_db, apply=True)
    assert applied == {"scanned": 1, "updated": 1}
    again = mod._sync_vector_mirror(enterprise_db, vector_db, apply=True)
    assert again == {"scanned": 1, "updated": 0}  # idempotent

    conn = connect_sqlite_readonly(vector_db, row_factory=True)
    try:
        metadata = json.loads(conn.execute(
            "SELECT metadata FROM knowledge_vectors"
            " WHERE doc_id='mirror#0'").fetchone()["metadata"])
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
    finally:
        conn.close()
    assert metadata["space_id"] == "sp-a"
    assert str(mode).lower() == "delete"  # writer entry discipline
    assert digest(enterprise_db) == before[0]  # source never written
    assert mod._sync_vector_mirror(
        tmp_path / "missing.db", vector_db, apply=True) == {
            "scanned": 0, "updated": 0}


def _orm_fks():
    text = (ROOT / "src/integrations/orm_models.py").read_text()
    out = []
    for line in text.splitlines():
        m = re.search(r'ForeignKey\("([^"]+)"(?:, ondelete="([^"]+)")?\)',
                      line)
        if m:
            out.append((m.group(1), m.group(2) or "NO ACTION",
                        "nullable=True" in line,
                        "primary_key=True" in line))
    return out


def _raw_fks():
    out = []
    for p in sorted((ROOT / "src").rglob("*.py")):
        for line in p.read_text(errors="ignore").splitlines():
            m = re.search(
                r"(\w+)\s+TEXT( NOT NULL)?(?: UNIQUE)? REFERENCES "
                r"(\w+)\((\w+)\)(?: ON DELETE (\w+(?: \w+)?))?", line)
            if m:
                out.append((str(p.relative_to(ROOT)), m.group(1),
                            f"{m.group(3)}.{m.group(4)}",
                            m.group(5) or "NO ACTION",
                            m.group(2) is None))
    return out


def test_fk_ondelete_policy_orm_and_raw():
    orm = _orm_fks()
    raw = _raw_fks()
    assert len(orm) == 20 and len(raw) == 17
    from collections import Counter
    assert Counter(a for _, a, _, _ in orm) == {
        "CASCADE": 13, "SET NULL": 1, "NO ACTION": 6}
    assert Counter(r[3] for r in raw) == {
        "CASCADE": 6, "SET NULL": 2, "RESTRICT": 1, "NO ACTION": 8}
    # SET NULL only where the column can actually become NULL.
    assert all(nullable for _, a, nullable, _ in orm if a == "SET NULL")
    assert all(r[4] for r in raw if r[3] == "SET NULL")
    # NOT NULL / PK FKs cascade, except the two documented exceptions.
    orm_exceptions = [(t, a) for t, a, nullable, pk in orm
                      if not nullable and a == "NO ACTION"]
    assert orm_exceptions == [("workflow_definitions.id", "NO ACTION")]
    raw_exceptions = [r for r in raw if not r[4] and r[3] != "CASCADE"]
    assert len(raw_exceptions) == 8
    assert {r[0] for r in raw_exceptions} == {
        "src/company_space/store.py"}
    assert {r[2] for r in raw_exceptions} == {
        "companies.company_id", "company_spaces.space_id"}


def test_company_space_no_action_is_fail_loud_safety_net(tmp_path):
    # Real DB from the owner's own DDL: parent delete with a live
    # child must fail loud (NO ACTION), child-first delete succeeds.
    from src.common.sqlite_connection import connect_sqlite
    text = (ROOT / "src/company_space/store.py").read_text()
    schema = re.search(r'_SCHEMA = """(.*?)"""', text, re.S).group(1)
    conn = connect_sqlite(str(tmp_path / "cs.db"))
    try:
        conn.executescript(schema)
        fk_actions = set()
        for (table,) in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"):
            for row in conn.execute(f"PRAGMA foreign_key_list({table})"):
                fk_actions.add(row[6])  # on_delete
        assert fk_actions == {"NO ACTION"}, fk_actions
        conn.execute("INSERT INTO companies VALUES ('c1','n','o',0)")
        conn.execute(
            "INSERT INTO company_spaces VALUES ('s1','c1','n',0)")
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM companies WHERE company_id='c1'")
        conn.rollback()
        conn.execute("DELETE FROM company_spaces WHERE space_id='s1'")
        conn.execute("DELETE FROM companies WHERE company_id='c1'")
        conn.commit()
        assert conn.execute(
            "SELECT count(*) FROM companies").fetchone()[0] == 0
    finally:
        conn.close()


def test_migrated_scripts_readonly_faces_real_db(tmp_path):
    # database-b696517ebb52: log_leak_scan + usage_ledger migrated to
    # the readonly entry -- real DB read back, source hash untouched,
    # missing DB never created, writes refused loud.
    import hashlib
    import types

    from src.common.sqlite_connection import connect_sqlite

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        mod = importlib.util.module_from_spec(spec)
        import sys
        sys.modules[name] = mod  # dataclasses resolve via sys.modules
        spec.loader.exec_module(mod)
        return mod

    db = tmp_path / "audit.db"
    conn = connect_sqlite(str(db))
    try:
        conn.execute("CREATE TABLE audit_events (details TEXT)")
        conn.execute("INSERT INTO audit_events VALUES ('hello'), (NULL)")
        conn.execute(
            "CREATE TABLE account_usage_events (id INTEGER, tokens_in INT)")
        conn.execute("INSERT INTO account_usage_events VALUES (1, 42)")
        conn.commit()
    finally:
        conn.close()
    before = hashlib.sha256(db.read_bytes()).hexdigest()

    leak = load("log_leak_scan", "scripts/acceptance/log_leak_scan.py")
    text, note = leak._sqlite_text(db)
    assert text == "hello\n" and note == "events=2"
    missing = tmp_path / "missing.db"
    text, note = leak._sqlite_text(missing)
    assert text == "" and note  # error surfaced, not silent empty
    assert not missing.exists()  # readonly entry never creates

    usage = load("usage_ledger_reconciliation",
                 "scripts/acceptance/usage_ledger_reconciliation.py")
    inst = types.SimpleNamespace(
        env={"JARVIS_ACCOUNT_USAGE_DB": str(db)})
    with usage.usage_db(inst) as conn:
        row = conn.execute(
            "SELECT tokens_in FROM account_usage_events").fetchone()
        assert row["tokens_in"] == 42
        with pytest.raises(sqlite3.OperationalError):
            conn.execute(
                "INSERT INTO account_usage_events VALUES (2, 1)")
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


def test_batch2_migrated_readonly_face_real_db(tmp_path):
    # database-96c25808668c: local_attack_surface read_key_audit via
    # readonly entry -- real DB read back, hash untouched, missing DB
    # never created (polling face previously created empty files).
    import hashlib
    import json as _json

    from src.common.sqlite_connection import connect_sqlite

    spec = importlib.util.spec_from_file_location(
        "local_attack_surface_e2e",
        ROOT / "scripts/acceptance/local_attack_surface_e2e.py")
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules["local_attack_surface_e2e"] = mod
    spec.loader.exec_module(mod)

    db = tmp_path / "audit.db"
    conn = connect_sqlite(str(db))
    try:
        conn.execute(
            "CREATE TABLE audit_events (seq INTEGER, principal_id TEXT,"
            " outcome TEXT, details TEXT)")
        conn.execute(
            "INSERT INTO audit_events VALUES (1, 'p1', 'ok', ?)",
            (_json.dumps({"action": "key.base_url_changed",
                          "previous_target": "a", "new_target": "b",
                          "stored_key_resent": False,
                          "key_reentered": True}),))
        conn.commit()
    finally:
        conn.close()
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    events = mod.read_key_audit(str(db), timeout=2.0)
    assert events == [{"seq": 1, "principal_id": "p1", "outcome": "ok",
                       "previous_target": "a", "new_target": "b",
                       "stored_key_resent": False, "key_reentered": True}]
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before
    missing = tmp_path / "missing.db"
    assert mod.read_key_audit(str(missing), timeout=0.7) == []
    assert not missing.exists()


def test_batch3_migrated_faces_real_db(tmp_path):
    # database-264820f3ba18: verify_audit_chain_no_fork immutable-ro +
    # fork tamper (selftest distinguishes clean/forked on real stores),
    # lifespan db_rows readonly, audit_chain_key copy_db (ro backup
    # source + backup-target dst) and forge writer -- source hashes
    # untouched, missing DBs never created.
    import hashlib
    import sys

    from src.common.sqlite_connection import connect_sqlite

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    verify = load("verify_audit_chain_no_fork",
                  "scripts/verify_audit_chain_no_fork.py")
    ok, detail = verify.selftest_detector()
    assert ok, detail
    missing = tmp_path / "missing.db"
    with pytest.raises(sqlite3.OperationalError):
        verify.open_read_only(str(missing))
    assert not missing.exists()

    life = load("lifespan_live_smoke", "scripts/lifespan_live_smoke.py")
    db = tmp_path / "x.db"
    conn = connect_sqlite(str(db))
    try:
        conn.execute("CREATE TABLE t (a INTEGER)")
        conn.execute("INSERT INTO t VALUES (7)")
        conn.commit()
    finally:
        conn.close()
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    assert life.db_rows(str(db), "SELECT a FROM t") == [(7,)]
    with pytest.raises(sqlite3.OperationalError):
        life.db_rows(str(missing), "SELECT 1")
    assert not missing.exists()
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before

    ack = load("audit_chain_key_e2e",
               "scripts/acceptance/audit_chain_key_e2e.py")
    dst = tmp_path / "copy.db"
    ack.copy_db(str(db), str(dst))
    assert life.db_rows(str(dst), "SELECT a FROM t") == [(7,)]
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before

    forge_db = tmp_path / "forge.db"
    conn = connect_sqlite(str(forge_db))
    try:
        conn.execute(
            "CREATE TABLE audit_events (seq INTEGER, event_id TEXT,"
            " event_type TEXT, principal_id TEXT, scope TEXT,"
            " timestamp TEXT, correlation_id TEXT, outcome TEXT,"
            " details TEXT, event_hash TEXT, prev_event_hash TEXT,"
            " hash_alg TEXT, link_hash TEXT)")
        conn.execute(
            "INSERT INTO audit_events VALUES (1,'e1','state','p','L0',"
            "'t','c','ok','{}','old',NULL,'hmac-sha256','oldlink')")
        conn.execute(
            "CREATE TABLE chain_state (id INTEGER, last_seq INTEGER,"
            " last_hash TEXT, last_link_hash TEXT)")
        conn.execute("INSERT INTO chain_state VALUES (1,1,'old','oldlink')")
        conn.execute("CREATE TABLE verification_checkpoints (id INTEGER)")
        conn.execute("INSERT INTO verification_checkpoints VALUES (1)")
        conn.commit()
    finally:
        conn.close()
    assert ack.forge_entire_chain(str(forge_db), declare_keyed=False) == 1
    assert life.db_rows(
        str(forge_db),
        "SELECT hash_alg, event_hash <> 'old' FROM audit_events",
    ) == [("sha256", 1)]
    assert life.db_rows(
        str(forge_db),
        "SELECT count(*) FROM verification_checkpoints") == [(0,)]


def test_batch4_verify_matrix_faces_real_db(tmp_path):
    # database-abf407fa497e: verify_p08b HC-01 probe end-to-end on a
    # real AuditStore (readonly stored-row read + writer tamper/
    # restore faces all PASS), and verify_p08 HC-01 with a real
    # persisted audit_store.db under a redirected REPO_ROOT --
    # persisted probe + snapshot backup faces read it without
    # mutating the source file.
    import hashlib
    import sys

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    p08b = load("verify_p08b_chain_matrix",
                "scripts/verify_p08b_chain_matrix.py")
    p08b.probe_hc01()
    assert p08b.RESULTS and all(ok for ok, _, _ in p08b.RESULTS), \
        p08b.RESULTS

    from src.kernels.audit import AuditEventType, AuditScope, AuditStore

    persisted = tmp_path / "audit_store.db"
    store = AuditStore(db_path=str(persisted))
    if hasattr(store, "initialize"):
        store.initialize()
    etype, scope = next(iter(AuditEventType)), next(iter(AuditScope))
    store.log_event(etype, "p-1", scope, "ok", details={"n": 1})
    store.log_event(etype, "p-2", scope, "ok", details={"n": 2})
    before = hashlib.sha256(persisted.read_bytes()).hexdigest()

    p08f = load("verify_p08_final_status_matrix",
                "scripts/verify_p08_final_status_matrix.py")
    p08f.REPO_ROOT = str(tmp_path)
    p08f.probe_hc01()
    facts = p08f.FACTS["HC-01"]
    assert facts["tamper"] == "DETECTED", facts
    assert facts["unknown_alg"] == "FAIL_CLOSED", facts
    assert "2 rows carry a declaration" in facts["migration"], facts
    assert "is_ok=True on 2 rows" in facts["runtime_artifact"], facts
    # Persisted source opened readonly + readonly backup source only.
    assert hashlib.sha256(persisted.read_bytes()).hexdigest() == before


def test_batch5_acceptance_backup_faces_real_db(tmp_path):
    # database-f35addaac233: acceptance backup e2e trio on real DBs --
    # cross_version readonly facts/kernel/marker (hash untouched),
    # migration readonly memory poll (missing never created),
    # routes_diff immutable archive count, checkpoint writer on a
    # WAL seed (data preserved, journal disciplined), readonly
    # path scan (missing never created).
    import hashlib
    import json as _json
    import sys
    import types

    from src.common.sqlite_connection import connect_sqlite

    sys.path.insert(0, str(ROOT / "scripts" / "acceptance"))

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    data_dir = tmp_path / "data"
    (data_dir / "workspace").mkdir(parents=True)
    account_db = data_dir / "workspace" / "account_memory.sqlite3"
    conn = connect_sqlite(str(account_db))
    try:
        conn.execute(
            "CREATE TABLE account_memory_migrations"
            " (name TEXT, completed_at TEXT, details TEXT)")
        conn.execute(
            "INSERT INTO account_memory_migrations VALUES"
            " ('legacy_kernel_memory_v1', 't0', ?)",
            (_json.dumps({"entries": 1, "skipped": 2}),))
        conn.execute("CREATE TABLE account_memory_entries (id TEXT)")
        conn.execute("INSERT INTO account_memory_entries VALUES ('m1')")
        conn.commit()
    finally:
        conn.close()
    memory_db = data_dir / "memory_store.db"
    conn = connect_sqlite(str(memory_db))
    try:
        conn.execute("CREATE TABLE memory_entries (tags TEXT)")
        conn.executemany(
            "INSERT INTO memory_entries VALUES (?)",
            [(_json.dumps(["agent:jarvis-root1"]),),
             (_json.dumps(["conversation"]),),
             (_json.dumps([]),)])
        conn.commit()
    finally:
        conn.close()
    before = (digest(account_db), digest(memory_db))

    cross = load("backup_cross_version_e2e",
                 "scripts/acceptance/backup_cross_version_e2e.py")
    facts = cross._db_facts(data_dir)
    assert facts["workspace/account_memory.sqlite3"]["counts"] == {
        "account_memory_entries": 1, "account_memory_migrations": 1}
    assert facts["memory_store.db"]["counts"] == {"memory_entries": 3}
    assert facts["conversation_store.db"] == {"exists": False}
    assert cross._legacy_kernel_rows(data_dir) == {
        "total": 3, "attributable": 1, "conversation": 1, "unowned": 1}
    marker = cross._migration_marker(data_dir)
    assert marker["details"] == {"entries": 1, "skipped": 2}
    assert (digest(account_db), digest(memory_db)) == before

    migration = load("backup_migration_e2e",
                     "scripts/acceptance/backup_migration_e2e.py")
    inst = types.SimpleNamespace(data_dir=data_dir)
    assert migration._wait_kernel_memory(inst, timeout=10) == 3
    missing_dir = tmp_path / "missing-data"
    missing_dir.mkdir()
    inst = types.SimpleNamespace(data_dir=missing_dir)
    assert migration._wait_kernel_memory(inst, timeout=0.5) == -1
    assert not (missing_dir / "memory_store.db").exists()
    assert digest(memory_db) == before[1]

    routes = load("backup_routes_diff_e2e",
                  "scripts/acceptance/backup_routes_diff_e2e.py")
    raw = account_db.read_bytes()
    assert routes._count(
        raw, "SELECT COUNT(*) FROM account_memory_entries") == 1
    vectors_db = tmp_path / "vectors.db"
    conn = connect_sqlite(str(vectors_db))
    try:
        conn.execute(
            "CREATE TABLE knowledge_vectors"
            " (document_id TEXT, note TEXT)")
        conn.executemany(
            "INSERT INTO knowledge_vectors VALUES (?, ?)",
            [("d1", "SRC-PATH-LEAK"), ("d1", "ok"), ("d2", "ok")])
        conn.commit()
    finally:
        conn.close()
    assert routes._knowledge_counts(vectors_db.read_bytes()) == (3, 2)
    vec_before = digest(vectors_db)
    hits = routes._sqlite_text_hits(vectors_db, ["SRC-PATH-LEAK"])
    assert hits == ["vectors.db:knowledge_vectors.note"]
    assert digest(vectors_db) == vec_before
    missing = tmp_path / "missing.db"
    assert routes._sqlite_text_hits(missing, ["x"]) == []
    assert not missing.exists()

    wal_db = tmp_path / "seed.db"
    conn = sqlite3.connect(str(wal_db))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE t (a INTEGER)")
        conn.execute("INSERT INTO t VALUES (7)")
        conn.commit()
    finally:
        conn.close()
    routes._checkpoint(wal_db)
    conn = connect_sqlite(str(wal_db))
    try:
        assert conn.execute("SELECT a FROM t").fetchall() == [(7,)]
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete"
    finally:
        conn.close()
    corrupt = tmp_path / "corrupt.db"
    corrupt.write_bytes(b"SQLite format 3\x00garbagegarbage")
    routes._checkpoint(corrupt)  # DatabaseError swallowed, as before


def test_batch6_ops_drill_faces_real_db(tmp_path):
    # database-63c395c53b0f: ops drill scripts on real DBs --
    # backup_restore_drill readonly db_count/snapshot_counts (hash
    # untouched, missing/corrupt -> -1, missing never created);
    # db_migration_drill stats/seed_tasks faces (FK-on seed with
    # goals-before-tasks, readonly stats integrity/fk/counts/hash),
    # its exact backup src/dst lines and bogus-revision writer line
    # executed from source, and the section-7 WAL face pinned bare.
    import ast
    import hashlib
    import sys

    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_backup_target,
        connect_sqlite_readonly,
    )

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def make_db(path, ddl_rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = connect_sqlite(str(path))
        try:
            for sql, rows in ddl_rows:
                conn.execute(sql)
                conn.executemany(rows[0], rows[1]) if rows else None
            conn.commit()
        finally:
            conn.close()

    spec = importlib.util.spec_from_file_location(
        "backup_restore_drill", ROOT / "scripts/ops/backup_restore_drill.py")
    drill = importlib.util.module_from_spec(spec)
    sys.modules["backup_restore_drill"] = drill
    spec.loader.exec_module(drill)

    data = tmp_path / "data"
    make_db(data / "company_space.db", [
        ("CREATE TABLE companies (id TEXT)", ("INSERT INTO companies VALUES (?)", [("c1",), ("c2",)])),
        ("CREATE TABLE company_spaces (id TEXT)", ("INSERT INTO company_spaces VALUES (?)", [("s1",), ("s2",)])),
        ("CREATE TABLE space_records (id TEXT)", ("INSERT INTO space_records VALUES (?)", [("r1",)])),
    ])
    make_db(data / "workbench.db", [
        ("CREATE TABLE bots (id TEXT)", ("INSERT INTO bots VALUES (?)", [("b1",), ("b2",)])),
    ])
    make_db(data / "conversation_store.db", [
        ("CREATE TABLE chat_sessions (id TEXT)", ("INSERT INTO chat_sessions VALUES (?)", [("x1",), ("x2",)])),
    ])
    make_db(data / "workspace" / "task_ledger.db", [
        ("CREATE TABLE tasks (id TEXT)", ("INSERT INTO tasks VALUES (?)", [("t1",), ("t2",)])),
    ])
    make_db(data / "permission_center.db", [
        ("CREATE TABLE approval_requests (request_id TEXT, status TEXT)",
         ("INSERT INTO approval_requests VALUES (?,?)",
          [("drill-appr-0", "approved"), ("drill-appr-1", "rejected")])),
    ])
    before = {str(p): digest(p) for p in sorted(data.rglob("*.db"))}
    counts = drill.snapshot_counts(data)
    assert counts == {"companies": 2, "spaces": 2, "space_records": 1,
                      "bots": 2, "chat_sessions": 2, "tasks": 2,
                      "approvals": 2, "approvals_approved": 1}, counts
    assert {str(p): digest(p) for p in sorted(data.rglob("*.db"))} == before
    missing = tmp_path / "missing.db"
    assert drill.db_count(missing, "SELECT COUNT(*) FROM t") == -1
    assert not missing.exists()  # readonly entry never creates
    corrupt = tmp_path / "corrupt.db"
    corrupt.write_bytes(b"SQLite format 3\x00garbagegarbage")
    assert drill.db_count(corrupt, "SELECT COUNT(*) FROM t") == -1
    assert drill.db_count(data / "workbench.db",
                          "SELECT COUNT(*) FROM nope") == -1

    # db_migration_drill runs its whole drill at import time, so its
    # migrated faces are exercised by extracting the real function
    # definitions / exact top-level lines from source, not copies.
    source = (ROOT / "scripts/ops/db_migration_drill.py").read_text()
    tree = ast.parse(source)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name in ("stats", "seed_tasks")]
    assert {n.name for n in funcs} == {"stats", "seed_tasks"}
    ns = {"hashlib": hashlib, "Path": pathlib.Path,
          "connect_sqlite": connect_sqlite,
          "connect_sqlite_readonly": connect_sqlite_readonly}
    exec(compile(ast.Module(body=funcs, type_ignores=[]),
                 "db_migration_drill-faces", "exec"), ns)

    mig = tmp_path / "mig.db"
    make_db(mig, [
        ("CREATE TABLE goals (id TEXT PRIMARY KEY, description TEXT,"
         " priority INTEGER, status TEXT, metadata TEXT,"
         " created_at TEXT, updated_at TEXT)", None),
        ("CREATE TABLE tasks (id TEXT PRIMARY KEY,"
         " goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,"
         " description TEXT, task_type TEXT, depends_on TEXT,"
         " status TEXT, priority INTEGER, metadata TEXT,"
         " created_at TEXT)", None),
        ("CREATE TABLE alembic_version (version_num TEXT)",
         ("INSERT INTO alembic_version VALUES (?)", [("011",)])),
    ])
    ns["seed_tasks"](mig, 5, "old001")  # FK on: goal seeded first
    mig_before = digest(mig)
    st = ns["stats"](mig)
    assert st["integ"] == [("ok",)] and st["fk"] == []
    assert st["ver"] == [("011",)]
    assert st["counts"]["tasks"] == 5 and st["counts"]["goals"] == 1
    assert digest(mig) == mig_before  # stats readonly, hash untouched

    bak = tmp_path / "bak.db"
    lines = [ln for ln in source.splitlines()
             if ln.startswith("src = connect_sqlite_readonly")
             or ln.startswith("dst = connect_sqlite_backup_target")]
    assert len(lines) == 2, lines
    exec("\n".join(lines), {"connect_sqlite_readonly": connect_sqlite_readonly,
                            "connect_sqlite_backup_target":
                                connect_sqlite_backup_target,
                            "fresh": mig, "bak": bak})
    assert ns["stats"](bak)["counts"] == st["counts"]
    assert ns["stats"](bak)["hashes"] == st["hashes"]
    assert digest(mig) == mig_before  # backup source never written

    bogus = [ln for ln in source.splitlines()
             if ln.startswith("c = connect_sqlite(str(fb))")]
    assert len(bogus) == 1, bogus
    fb = tmp_path / "fb.db"
    fb.write_bytes(mig.read_bytes())
    exec(bogus[0] + "\nc.commit(); c.close()",
         {"connect_sqlite": connect_sqlite, "fb": fb})
    assert ns["stats"](fb)["ver"] == [("999bogus",)]

    # Section-7 WAL face stays bare by disposition, pinned in source.
    assert "Deliberately bare (census batch 6 disposition" in source
    assert "pragma journal_mode=WAL" in source
    assert len(_CONNECT_RE.findall(source)) == 2


def test_batch7_forensic_probe_faces_real_db(tmp_path):
    # database-6d3b1e4247f8: forensic-probe scripts on real DBs --
    # derive_audit_view immutable source (hash + zero sidecars),
    # derive_decision_basis_view readonly copy/load (live WAL, path
    # with '?'), multiuser db_integrity readonly probes, e6b seed
    # writer under FK-on; forensics disposition pinned + truly run.
    import ast
    import hashlib
    import json
    import subprocess
    import sys
    import time
    import types
    from typing import Any, Dict

    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_readonly,
    )

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def load(name, rel):
        spec = importlib.util.spec_from_file_location(name, ROOT / rel)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        return mod

    audit_ddl = (
        "CREATE TABLE audit_events (event_id TEXT PRIMARY KEY,"
        " event_type TEXT, principal_id TEXT, scope TEXT,"
        " timestamp REAL, correlation_id TEXT, outcome TEXT,"
        " details TEXT, event_hash TEXT, prev_event_hash TEXT,"
        " created_at REAL, seq INTEGER, hash_alg TEXT)")

    # derive_audit_view: WAL-mode source, checkpointed + closed so no
    # sidecar pre-exists; immutable derivation must create none and
    # leave source bytes untouched.
    derive = load("derive_audit_view_b7", "scripts/derive_audit_view.py")
    src_db = tmp_path / "audit_store.db"
    conn = sqlite3.connect(str(src_db))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(audit_ddl)
        for i in range(3):
            rec = {"event_id": f"e{i}", "event_type": "state_change",
                   "principal_id": "sys", "scope": "L1",
                   "timestamp": 3000.5 + i, "correlation_id": f"c{i}",
                   "outcome": "ok", "details": None}
            conn.execute(
                "INSERT INTO audit_events VALUES (?,?,?,?,?,?,?,?,?,"
                "NULL,?,?,?)",
                (rec["event_id"], rec["event_type"], rec["principal_id"],
                 rec["scope"], rec["timestamp"], rec["correlation_id"],
                 rec["outcome"], None,
                 derive.canonical_content_hash(rec),
                 3000.0 + i, i + 1, "sha256"))
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()
    assert not (tmp_path / "audit_store.db-wal").exists()
    before = digest(src_db)
    result = derive.derive_audit_view(str(src_db), str(tmp_path / "out"))
    assert result["summary"]["total_records"] == 3
    assert digest(src_db) == before
    assert not (tmp_path / "audit_store.db-wal").exists()
    assert not (tmp_path / "audit_store.db-shm").exists()

    # derive_decision_basis_view: live WAL source (writer still open,
    # committed rows only in -wal) copied via readonly backup source;
    # '?' in the path proves URI escaping via the entry.
    basis = load("derive_decision_basis_view_b7",
                 "scripts/derive_decision_basis_view.py")
    live = tmp_path / "basis?live.db"
    writer = sqlite3.connect(str(live))
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute(audit_ddl)
        writer.execute(
            "INSERT INTO audit_events VALUES ('b1','grant','p','L0',"
            "4000.5,'cb','ok',?, 'h', NULL, 4000.0, 1, 'sha256')",
            (json.dumps({"grant_id": "g1"}),))
        writer.commit()
        assert pathlib.Path(str(live) + "-wal").exists()
        live_before = digest(live)
        working = basis.copy_source_readonly(str(live))
        try:
            events = basis.load_events(working)
        finally:
            pathlib.Path(working).unlink()
        assert [e["event_id"] for e in events] == ["b1"]
        assert events[0]["details"]["grant_id"] == "g1"
        assert digest(live) == live_before  # source never written
    finally:
        writer.close()

    # multiuser db_integrity: extracted real function (module import
    # would pull httpx/psutil + the whole e2e harness).
    source = (ROOT / "scripts/acceptance/"
              "multiuser_concurrency_e2e.py").read_text()
    assert len(_CONNECT_RE.findall(source)) == 0
    assert source.count("connect_sqlite_readonly(") == 3
    tree = ast.parse(source)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name == "db_integrity"]
    assert len(funcs) == 1
    ns = {"Path": pathlib.Path, "Dict": Dict, "Any": Any,
          "sqlite3": sqlite3, "Context": object,
          "connect_sqlite_readonly": connect_sqlite_readonly}
    exec(compile(ast.Module(body=funcs, type_ignores=[]),
                 "multiuser-db_integrity", "exec"), ns)
    root = tmp_path / "instance"
    root.mkdir()
    for name, ddl, rows in [
            ("conversations.sqlite3",
             "CREATE TABLE conversation_turns (turn INTEGER,"
             " principal_id TEXT)",
             "INSERT INTO conversation_turns VALUES (1, 'p')"),
            ("usage.sqlite3",
             "CREATE TABLE account_usage_events (id INTEGER)",
             "INSERT INTO account_usage_events VALUES (1), (2)")]:
        c = connect_sqlite(str(root / name))
        try:
            c.execute(ddl)
            c.execute(rows)
            c.commit()
        finally:
            c.close()
    hashes = {p.name: digest(p) for p in root.iterdir()}
    ctx = types.SimpleNamespace(
        instance=types.SimpleNamespace(root=str(root)))
    integrity = ns["db_integrity"](ctx)
    assert integrity["conversations.sqlite3"] == "ok"
    assert integrity["usage.sqlite3"] == "ok"
    assert integrity["usage_rows"] == 2
    assert "audit_store.db" not in integrity  # missing skipped
    assert {p.name: digest(p) for p in root.iterdir()} == hashes

    # e6b seed_tasks: extracted real function, FK-on writer entry
    # against a ledger-shaped DB (task_steps FK -> tasks).
    e6b_source = (ROOT / "scripts/e6b_check.py").read_text()
    assert len(_CONNECT_RE.findall(e6b_source)) == 0
    tree = ast.parse(e6b_source)
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name == "seed_tasks"]
    assert len(funcs) == 1
    ns = {"Path": pathlib.Path, "time": time, "sys": sys, "REPO": ROOT,
          "api": lambda *a, **k: (200, {})}
    exec(compile(ast.Module(body=funcs, type_ignores=[]),
                 "e6b-seed_tasks", "exec"), ns)
    e6b_tmp = tmp_path / "e6b"
    (e6b_tmp / "data").mkdir(parents=True)
    ledger = e6b_tmp / "data" / "jarvis_tasks.db"
    c = connect_sqlite(str(ledger))
    try:
        c.execute(
            "CREATE TABLE tasks (task_id TEXT PRIMARY KEY,"
            " goal_id TEXT NOT NULL, title TEXT, description TEXT,"
            " status TEXT, assignee_type TEXT, assignee_id TEXT,"
            " assignee_name TEXT, owner_account_id TEXT,"
            " created_at REAL, updated_at REAL, last_seen_at REAL)")
        c.execute(
            "CREATE TABLE task_steps (step_id TEXT PRIMARY KEY,"
            " task_id TEXT NOT NULL REFERENCES tasks(task_id)"
            " ON DELETE CASCADE, step_key TEXT, seq INTEGER,"
            " name TEXT, status TEXT, last_seen_at REAL)")
        c.commit()
    finally:
        c.close()
    ns["seed_tasks"](str(e6b_tmp), "tok")
    c = connect_sqlite_readonly(ledger)
    try:
        assert c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 3
        assert c.execute(
            "SELECT COUNT(*) FROM task_steps").fetchone()[0] == 2
        assert c.execute("PRAGMA foreign_key_check").fetchall() == []
        mode = c.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete"
    finally:
        c.close()

    # forensics disposition: pinned bare, NEVER-imports-src intact,
    # and truly run against a synthetic frozen store (hash intact).
    forensics = (ROOT / "scripts/"
                 "forensics_evidence_store_pollution.py").read_text()
    assert "Deliberately bare (census batch 7 disposition" in forensics
    assert "NEVER imports ``src/*``" in forensics
    assert "from src" not in forensics and "import src" not in forensics
    assert len(_CONNECT_RE.findall(forensics)) == 1
    frozen = tmp_path / "frozen.db"
    c = connect_sqlite(str(frozen))
    try:
        c.execute(audit_ddl)
        c.execute("CREATE TABLE chain_state (id INTEGER PRIMARY KEY,"
                  " last_seq INTEGER, last_hash TEXT)")
        c.execute(
            "INSERT INTO audit_events VALUES ('f1','state_change',"
            "'sys','L1',5000.5,'cf','ok',NULL,'h',NULL,5000.0,1,"
            "'sha256')")
        c.execute("INSERT INTO chain_state VALUES (1, 1, 'abc123')")
        c.commit()
    finally:
        c.close()
    frozen_before = digest(frozen)
    proc = subprocess.run(
        [sys.executable,
         str(ROOT / "scripts/forensics_evidence_store_pollution.py"),
         str(frozen)],
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert "[total events] 1" in proc.stdout
    assert "FORENSICS COMPLETE" in proc.stdout
    assert digest(frozen) == frozen_before


def test_batch8_bench_faces_real_db(tmp_path):
    # database-5c1ee2677767: bench scripts on real DBs --
    # backup_scale readonly db_facts (counts, hashes untouched,
    # missing DB never created, hot WAL readable), session_scale
    # seed writer + readonly index stats against the real
    # ConversationStore schema; raw-ceiling dispositions pinned and
    # truly run (bench_raw_batch rows, coldstart raw matrix).
    import ast
    import hashlib
    import json
    import os
    import sys
    import time
    from typing import Any, Dict, List, Optional, Tuple

    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_readonly,
    )

    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def extract(rel, names, ns):
        source = (ROOT / rel).read_text()
        tree = ast.parse(source)
        funcs = [n for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name in names]
        assert {n.name for n in funcs} == set(names), rel
        exec(compile(ast.Module(body=funcs, type_ignores=[]),
                     rel, "exec"), ns)
        return source

    # backup_scale_bench: extracted real functions (module import
    # would pull psutil + the whole backup e2e harness).
    ns = {"Path": pathlib.Path, "Dict": Dict, "Any": Any,
          "Optional": Optional, "json": json, "sqlite3": sqlite3,
          "time": time,
          "connect_sqlite_readonly": connect_sqlite_readonly}
    source = extract("scripts/acceptance/backup_scale_bench.py",
                     {"_connect_with_retry", "db_facts"}, ns)
    assert len(_CONNECT_RE.findall(source)) == 0
    data = tmp_path / "data"
    (data / "workspace").mkdir(parents=True)
    (data / "data").mkdir()
    (data / "workspace" / "jarvis_employees.json").write_text(
        json.dumps({"employees": {"jarvis-default": {}, "e1": {}}}))
    seed_specs = [
        (data / "workspace" / "account_memory.sqlite3",
         "CREATE TABLE account_memory_entries (owner TEXT)",
         [("root1",), ("root1",), ("alice",)]),
        (data / "data" / "knowledge_vectors.sqlite3",
         "CREATE TABLE knowledge_vectors (metadata TEXT)",
         [(json.dumps({"owner_account_id": "root1",
                       "document_id": "d1"}),),
          (json.dumps({"owner_account_id": "root1",
                       "document_id": "d1"}),),
          (json.dumps({"owner_account_id": "alice",
                       "document_id": "d2"}),)]),
        (data / "conversation_store.db",
         "CREATE TABLE conversation_turns (id INTEGER)",
         [(1,), (2,), (3,), (4,)]),
    ]
    for path, ddl, rows in seed_specs:
        c = connect_sqlite(str(path))
        try:
            c.execute(ddl)
            c.executemany(
                f"INSERT INTO {ddl.split()[2]} VALUES (?)", rows)
            c.commit()
        finally:
            c.close()
    hashes = {str(p): digest(p) for p, _, _ in seed_specs}
    facts = ns["db_facts"](data)
    assert facts["employees"] == 1 and facts["employees_all"] == 2
    assert facts["memory"] == {"root1": 2, "alice": 1}
    assert facts["knowledge"] == {"root1": 1, "alice": 1}
    assert facts["knowledge_chunks"] == 3
    assert facts["conversations"] == 4
    assert {str(p): digest(p) for p, _, _ in seed_specs} == hashes
    # Missing DB: readonly entry never creates it; retry exhausts loud.
    missing = tmp_path / "missing.db"
    with pytest.raises(RuntimeError):
        ns["_connect_with_retry"](missing, attempts=2)
    assert not missing.exists()
    # Hot WAL (writer still open, committed row only in -wal): the
    # readonly probe reads it, exactly the just-stopped-gateway shape.
    hot = tmp_path / "hot.db"
    writer = sqlite3.connect(str(hot))
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("CREATE TABLE t (x INTEGER)")
        writer.execute("INSERT INTO t VALUES (42)")
        writer.commit()
        assert pathlib.Path(str(hot) + "-wal").exists()
        conn = ns["_connect_with_retry"](hot, attempts=2)
        try:
            assert conn.execute("SELECT x FROM t").fetchone()[0] == 42
            with pytest.raises(sqlite3.Error):
                conn.execute("INSERT INTO t VALUES (43)")
        finally:
            conn.close()
    finally:
        writer.close()

    # session_scale_baseline: extracted _seed/_index_stats against
    # the real ConversationStore schema (import inside _seed).
    session_source = (ROOT / "scripts/acceptance/"
                      "session_scale_baseline.py").read_text()
    assert len(_CONNECT_RE.findall(session_source)) == 0
    topics = None
    for node in ast.parse(session_source).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "TOPICS"
                for t in node.targets):
            topics = ast.literal_eval(node.value)
    assert topics
    ns2 = {"os": os, "time": time, "sqlite3": sqlite3,
           "Dict": Dict, "Any": Any, "List": List, "Tuple": Tuple,
           "Optional": Optional, "TOPICS": topics,
           "connect_sqlite": connect_sqlite,
           "connect_sqlite_readonly": connect_sqlite_readonly}
    extract("scripts/acceptance/session_scale_baseline.py",
            {"_seed", "_index_stats"}, ns2)
    conv_db = tmp_path / "conversation.db"
    seed = ns2["_seed"](str(conv_db), "root1", 3, 4)
    assert seed["rows"] == 12 and seed["sessions"] == 3
    assert seed["db_bytes"] == conv_db.stat().st_size
    assert "idx_conv_principal" in seed["indexes"]
    conn = connect_sqlite_readonly(conv_db)
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM conversation_turns").fetchone()[0] == 12
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert str(mode).lower() == "delete"  # store shape, not WAL
    finally:
        conn.close()
    assert not pathlib.Path(str(conv_db) + "-wal").exists()
    stats = ns2["_index_stats"](str(conv_db))
    assert stats["db_bytes"] == conv_db.stat().st_size
    assert stats["index_bytes"] is None or stats["index_bytes"] >= 0

    # bench_audit_chain disposition: pinned bare, raw ceiling truly
    # run (extracted; module import would pull the audit kernel).
    bench_source = (ROOT / "scripts/bench_audit_chain.py").read_text()
    assert "Deliberately bare (census batch 8 disposition" in bench_source
    assert len(_CONNECT_RE.findall(bench_source)) == 1
    ns3 = {"sqlite3": sqlite3, "time": time}
    extract("scripts/bench_audit_chain.py", {"bench_raw_batch"}, ns3)
    raw_db = tmp_path / "raw.db"
    eps = ns3["bench_raw_batch"](str(raw_db), 200, batch=50)
    assert eps > 0
    conn = connect_sqlite_readonly(raw_db)
    try:
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 200
        # Bare defaults define the ceiling: DELETE + synchronous FULL.
        assert str(conn.execute(
            "PRAGMA journal_mode").fetchone()[0]).lower() == "delete"
    finally:
        conn.close()
    bare = sqlite3.connect(str(raw_db))
    try:
        assert bare.execute("PRAGMA synchronous").fetchone()[0] == 2
    finally:
        bare.close()

    # measure_coldstart_fsync disposition: pinned bare, raw matrix
    # truly run via audit_bench with tiny n (stdlib-only module).
    cold_source = (ROOT / "scripts/"
                   "measure_coldstart_fsync.py").read_text()
    assert "Deliberately bare (census batch 8 disposition" in cold_source
    assert len(_CONNECT_RE.findall(cold_source)) == 1
    assert '"PERSIST", "FULL"' in cold_source
    assert '"TRUNCATE", "FULL"' in cold_source
    spec = importlib.util.spec_from_file_location(
        "measure_coldstart_fsync_b8",
        ROOT / "scripts/measure_coldstart_fsync.py")
    cold = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = cold
    spec.loader.exec_module(cold)
    cwd_before = os.getcwd()
    env_before = {k: os.environ.get(k)
                  for k in ("AUDIT_DB_PATH", "JARVIS_DATA_DIR")}
    try:
        result = cold.audit_bench(tmp_path / "cold", 3)
    finally:
        os.chdir(cwd_before)
        for key, value in env_before.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    assert result["verify_ok"] is True
    # 3 single appends + 20 threads x 5 concurrent appends.
    assert result["verify_count"] == 103
    assert result["concurrent_errors"] == []
    assert set(result["raw_sqlite_delete"]) == {
        "DELETE/FULL", "DELETE/NORMAL",
        "PERSIST/FULL", "TRUNCATE/FULL"}
    for dist in result["raw_sqlite_delete"].values():
        assert dist["n"] == 3 and dist["p50_ms"] >= 0


def test_terminal_disposition_audit_real_db(tmp_path):
    # database-0840cb322792: every one of the 13 remaining bare
    # connects is a terminal disposition with its reason pinned in
    # source; the one non-terminal call found (chaos holder) was
    # migrated to the sole entry in the same diff (14 -> 13).
    # Per-call table (file, count, terminal reason):
    # - sqlite_connection x2: readonly + backup-target entry
    #   bodies themselves; migrating is recursion.
    # - sqlite_no_mmap x1: underlying writer entry body that
    #   connect_sqlite delegates to.
    # - chaos_drill x1: writer short timeout=0.2 lock contention;
    #   entry busy_timeout would mask the busy classification.
    # - autonomous_scheduler x1: stdlib-only own-DB entry body
    #   mirroring the same pragmas inline.
    # - bench_audit_chain / measure_coldstart_fsync x1+1: raw
    #   ceiling / raw journal-synchronous matrix definitions.
    # - forensics_evidence_store_pollution x1: NEVER-imports-src
    #   evidence contract on a throwaway byte-copy.
    # - db_migration_drill x2: concurrent-WAL face; writer entry
    #   forces journal DELETE and destroys the WAL under test.
    # - upgrade_drill x3: cross-tree stdlib-only drill of any
    #   checkout incl. old-form trees predating the sole entry;
    #   throwaway drill copies only, never a live store.
    import ast

    from src.common.atomic_write import is_database_busy
    from src.common.sqlite_connection import (
        connect_sqlite,
        connect_sqlite_backup_target,
        connect_sqlite_readonly,
    )
    from src.common.sqlite_no_mmap import connect_no_mmap

    pins = {
        "src/reliability/chaos_drill.py":
            "Terminal disposition (census batch 9 audit",
        "scripts/autonomous_scheduler.py":
            "Registered entry body for its own DB",
        "scripts/bench_audit_chain.py":
            "Deliberately bare (census batch 8 disposition",
        "scripts/forensics_evidence_store_pollution.py":
            "Deliberately bare (census batch 7 disposition",
        "scripts/measure_coldstart_fsync.py":
            "Deliberately bare (census batch 8 disposition",
        "scripts/ops/db_migration_drill.py":
            "Deliberately bare (census batch 6 disposition",
        "scripts/upgrade_drill.py":
            "Deliberately bare (census batch 9 terminal disposition",
    }
    for rel, pin in pins.items():
        source = (ROOT / rel).read_text()
        assert pin in source, rel
        assert len(_CONNECT_RE.findall(source)) == \
            BARE_CONNECT_REGISTRY[rel][0], rel
    # Entry bodies: sole-entry definition, not a bypass.
    entry = (ROOT / "src/common/sqlite_connection.py").read_text()
    assert "唯一入口" in entry
    assert "def connect_sqlite_readonly" in entry
    assert "def connect_sqlite_backup_target" in entry
    no_mmap = (ROOT / "src/common/sqlite_no_mmap.py").read_text()
    assert "def connect_no_mmap" in no_mmap
    assert "from src.common.sqlite_no_mmap import connect_no_mmap" \
        in entry

    # Entry bodies truly run with discipline read back.
    db = tmp_path / "entry.db"
    conn = connect_no_mmap(str(db))
    try:
        conn.execute("CREATE TABLE t (v TEXT)")
        conn.execute("INSERT INTO t VALUES ('x')")
        conn.commit()
        assert str(conn.execute(
            "PRAGMA journal_mode").fetchone()[0]).lower() == "delete"
        assert conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 10000
    finally:
        conn.close()
    conn = connect_sqlite_readonly(db)
    try:
        assert conn.execute("SELECT v FROM t").fetchall() == [("x",)]
        assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.Error):
            conn.execute("INSERT INTO t VALUES ('y')")
    finally:
        conn.close()
    missing = tmp_path / "missing.db"
    with pytest.raises(sqlite3.Error):
        connect_sqlite_readonly(missing)
    assert not missing.exists()
    target = tmp_path / "target.db"
    src_conn = connect_sqlite(str(db))
    dst_conn = connect_sqlite_backup_target(target)
    try:
        assert dst_conn.execute(
            "PRAGMA busy_timeout").fetchone()[0] == 10000
        assert dst_conn.execute("PRAGMA mmap_size").fetchone()[0] == 0
        src_conn.backup(dst_conn)
    finally:
        src_conn.close()
        dst_conn.close()
    conn = connect_sqlite_readonly(target)
    try:
        assert conn.execute("SELECT v FROM t").fetchall() == [("x",)]
    finally:
        conn.close()

    # Chaos face truly run (extracted; module import pulls the TS
    # judgement contract): holder via sole entry, writer bare
    # short-timeout still classified busy, recovery rows intact.
    chaos_source = (ROOT / "src/reliability/chaos_drill.py").read_text()
    assert "holder = connect_sqlite(str(db), timeout=5)" in chaos_source
    assert "writer = sqlite3.connect(str(db), timeout=0.2)" \
        in chaos_source
    tree = ast.parse(chaos_source)
    funcs = [n for n in tree.body
             if isinstance(n, ast.FunctionDef)
             and n.name == "_drill_db_lock"]
    assert len(funcs) == 1
    checks = []
    ns = {
        "Path": pathlib.Path,
        "Dict": dict,
        "Any": object,
        "sqlite3": sqlite3,
        "connect_sqlite": connect_sqlite,
        "is_database_busy": is_database_busy,
        "_check": lambda method, params, messages: checks.append(
            (method, params)),
        "_num_fact": lambda value: {"kind": "int", "num": str(value)},
    }
    exec(compile(ast.Module(body=funcs, type_ignores=[]),
                 "chaos_drill.py", "exec"), ns)
    result = ns["_drill_db_lock"](tmp_path / "chaos")
    assert result["classified_busy"] is True
    assert result["rows_after_recovery"] == 2
    assert result["integrity_check"] == "ok"
    assert [c[0] for c in checks] == ["db_busy", "db_recovered"]
    assert all(c[1].get("busy", True) for c in checks)

    # upgrade_drill truly run on a synthetic old-form DB: stdlib
    # only (no src import), seed/sql/revision/integrity faces work
    # bare exactly as the cross-tree contract requires.
    upgrade_source = (ROOT / "scripts/upgrade_drill.py").read_text()
    assert "from src" not in upgrade_source
    assert "import src" not in upgrade_source
    spec = importlib.util.spec_from_file_location(
        "upgrade_drill_b9", ROOT / "scripts/upgrade_drill.py")
    drill = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(drill)
    old_db = tmp_path / "old.db"
    conn = connect_sqlite(str(old_db))
    try:
        conn.execute("CREATE TABLE alembic_version "
                     "(version_num VARCHAR(32) NOT NULL)")
        conn.execute("INSERT INTO alembic_version VALUES ('006')")
        conn.execute("CREATE TABLE rbac_users (id TEXT PRIMARY KEY, "
                     "username TEXT, email TEXT, password_hash TEXT, "
                     "is_active INTEGER, is_superuser INTEGER, "
                     "metadata TEXT)")
        conn.execute("CREATE TABLE goals (id TEXT PRIMARY KEY, "
                     "title TEXT, description TEXT, status TEXT)")
        conn.execute("CREATE TABLE tasks (id TEXT PRIMARY KEY, "
                     "goal_id TEXT, description TEXT, task_type TEXT, "
                     "status TEXT, depends_on TEXT, metadata TEXT)")
        conn.commit()
    finally:
        conn.close()
    counts = drill.seed(old_db)
    assert counts == {"rbac_users": 1, "goals": 1, "tasks": 1}
    assert drill.revision_of(old_db) == "006"
    assert drill.integrity_ok(old_db) is True
    assert drill.row_counts(old_db, counts) == counts
    assert drill.sql(
        old_db,
        "SELECT username FROM rbac_users WHERE id='DRILL-user-1'"
    ) == [("drill_admin",)]
