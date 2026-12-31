"""Orphan pointers: gitleaks baseline + infra compose docs refs must exist.

Deleted test files left 4 stale .gitleaks-baseline.json entries and two
infra compose files pointed at docs that never existed. Pin both surfaces:
every baseline File and every docs/... pointer in infra compose files
must resolve to a real file (cluster7, 2026-12-30).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_gitleaks_baseline_files_exist():
    entries = json.loads((ROOT / ".gitleaks-baseline.json").read_text())
    missing = sorted({e["File"] for e in entries if not (ROOT / e["File"]).exists()})
    assert not missing, f"stale gitleaks baseline entries: {missing}"


def test_infra_compose_docs_pointers_exist():
    missing = []
    for compose in sorted((ROOT / "infra").rglob("docker-compose.yml")):
        for ref in re.findall(r"docs/[A-Za-z0-9_./-]+\.md", compose.read_text()):
            if not (ROOT / ref).exists():
                missing.append(f"{compose.relative_to(ROOT)} -> {ref}")
    assert not missing, f"dead docs pointers: {missing}"
