"""Contradiction mines adjudication guard (714 ledger, SBOM route).

2026-12-31 sweep registered four contradictions: class-3 losers
opik/posthog actually installed, class-4 restricted cua declared in
the lock, openclaw vendored code in tree. Adjudicated 2027-01-01
against shipped evidence; this guard pins each verdict so the
ledger cannot drift back into contradiction:

- opik: NOT a loser. Apache-2.0, shipped sole LLM-evaluation
  authority for local heuristic metrics (src/evaluation/llm_eval.py,
  telemetry hard-off, no server). Promptfoo (face 5) is the
  assertion-suite face, a different face, not a duplicate.
  Reclassified class 3 -> class 1.
- posthog: stays class 3 (never an authority, src imports it zero
  times) but is present only as a transitive dependency of
  cua-core/graphiti-core/mem0ai in uv.lock; deleting it requires
  removing those parents, so it is registered transitive-only.
- cua: NOT restricted. trycua/cua is MIT; cua-computer is an
  optional extra, single exit src/common/cua_status.py never
  imports computer. Reclassified class 4 -> class 2.
- openclaw: stays class 3. MIT parts adapted with NOTICE
  attribution plus a shipped:false status preset; never a second
  gateway authority.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _four_class() -> dict[int, list[str]]:
    text = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md").read_text(
        encoding="utf-8")
    classes: dict[int, list[str]] = {}
    for match in re.finditer(
            r"^## (\d) .*?：(\d+)家\n\n([a-z0-9, /._-]+)$",
            text, re.MULTILINE):
        names = [n.strip() for n in match.group(3).split(",")]
        assert len(names) == int(match.group(2)), match.group(1)
        classes[int(match.group(1))] = names
    assert sorted(classes) == [1, 2, 3, 4]
    assert sum(len(v) for v in classes.values()) == 298
    flat = [n for v in classes.values() for n in v]
    assert len(set(flat)) == 298
    return classes


def _sbom_names() -> dict[str, str]:
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    return {c["name"].lower(): c.get("version", "")
            for c in data["components"]}


def test_opik_reclassified_winner_and_shipped_authority() -> None:
    classes = _four_class()
    assert "opik" in classes[1] and "opik" not in classes[3]
    assert "promptfoo" in classes[1]
    llm_eval = (ROOT / "src/evaluation/llm_eval.py").read_text(
        encoding="utf-8")
    assert "唯一权威" in llm_eval and "OPIK_ANALYTICS_ENABLE" in llm_eval
    assert _sbom_names()["opik"]


def test_posthog_transitive_only_never_imported() -> None:
    classes = _four_class()
    assert "posthog" in classes[3]
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    parents = set()
    current = None
    for line in lock.splitlines():
        name = re.match(r'name = "([^"]+)"', line)
        if name:
            current = name.group(1)
        if '{ name = "posthog" }' in line and current != "posthog":
            parents.add(current)
    assert parents == {"cua-core", "graphiti-core", "mem0ai"}, parents
    for path in (ROOT / "src").rglob("*.py"):
        assert not re.search(
            r"^\s*(import|from)\s+posthog\b",
            path.read_text(encoding="utf-8", errors="ignore"),
            re.MULTILINE), path
    assert _sbom_names()["posthog"]


def test_cua_reclassified_mit_optional_extra() -> None:
    classes = _four_class()
    assert "cua" in classes[2] and "cua" not in classes[4]
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "cua = [" in pyproject and "MIT" in pyproject
    for path in (ROOT / "src").rglob("*.py"):
        assert not re.search(
            r"^\s*(import|from)\s+computer\b",
            path.read_text(encoding="utf-8", errors="ignore"),
            re.MULTILINE), path
    assert _sbom_names()["cua-computer"]


def test_openclaw_class3_preset_not_shipped() -> None:
    classes = _four_class()
    assert "openclaw" in classes[3]
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    block = registry.split("- name: openclaw", 1)[1].split(
        "- name:", 1)[0]
    assert "shipped: false" in block and "license: MIT" in block
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "OpenClaw (MIT)" in notice
