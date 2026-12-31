"""A43 guard: dead ops config names registered on every face.

CI 52942131630 FAILED303: test_purge_installed_config red --
scripts/purge_installed_config.py swept prometheus.yml /
grafana-dashboard.json / alert-rules.yaml (dead copies deleted
from the repo, still possible in old install dirs, same list
src/upgrade/manager.py stale fallback carries), but
packaging/stage_payload.CONFIG_EXCLUDES never registered them,
so the purge list and the packaging list disagreed and a build
machine's local residue could still ride into the payload.
Fix registers the three names in stage CONFIG_EXCLUDES +
CONFIG_EXCLUDES_DEFENSIVE and verify_payload_clean
FORBIDDEN_CONFIG_NAMES, same batch. This guard AST-reads all
four faces (no heavy imports) and pins the alignment so the
next dead name cannot land on one face only.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEAD = {"prometheus.yml", "grafana-dashboard.json", "alert-rules.yaml"}
PRESERVED = {"auth_secrets.json", "human_identities.json"}


def _literal(path: Path, name: str):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if any(isinstance(t, ast.Name) and t.id == name for t in targets):
            value = node.value
            if (isinstance(value, ast.Call)
                    and isinstance(value.func, ast.Name)
                    and value.func.id in {"frozenset", "set", "tuple", "list"}
                    and len(value.args) == 1 and not value.keywords):
                value = value.args[0]
            return ast.literal_eval(value)
    raise AssertionError(f"{name} not found in {path}")


def _faces():
    stage = ROOT / "packaging" / "stage_payload.py"
    return {
        "stage": set(_literal(stage, "CONFIG_EXCLUDES")),
        "defensive": set(_literal(stage, "CONFIG_EXCLUDES_DEFENSIVE")),
        "verify": set(_literal(
            ROOT / "packaging" / "verify_payload_clean.py",
            "FORBIDDEN_CONFIG_NAMES")),
        "purge": set(_literal(
            ROOT / "scripts" / "purge_installed_config.py",
            "CONFIG_EXCLUDES")),
        "stale": {Path(p).name for p in _literal(
            ROOT / "src" / "upgrade" / "manager.py",
            "_STALE_FALLBACK_FILES")},
    }


def test_dead_ops_names_on_every_face():
    faces = _faces()
    for face in ("stage", "defensive", "verify", "purge", "stale"):
        assert DEAD <= faces[face], (face, DEAD - faces[face])


def test_purge_list_matches_packaging_minus_preserved():
    faces = _faces()
    assert faces["purge"] == faces["stage"] - PRESERVED
    assert faces["verify"] <= faces["stage"]
