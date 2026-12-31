"""beauty6-b48 takeover guards: boot taste, family registry, scale, counts."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BOOT = (ROOT / "frontend/src/workbench/boot-v5.js").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
FAMILY = (ROOT / "frontend/src/workbench/mascot-family.ts").read_text(encoding="utf-8")

def test_boot_taste_six():
    # greeting no name + late night, seasonal/birthday egg, skip hint,
    # CEO rotating line, sound default off switch present in host
    assert "夜深了" in BOOT and "生日快乐" in BOOT and "新年好" in BOOT
    assert "jarvis-birthday" in BOOT  # date from Hughes later, never guessed
    assert "点任意处跳过" in BOOT or "跳过" in BOOT
    assert "jarvis-boot-sound" in BOOT or "jarvis-boot-sound" in HOST

def test_family_registry_dynamic_not_hardcoded():
    assert "__JARVIS_MASCOT_FAMILY__" in BOOT
    assert "never hardcoded" in FAMILY or "extensible" in FAMILY
    assert "review standard" in FAMILY  # new-member standard recorded

def test_scale_no_caps():
    assert "只渲染当前一间" in HOST  # many spaces: only current rendered
    assert "companies.length>6" in HOST  # search appears, no space cap
    assert "global-search" in HOST  # many bots: global search, not scroll

def test_catalog_counts_markers():
    # generators are sole authority; page must not claim stale totals
    assert "602" in HOST or "skill-catalog" in HOST
