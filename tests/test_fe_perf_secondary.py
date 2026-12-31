"""fe-perf: secondary islands lazy chunk first-screen cut.

Contract: settings/profile/org/skills/apps/connect/usage/files/task
ship in assets/secondary-islands.js and calendar (FullCalendar) in
assets/calendar-island.js, dynamic-imported on first use via
secondary-loader proxies; entry.ts statically imports neither the
secondary islands nor FullCalendar; host JarvisIslandsBoot mount
names unchanged; both entry trees carry the chunks.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"

SECONDARY = (
    "settings-island", "profile-island", "org-stage-island",
    "skills-island", "apps-island", "connect-island",
    "model-usage-island", "files-island", "task-island",
)
MOUNTS = (
    "mountSettingsIsland", "mountProfileIsland", "mountOrgStageIsland",
    "mountSkillsIsland", "mountSkillsModal", "mountAppsIsland",
    "mountAppsError", "mountAppsModal", "mountConnectIsland",
    "mountUsageIsland", "mountApprovalTierIsland",
    "renderCalendarIsland", "renderFilesIsland", "renderTaskIsland",
)


def test_entry_does_not_statically_import_secondary():
    entry = (WB / "entry.ts").read_text(encoding="utf-8")
    for name in SECONDARY + ("calendar-island",):
        assert f'from "./{name}"' not in entry, name
    assert 'from "./secondary-loader"' in entry
    static_imports = len(re.findall(r"^import ", entry, re.M))
    assert static_imports <= 23, static_imports
    for mount in MOUNTS:
        assert mount in entry, mount


def test_loader_proxies_and_chunks_exist():
    loader = (WB / "secondary-loader.ts").read_text(encoding="utf-8")
    assert 'lazyImport<SecondaryModule>("secondary-islands.js")' in loader
    assert 'lazyImport<SecondaryModule>("calendar-island.js")' in loader
    for mount in MOUNTS:
        assert mount in loader, mount
    chunk = (WB / "secondary-chunk.tsx").read_text(encoding="utf-8")
    for name in SECONDARY:
        assert f'from "./{name}"' in chunk, name
    assert "calendar-island" not in chunk
    cal = (WB / "calendar-chunk.tsx").read_text(encoding="utf-8")
    assert 'from "./calendar-island"' in cal
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert "vite.secondary.config.ts" in pkg["scripts"]["build:islands"]
    assert "vite.calendar.config.ts" in pkg["scripts"]["build:islands"]
    for entry in ("ui2-clean", "ui2-workbench"):
        assert (ROOT / entry / "assets/secondary-islands.js").exists(), entry
        assert (ROOT / entry / "assets/calendar-island.js").exists(), entry


def test_first_screen_bundle_has_no_fullcalendar():
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    start = html.index("/*__JARVIS_ISLANDS_START__*/")
    end = html.index("/*__JARVIS_ISLANDS_END__*/")
    bundle = html[start:end]
    assert "@font-face" not in bundle
    assert "fc-daygrid" not in bundle
    assert "secondary-islands.js" in bundle
