"""H owner CREATE 登记守卫：src 普查与登记逐字一致。"""
import collections
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAT = re.compile(
    r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?["\'`]?([A-Za-z_][A-Za-z0-9_]*)\s*\(',
    re.I,
)


def _census():
    creates = collections.defaultdict(set)
    for p in sorted((ROOT / "src").rglob("*.py")):
        for m in PAT.finditer(p.read_text(errors="ignore")):
            creates[m.group(1).lower()].add(str(p.relative_to(ROOT)))
    creates.pop("t", None)  # chaos drill 临时表，非持久表
    return {k: tuple(sorted(v)) for k, v in creates.items()}


def test_owner_create_registry_matches_census():
    from src.integrations.owner_create_tables import OWNER_CREATE_TABLES

    assert _census() == OWNER_CREATE_TABLES
    assert len(OWNER_CREATE_TABLES) == 174


def test_owner_files_exist():
    from src.integrations.owner_create_tables import OWNER_CREATE_TABLES

    for owners in OWNER_CREATE_TABLES.values():
        for owner in owners:
            assert (ROOT / owner).is_file(), owner


DB_PAT = re.compile(r'["\']([A-Za-z0-9_.\-/]+\.(?:db|sqlite3|sqlite))["\']')


def test_owner_db_literals_match_census():
    from src.integrations.owner_create_tables import (
        OWNER_CREATE_TABLES,
        OWNER_DB_LITERALS,
        OWNER_PRIMARY_DB,
    )
    owners = sorted({o for v in OWNER_CREATE_TABLES.values() for o in v})
    census = {
        o: tuple(sorted(set(DB_PAT.findall(
            (ROOT / o).read_text(errors="ignore")))))
        for o in owners
    }
    assert census == OWNER_DB_LITERALS
    assert sorted(OWNER_PRIMARY_DB) == owners
    for owner, primary in OWNER_PRIMARY_DB.items():
        if primary is None:  # caller-supplied path: no literal to adjudicate
            assert census[owner] == (), owner
        elif owner == "src/kernels/execution/_journal.py":
            assert census[owner] == ("./execution-journal.db",)
        else:
            assert primary in census[owner], owner


def test_table_db_groups_partition_174():
    from src.integrations.owner_create_tables import OWNER_CREATE_TABLES, table_db_group
    groups = collections.Counter(
        table_db_group(t) for t in OWNER_CREATE_TABLES)
    assert sum(groups.values()) == 174
    assert len(groups) == 68
    dynamic = sum(v for k, v in groups.items() if k.startswith("dynamic:"))
    multi = {t for t in OWNER_CREATE_TABLES
             if table_db_group(t).startswith("multi:")}
    assert dynamic == 22
    assert multi == {"audit_events", "meta", "schema_meta",
                     "team_members", "writer_lease"}
    assert 174 - dynamic - len(multi) == 147  # named DB files
