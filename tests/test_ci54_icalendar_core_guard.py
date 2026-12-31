"""CI54 guard: icalendar is a core runtime dependency, not extra-only.

CI 52681587364: all 32 shards failed collection with
ModuleNotFoundError: icalendar (tests/test_real_job_calendar_merge_
20261229.py imports it at top level; src/documents/calendar_merge_job.py
is a real job using it). It was declared only in the [calendar]
optional extra, which CI/release installs do not pull. BSD-2-Clause
icalendar therefore belongs in core [project] dependencies, with
requirements.txt pin and SBOM component in the same batch.
"""
import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_icalendar_in_core_dependencies():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    core = data["project"]["dependencies"]
    assert any(d.lower().startswith("icalendar") for d in core), \
        "icalendar missing from core dependencies (extra-only breaks CI)"


def test_icalendar_pinned_in_requirements_and_sbom():
    pins = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s\\;]+)", line)
        if m:
            pins[m.group(1).lower()] = m.group(2)
    assert "icalendar" in pins, "icalendar pin missing from requirements.txt"
    sbom = {c["name"].lower(): c.get("version") for c in json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    ).get("components", [])}
    assert sbom.get("icalendar") == pins["icalendar"], \
        f"SBOM icalendar {sbom.get('icalendar')} != pin {pins['icalendar']}"
    assert "icalendar (BSD-2-Clause)" in (ROOT / "NOTICE.md").read_text()
