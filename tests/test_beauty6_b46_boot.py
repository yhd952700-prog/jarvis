"""beauty6-b46 boot bones: fifth version定版 polish guards."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BOOT = (ROOT / "frontend/src/workbench/boot-v5.js").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def test_no_black_flash_first_frame():
    assert "background:#0b1020" not in HOST
    assert "background:#f7ead2" in HOST

def test_duration_about_three_seconds():
    assert "480 + COUNT * 85 + 1250" in BOOT
    assert "800 + 14 * 150 + 1600" not in BOOT

def test_skip_everywhere_and_focus():
    assert 'overlay.addEventListener("click", finish)' in BOOT
    assert '"Escape"' in BOOT and "jb5-skip" in BOOT and ".focus(" in BOOT

def test_honest_offline_and_family_not_employees():
    assert "后端还没连上，先进工作台看看" in BOOT
    assert "吉祥物家族陪你开工 · 员工在工作台里创建" in BOOT

def test_dark_and_english():
    assert "jb5-dark" in BOOT and "mix-blend-mode:normal" in BOOT
    assert "Backend not connected yet" in BOOT and "Good morning" in BOOT

def test_fourteen_embedded_no_sound():
    assert BOOT.count("data:image/webp;base64,") == 14
    assert "new Audio" not in BOOT  # optional WebAudio chime, default off

def test_family_registry_dynamic_not_hardcoded_14():
    assert "__JARVIS_MASCOT_FAMILY__" in BOOT
    assert "480 + COUNT * 85" in BOOT
    assert "12, 14" not in BOOT.split("SCENES = []")[0].split("registry")[-1]
    assert "jb5-many" in BOOT  # layout scales with member count
    modal = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(encoding="utf-8")
    assert "__JARVIS_MASCOT_FAMILY__" in modal
    assert (ROOT / "frontend/src/workbench/mascot-family.ts").exists()

def test_tastes_and_away_lock():
    assert "点任意处跳过" in BOOT and "jb5-ceo" in BOOT
    assert "jarvis-birthday" in BOOT and "jarvis-boot-sound" in BOOT
    assert "夜深了" in BOOT and "jarvis-timezone" in BOOT
    assert "jcAwayLock" in HOST and "有新消息 · JARVIS" in HOST
    # greeting never carries the owner's name (privacy)
    assert "，Hughes" not in BOOT and "Hughes，" not in BOOT
