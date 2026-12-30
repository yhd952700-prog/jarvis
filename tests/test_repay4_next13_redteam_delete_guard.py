"""repay4-next13: unwired evaluation/red_team truly deleted.

1070-line hand-written red-team framework, zero production callers
(only lazy package exports + tests). Mature trigger when a real
need appears: garak / promptfoo (Apache-2.0 / MIT), not this.
Note: line9 shard6 deleted src/mlops first; this batch yielded
that face and took red_team instead.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_red_team_deleted():
    assert not (ROOT / "src/evaluation/red_team.py").exists()


def test_no_production_reference():
    hits = []
    for p in (ROOT / "src").rglob("*.py"):
        if "red_team" in p.read_text(errors="ignore"):
            hits.append(str(p.relative_to(ROOT)))
    assert hits == []
