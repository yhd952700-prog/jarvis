#!/usr/bin/env python3
"""DB migration/backup isolation drill (route H, 2026-12-31).

Fresh init, old-version upgrade (every revision 001..head-1) with data, online backup,
encrypted roundtrip, independent restore, per-table count+hash consistency,
downgrade/re-upgrade, downgrade-to-base, malformed DATABASE_URL refusal,
bogus-revision failure + `stamp --purge` recovery, concurrent WAL writers.
Runs only in a temp dir; never touches a production database.
Requires the [migrations] extra (alembic + sqlalchemy).
Usage: python scripts/ops/db_migration_drill.py [--keep]
Exit 0 = all checks pass."""
import ast, hashlib, os, shutil, sqlite3, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
# Sole connection entry (H census batch 6): readonly stats/probes,
# writer seed/bogus-revision faces, readonly backup source
# (query_only off for the backup API) + backup-target destination.
# The section-7 concurrent-WAL face stays bare on purpose (see there).
from src.common.sqlite_connection import (  # noqa: E402
    connect_sqlite, connect_sqlite_backup_target,
    connect_sqlite_readonly)
PY = sys.executable
import tempfile
ROOT = Path(tempfile.mkdtemp(prefix="jarvis-db-drill-"))
# Head is derived from the chain, never hardcoded: a hardcoded 008
# silently went stale when 009/010 landed (old-data compat 2026-12-31).
import re as _re
_REVS = sorted(_re.match(r"(\d+)_", f.name).group(1)
               for f in (REPO / "alembic" / "versions").glob("[0-9]*_*.py"))
HEAD = _REVS[-1]
print("drill root:", ROOT)
CHECKS = []

def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}", flush=True)
    return ok

def alembic(db: Path, *args, expect=0):
    env = dict(os.environ, DATABASE_URL=f"sqlite:///{db}",
               PYTHONPATH=os.environ.get("PYTHONPATH","")+os.pathsep+str(REPO))
    r = subprocess.run([PY, "-m", "alembic", *args], cwd=REPO, env=env,
                       capture_output=True, text=True, timeout=300)
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    print("  alembic", " ".join(args), "rc", r.returncode, "|", " / ".join(tail))
    if expect is not None:
        check(f"alembic {' '.join(args)} rc={expect}", r.returncode == expect)
    return r

def stats(db: Path):
    c = connect_sqlite_readonly(db)
    tables = [r[0] for r in c.execute(
        "select name from sqlite_master where type='table' order by name")]
    idx = c.execute("select count(*) from sqlite_master where type='index'").fetchone()[0]
    integ = c.execute("pragma integrity_check").fetchall()
    fk = c.execute("pragma foreign_key_check").fetchall()
    ver = c.execute("select version_num from alembic_version").fetchall()
    counts, hashes = {}, {}
    for t in tables:
        rows = c.execute(f'select * from "{t}"').fetchall()
        counts[t] = len(rows)
        hashes[t] = hashlib.sha256(repr(sorted(rows, key=repr)).encode()).hexdigest()[:16]
    c.close()
    return dict(tables=tables, idx=idx, integ=integ, fk=fk, ver=ver,
                counts=counts, hashes=hashes)

def seed_tasks(db: Path, n=5, prefix="drill"):
    c = connect_sqlite(str(db))
    gcols = [r[1] for r in c.execute("pragma table_info(goals)")]
    gvals = dict(id="g1", description="drill goal", priority=1, status="active",
                 metadata="{}", created_at="2026-12-31 00:00:00",
                 updated_at="2026-12-31 00:00:00")
    gu = [k for k in gvals if k in gcols]
    c.execute(f"insert or ignore into goals ({','.join(gu)}) values ({','.join('?'*len(gu))})",
              [gvals[k] for k in gu])
    cols = [r[1] for r in c.execute("pragma table_info(tasks)")]
    for i in range(n):
        vals = dict(id=f"{prefix}-{i}", goal_id="g1", description=f"seed {i}",
                    task_type="drill", depends_on="[]", status="pending",
                    priority=1, metadata="{}", created_at="2026-12-31 00:00:00")
        use = [k for k in vals if k in cols]
        c.execute(f"insert into tasks ({','.join(use)}) values ({','.join('?'*len(use))})",
                  [vals[k] for k in use])
    c.commit(); c.close()

