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
