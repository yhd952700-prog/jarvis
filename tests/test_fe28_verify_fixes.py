"""fe28/verify: two registered visual defects root-fixed, guard vs relapse.

Baseline a7aa75a4 (fe27 merge). fe26/fe27 visual rounds registered:
1. Mobile create form: sticky .modal-foot covered the last mascot row
   labels (星际领航/晨光厨师 half-exposed below the footer). Root
   cause: .modal carries padding-bottom:var(--spx-96); a sticky
   bottom:0 footer sticks to the padding edge, leaving a 96px strip
   below it where scrolled content (last-row labels) peeks out.
   Fix at the single CSS authority: modals with a .modal-foot get
   padding-bottom:0 so the footer sits flush with the modal bottom
   (its own padding supplies breathing room); foot-less modals keep
   the 96px clearance unchanged. Measured mobile390 after fix:
   modal h804 no scroll, grid bottom == foot top == 758, last label
   724-756 fully visible, overlap 0 (was overlap 90, labels below
   footer). Desktop modal 647 -> 551 (empty strip gone).
2. English mode one untranslated line: settings 吉祥物全动态 switch
   title + its dynamic description. The description is a finite
   4-way enumeration in settings-island.tsx (reduced-motion / forced
   / auto-low / auto-full), so all five exact strings are now in
   locales/en.json (3274 -> 3279 keys); the i18n layer is exact
   whole-string match, no pattern needed. No dynamic residue left
   for this line.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean" / "index.html"
WORKBENCH = ROOT / "ui2-workbench" / "index.html"
EN = json.loads(
    (ROOT / "frontend/src/workbench/locales/en.json").read_text("utf-8"))
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    "utf-8")

MASCOT_MOTION_STRINGS = (
    "吉祥物全动态",
    "减少动画已生效（系统或手动），全动态不覆盖",
    "已强制全动态，低配也不降帧率/阴影",
    "自动分级：当前低配，只降帧率/阴影，不改形象与状态",
    "自动分级：当前全动态；开启可强制全动态",
)


def _author() -> str:
    html = CLEAN.read_text("utf-8")
    start = html.index("/*__JARVIS_ISLANDS_START__*/")
    end = html.index("/*__JARVIS_ISLANDS_END__*/")
    return html[:start] + html[end:]


def test_mascot_motion_line_fully_translated():
    for s in MASCOT_MOTION_STRINGS:
        assert s in SETTINGS, f"source string moved/renamed: {s}"
        assert EN.get(s), f"en.json missing entry: {s}"
        assert not any("\u4e00" <= ch <= "\u9fff" for ch in EN[s]), s


def test_modal_foot_flush_no_peek_strip():
    author = _author()
    # Foot-less modals keep the registered clearance; footed modals
    # (create/edit/profile/modal islands) sit flush so no content
    # peeks below the sticky footer.
    assert ".modal{padding-bottom:calc(var(--sp-10) * 2 + var(--sp-4))}" in author  # =96px, token-converged
    assert ".modal:has(.modal-foot){padding-bottom:0}" in author
    assert ".modal-foot{position:sticky;bottom:0" in author


def test_dual_entry_md5_equal():
    a = hashlib.md5(CLEAN.read_bytes()).hexdigest()
    b = hashlib.md5(WORKBENCH.read_bytes()).hexdigest()
    assert a == b
