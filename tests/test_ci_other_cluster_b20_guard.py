"""ci-other-cluster-b20 guard: component-version suffix regex
must not backtrack exponentially.

The old suffix group ``(?:[-+][0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)*``
let every hyphen be read as a group start or an inner separator,
so a version like ``1-a-a-...-a!`` (well inside the 512-char text
cap) partitioned exponentially and hung the SBOM gate with no
verdict.  Suffix groups now start at every -/+ and only dots
continue a group: same language, one parse.
"""
from __future__ import annotations

import time
from pathlib import Path

from src.common.sbom_value import judged_sbom

ROOT = Path(__file__).resolve().parent.parent


def _sbom(version: str) -> dict:
    return {"bomFormat": "CycloneDX", "components": [{
        "name": "pkg", "version": version,
        "licenses": [{"license": {"id": "MIT"}}]}]}


def test_evil_version_suffix_fails_fast_not_hangs():
    evil = "1" + "-a" * 120 + "!"
    start = time.monotonic()
    result = judged_sbom(_sbom(evil))
    assert time.monotonic() - start < 5
    assert result["ok"] is False
    assert result["missing_license"] == ["pkg"]


def test_valid_long_suffix_versions_still_pass():
    for version in ("1.2.3", "v1.2-rc1", "1.0-alpha.beta",
                    "1.0+build.5", "1.0-rc1+build", "deadbeef",
                    "1:2.3-4", "1.0-a-b-c", "1.0-a.b-c+d.e",
                    "1" + "-a" * 120):
        assert judged_sbom(_sbom(version))["ok"] is True, version
    for version in ("1..2", "1-", "1+", "1-a..b", "1-a!", "https://x"):
        assert judged_sbom(_sbom(version))["ok"] is False, version


def test_ambiguous_suffix_shape_not_reintroduced():
    source = (ROOT / "src" / "common" / "sbom_value.py").read_text(
        encoding="utf-8")
    assert "(?:[-+][0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)*" not in source
