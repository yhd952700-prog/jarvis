"""Guard: oss-registry single authority across both sections.

2026-12-30 backlog red-clear cluster2: caldav was registered twice
(components guarded/dual-license vs non_python optional-library/
Apache-only) and freefall preset sat in components without a used
field, breaking the used-enum guard. Preset (not shipped, never
imported) entries belong in non_python_components like every other
preset; a name must appear once across both sections.
"""
import collections
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _registry():
    return yaml.safe_load((ROOT / "oss-registry.yaml").read_text(encoding="utf-8"))


def test_no_duplicate_names_across_sections():
    data = _registry()
    names = [
        str(c["name"]).lower().replace("_", "-")
        for section in ("components", "non_python_components")
        for c in data.get(section, [])
    ]
    dup = [k for k, v in collections.Counter(names).items() if v > 1]
    assert dup == [], f"登记册跨截重名（双权威）: {dup}"


def test_preset_entries_live_in_non_python_section():
    data = _registry()
    misplaced = [
        c["name"]
        for c in data.get("components", [])
        if str(c.get("version")) == "preset"
    ]
    assert misplaced == [], f"preset 预置误放 components 截: {misplaced}"


def test_components_used_enum():
    data = _registry()
    bad = {
        c["name"]: c.get("used")
        for c in data.get("components", [])
        if str(c.get("used", "")).lower() not in {"yes", "partial", "guarded", "no"}
    }
    assert bad == {}, f"components used 不在枚举内: {bad}"