t0 = time.time()
# 1 fresh (already upgraded once; redo clean for evidence)
fresh = ROOT / "fresh2/jarvis_ai_os.db"; fresh.parent.mkdir(parents=True, exist_ok=True)
if fresh.exists(): fresh.unlink()
alembic(fresh, "upgrade", "head")
s = stats(fresh)
check("fresh integrity ok", s["integ"] == [("ok",)], str(s["integ"]))
check("fresh fk clean", s["fk"] == [], f"fk violations={len(s['fk'])}")
check(f"fresh version {HEAD}", s["ver"] == [(HEAD,)], str(s["ver"]))
print(f"  fresh tables={len(s['tables'])} indexes={s['idx']}")
# orm metadata vs db tables
env = dict(os.environ, PYTHONPATH=os.environ.get("PYTHONPATH","")+os.pathsep+str(REPO))
r = subprocess.run([PY, "-c",
    "from src.integrations.orm_models import Base;print(sorted(Base.metadata.tables))"],
    cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
orm = ast.literal_eval(r.stdout.strip()) if r.returncode == 0 else []
db_tables = [t for t in s["tables"] if t not in ("alembic_version", "alembic_baseline_tables")]
print(f"  orm_tables={len(orm)} db_tables={len(db_tables)} orm_only={sorted(set(orm)-set(db_tables))} db_only={sorted(set(db_tables)-set(orm))[:20]}")
check("orm metadata importable", r.returncode == 0, r.stderr.strip()[-200:])

# 2 old-version upgrades with data: 001, 005, 006 -> head, rows preserved
for rev in _REVS[:-1]:  # every old revision -> head, data preserved
    db = ROOT / f"old{rev}/db.db"; db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists(): db.unlink()
    alembic(db, "upgrade", rev)
    seed_tasks(db, 5, f"old{rev}")
    before = stats(db)["counts"]["tasks"]
    alembic(db, "upgrade", "head")
    st = stats(db)
    check(f"old {rev}->head rows preserved", st["counts"]["tasks"] == before == 5,
          f"before={before} after={st['counts']['tasks']} ver={st['ver']}")
    check(f"old {rev}->head integrity+fk", st["integ"] == [("ok",)] and st["fk"] == [])

# 3 backup (sqlite online backup API) + sha256, seed fresh first
seed_tasks(fresh, 7, "fresh")
src = connect_sqlite_readonly(fresh, query_only=False)
bak = ROOT / "backup/jarvis_ai_os.bak.db"; bak.parent.mkdir(parents=True, exist_ok=True)
if bak.exists(): bak.unlink()
dst = connect_sqlite_backup_target(bak); src.backup(dst); dst.close(); src.close()
sha = hashlib.file_digest(bak.open("rb"), "sha256").hexdigest()
print(f"  backup bytes={bak.stat().st_size} sha256={sha}")
check("backup created", bak.stat().st_size > 0)
# encrypted roundtrip via repo backup_manager if importable
r = subprocess.run([PY, "-c", """
from src.backup.backup_manager import derive_backup_key, encrypt_backup_bytes, decrypt_backup_bytes
import inspect
print(inspect.signature(derive_backup_key)); print(inspect.signature(encrypt_backup_bytes))
"""], cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
print("  backup_manager signatures:", (r.stdout + r.stderr).strip()[-300:])
r = subprocess.run([PY, "-c", """
import hashlib, os
from src.backup.backup_manager import derive_backup_key, encrypt_backup_bytes, decrypt_backup_bytes
import sys; raw = open(sys.argv[1],'rb').read()
key = derive_backup_key('drill-passphrase', os.urandom(16))
blob = encrypt_backup_bytes(raw, key)
open(sys.argv[2],'wb').write(blob)
back = decrypt_backup_bytes(blob, key)
print('enc_bytes', len(blob), 'roundtrip', back == raw,
      'sha', hashlib.sha256(back).hexdigest())
""", str(bak), str(bak.parent / "backup.enc")], cwd=REPO, env=env,
        capture_output=True, text=True, timeout=300)
print(" ", (r.stdout + r.stderr).strip()[-300:])
check("encrypted backup roundtrip", r.returncode == 0 and "roundtrip True" in r.stdout)

# 4 independent restore + 5 consistency (per-table count+hash)
rest = ROOT / "restored/jarvis_ai_os.db"; rest.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(bak, rest)
check("restore sha matches backup",
      hashlib.file_digest(rest.open("rb"), "sha256").hexdigest() == sha)
a, b = stats(fresh), stats(rest)
check("restore integrity+fk", b["integ"] == [("ok",)] and b["fk"] == [])
check("consistency counts equal", a["counts"] == b["counts"],
      f"tables={len(a['counts'])} tasks={b['counts'].get('tasks')}")
check("consistency hashes equal", a["hashes"] == b["hashes"])

# 6 rollback: downgrade head->006 then re-upgrade; data survives
rb = ROOT / "rollback/db.db"; rb.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(fresh, rb)
alembic(rb, "downgrade", "006")
_rc = connect_sqlite_readonly(rb)
cols = [r[1] for r in _rc.execute("pragma table_info(tasks)")]; _rc.close()
check("downgrade 006 drops due_date", "due_date" not in cols)
alembic(rb, "upgrade", "head")
st = stats(rb)
check("re-upgrade head rows+ver", st["counts"]["tasks"] == 7 and st["ver"] == [(HEAD,)],
      f"tasks={st['counts']['tasks']} ver={st['ver']}")
# full downgrade to base then upgrade head (empty-schema rollback)
alembic(rb, "downgrade", "base", expect=None)
st = stats(rb) if rb.exists() else None
print(f"  after downgrade base: tables={len(st['tables']) if st else 'n/a'} ver={st['ver'] if st else 'n/a'}")
alembic(rb, "upgrade", "head")
st = stats(rb)
check("base->head integrity", st["integ"] == [("ok",)] and st["ver"] == [(HEAD,)],
      f"tables={len(st['tables'])}")

# 6b failure drills: malformed DATABASE_URL refused; bogus revision then stamp recovery
env_bad = dict(os.environ, DATABASE_URL="not-a-url", PYTHONPATH=os.environ.get("PYTHONPATH","")+os.pathsep+str(REPO))
r = subprocess.run([PY, "-m", "alembic", "upgrade", "head"], cwd=REPO, env=env_bad,
                   capture_output=True, text=True, timeout=120)
check("malformed DATABASE_URL refused", r.returncode != 0,
      (r.stdout + r.stderr).strip().splitlines()[-1][:160])
fb = ROOT / "fail/db.db"; fb.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(fresh, fb)
c = connect_sqlite(str(fb)); c.execute("update alembic_version set version_num='999bogus'")
c.commit(); c.close()
r = alembic(fb, "upgrade", "head", expect=None)
check("bogus revision upgrade fails loudly", r.returncode != 0)
t_rec = time.time()
# plain `stamp <head>` fails here: alembic cannot locate the bogus
# current revision. --purge erases the version table first (verified).
alembic(fb, "stamp", "--purge", HEAD)
alembic(fb, "upgrade", "head")
st = stats(fb)
check("stamp recovery rows intact", st["counts"]["tasks"] == 7 and st["integ"] == [("ok",)],
      f"recovery_s={time.time()-t_rec:.1f}")

# 7 concurrent writers WAL + busy_timeout
# Deliberately bare (census batch 6 disposition, pinned in
# tests/test_h_bare_connect_fk_audit.py): this face drills WAL
# multi-process writers themselves -- the sole writer entry
# switches journal_mode back to DELETE (no-mmap charter), which
# would destroy the WAL concurrency under test, and the
# backup-target entry must not be abused as a generic WAL
# writer. Same class as session_scale/backup_scale WAL faces.
conc = ROOT / "conc/db.db"; conc.parent.mkdir(parents=True, exist_ok=True)
if conc.exists(): conc.unlink()
c = sqlite3.connect(conc)
c.execute("pragma journal_mode=WAL"); c.execute("create table t(id text primary key, v int)")
c.commit(); c.close()
def writer(w):
    c = sqlite3.connect(conc, timeout=30)
    c.execute("pragma busy_timeout=10000")
    for i in range(50):
        c.execute("insert into t values (?,?)", (f"w{w}-{i}", i)); c.commit()
    c.close(); return w
with ProcessPoolExecutor(max_workers=4) as ex:
    list(ex.map(writer, range(4)))
_rc = connect_sqlite_readonly(conc)
n = _rc.execute("select count(*) from t").fetchone()[0]; _rc.close()
check("concurrent 4x50 writes", n == 200, f"rows={n}")

if "--keep" not in sys.argv:
    shutil.rmtree(ROOT, ignore_errors=True)
passed = sum(1 for _, ok in CHECKS if ok)
print(f"RESULT {passed}/{len(CHECKS)} checks pass, elapsed={time.time()-t0:.1f}s")
for name, ok in CHECKS:
    if not ok: print("FAILED:", name)
sys.exit(0 if passed == len(CHECKS) else 1)
