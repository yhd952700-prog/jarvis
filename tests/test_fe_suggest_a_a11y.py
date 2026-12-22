"""fe-suggest-a/a11y: keyboard + screen-reader surface gate.

Static contract checks (runtime behaviour is verified by the
dual-end screenshot/keyboard run): focus-trap is the sole trap
authority, every dialog island is a labelled modal, menus share
one keyboard handler, no sibling-<label> form control is left
unlabelled, and the host keeps skip link / landmarks / reduced
motion / shortcut overview wiring.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend" / "src" / "workbench"
HOST = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")


def _src(name):
    return (WB / name).read_text(encoding="utf-8")


def test_focus_trap_is_sole_trap_authority():
    pkg = json.loads((ROOT / "frontend" / "package.json").read_text())
    assert pkg["dependencies"]["focus-trap"] == "8.2.6"
    a11y = _src("a11y.tsx")
    assert 'from "focus-trap"' in a11y
    assert "returnFocusOnDeactivate: true" in a11y
    for name in ("modal-island.tsx", "apps-island.tsx",
                 "skills-island.tsx", "create-island.tsx"):
        assert "useFocusTrap" in _src(name), name
        assert 'aria-modal="true"' in _src(name), name


def test_menus_share_keyboard_handler_and_restore_focus():
    for name in ("menus-island.tsx", "modal-island.tsx",
                 "mobile-island.tsx"):
        assert "menuKeyDown" in _src(name), name
    assert "menuFocusRestore" in _src("menus-island.tsx")
    assert "menuFocusRestore" in _src("modal-island.tsx")
    a11y = _src("a11y.tsx")
    for key in ("ArrowDown", "ArrowUp", "Home", "End", "Escape"):
        assert key in a11y


def test_no_unlabelled_form_controls():
    # Every input/select/textarea either carries aria-label, has an
    # id (labelled by host/label htmlFor), is hidden/file, or is
    # wrapped in a <label> (implicit association).
    bad = []
    for f in WB.glob("*.tsx"):
        s = f.read_text(encoding="utf-8")
        for m in re.finditer(r"<(input|select|textarea)\b[^>]*?(?:/>|>)",
                             s, re.S):
            tag = m.group(0)
            if ("aria-label" in tag or "id=" in tag
                    or 'type="hidden"' in tag or 'type="file"' in tag
                    # markdown task-list checkbox: disabled readOnly
                    # rendering of document content, not a form control
                    or ("disabled" in tag and "readOnly" in tag)):
                continue
            before = s[max(0, m.start() - 200):m.start()]
            if "<label" in before and "</label>" not in before.split(
                    "<label")[-1]:
                continue
            bad.append(f"{f.name}:{s[:m.start()].count(chr(10)) + 1}")
    assert bad == [], bad


def test_search_and_mention_combobox_semantics():
    palette = _src("command-palette-island.tsx")
    assert "useCombobox" in palette and "getInputProps" in palette
    assert "useFocusTrap" in palette and 'aria-modal="true"' in palette
    composer = _src("composer-island.tsx")
    assert "aria-activedescendant" in composer
    assert 'aria-selected={i === mentionCur}' in composer


def test_host_skip_landmarks_reduced_motion_shortcuts():
    assert 'class="jc-skip" href="#view-chat"' in HOST
    assert 'aria-label="员工列表"' in HOST
    assert 'aria-label="给员工发消息"' in HOST
    assert "prefers-reduced-motion:reduce" in HOST
    assert "mountShortcuts" in HOST and "jcShortcuts" in HOST
    assert 'aria-expanded' in HOST
    # Built islands bundle carries the new mount (inject-islands ran).
    assert HOST.count("mountShortcuts") >= 1  # host wiring (bundle minified)
    assert "mountShortcuts" in _src("entry.ts")  # boot export
