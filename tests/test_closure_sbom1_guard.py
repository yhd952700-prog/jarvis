"""Closure SBOM1 guard: patrol libraries pinned in requirements must
appear in the committed CycloneDX SBOM at the same version.

2026-12-29 patrol integrated 24 libraries (humanize..striprtf) into
pyproject; lock/requirements caught up for 23, but the SBOM was never
regenerated, so 21 were missing and rapidfuzz/sortedcontainers were
stale. striprtf is not yet in requirements (patrol-closure-lock1 owns
pyproject/uv.lock/requirements); once it lands there this guard goes
red until the SBOM is regenerated again -- that is the point.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATROL = [
    "humanize", "rapidfuzz", "ftfy", "natsort", "pathvalidate",
    "holidays", "pytimeparse2", "babel", "parse", "send2trash",
    "flashtext", "pypinyin", "python-slugify", "inflect",
    "sortedcontainers", "intervaltree", "glom", "pint", "deepdiff",
    "astral", "zstandard", "msgpack", "xxhash", "striprtf",
    "jsonpatch", "distro", "jmespath", "jellyfish", "tldextract",
    "cbor2", "dnspython", "base58",
]


def _pins():
    pins = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s\\;]+)", line)
        if m:
            pins[m.group(1).lower()] = m.group(2)
    return pins


def _sbom():
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text())
    return {c["name"].lower(): c.get("version")
            for c in data.get("components", [])}


def test_patrol_pins_in_sbom_same_version():
    pins, sbom = _pins(), _sbom()
    assert len(pins) > 100, "requirements parse empty-spin"
    assert len(sbom) > 100, "sbom parse empty-spin"
    missing = [p for p in PATROL if p in pins and sbom.get(p) != pins[p]]
    assert not missing, f"patrol pins missing/stale in SBOM: {missing}"
    covered = [p for p in PATROL if p in pins]
    assert len(covered) >= 32, f"only {len(covered)} patrol pins in req"


def test_sbom_components_cover_requirements():
    pins, sbom = _pins(), _sbom()
    drift = [p for p, v in pins.items() if sbom.get(p) != v]
    assert not drift, f"requirements pins missing/stale in SBOM: {drift[:20]}"
