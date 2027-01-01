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
snapshot backup faces): total 46, verify category zero. Any new
file, new
call, or alias import turns red; migrating a file to
``src.common.sqlite_connection`` shrinks the registry in the same diff.

Categories (authority for staying bare):
- entry-body: the single connection entry itself / scheduler own-DB
  stdlib entry mirroring the same pragmas inline.
- drill-exemption: deliberate short-timeout lock contention (chaos).
- acceptance/bench/verify/drill: throwaway or snapshot DBs created by
  the script itself; no live-store dual-write.
- forensic-probe: read-only/immutable/copy-first inspection of a live
  DB; never writes the source.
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
    "src/reliability/chaos_drill.py": (2, "drill-exemption"),
    "scripts/autonomous_scheduler.py": (1, "entry-body"),
    "scripts/acceptance/backup_cross_version_e2e.py": (3, "acceptance"),
    "scripts/acceptance/backup_migration_e2e.py": (1, "acceptance"),
    "scripts/acceptance/backup_routes_diff_e2e.py": (3, "acceptance"),
    "scripts/acceptance/backup_scale_bench.py": (1, "bench"),
    "scripts/acceptance/multiuser_concurrency_e2e.py": (3, "forensic-probe"),
    "scripts/acceptance/session_scale_baseline.py": (2, "bench"),
    "scripts/bench_audit_chain.py": (1, "bench"),
    "scripts/derive_audit_view.py": (3, "forensic-probe"),
    "scripts/derive_decision_basis_view.py": (3, "forensic-probe"),
    "scripts/e6b_check.py": (1, "forensic-probe"),
    "scripts/forensics_evidence_store_pollution.py": (1, "forensic-probe"),
    "scripts/measure_coldstart_fsync.py": (1, "bench"),
    "scripts/ops/backup_restore_drill.py": (5, "drill"),
    "scripts/ops/db_migration_drill.py": (9, "drill"),
    "scripts/upgrade_drill.py": (3, "drill"),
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
    # Alias imports bypass the census shape; only the registered
    # monkeypatch harness in backup_migration_e2e may use one.
    assert aliases == {"scripts/acceptance/backup_migration_e2e.py"}
    assert sum(expected.values()) == 46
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
    assert cats == {"entry-body": 3, "drill-exemption": 1,
                    "acceptance": 3, "bench": 4,
                    "forensic-probe": 5, "drill": 3}, cats
    assert "verify" not in cats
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
