"""Beauty round 3 batch 1 guards (rows 1-42, 2026-12-25).

Motion/micro-interaction, spacing, dark+English residue, measured
WCAG AA contrast, 44px touch. True defects measured in before shots
fixed, shape/function unchanged: light-theme ink3/comp-muted on chip
surface 4.41 -> 5.11, amber text on chip 4.33 -> amber-strong 4.76,
danger text on paper 4.25 -> 5.18; checkbox/radio 20px visual gets
44px hit area via ::after inset; rollback-records UI migrated to
/v1/upgrade/rollback-records; CEO with empty space no longer filtered
out of roster/team under a space filter; owner-summary space reset
now toasts instead of silently clearing the selection; org
ActionPanel aria composites + settings stock summary lines get
parameterized en entries; ActionPanel raw JSON result gets a result
header + summary + collapsed raw view; boot/progress transition
literals aligned to duration tokens.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
EN = ROOT / "frontend" / "src" / "workbench" / "locales" / "en.json"
ORG = ROOT / "frontend" / "src" / "workbench" / "org-stage-island.tsx"


def _html():
    return INDEX.read_text(encoding="utf-8")


def _lum(hexv):
    r, g, b = (int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _ratio(a, b):
    l1, l2 = _lum(a), _lum(b)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def _light_token(html, name):
    m = re.search(re.escape(name) + r":#([0-9a-f]{6})", html)
    assert m, name
    return m.group(1)


def test_contrast_tokens_meet_aa():
    html = _html()
    chip = _light_token(html, "--surface-chip")
    paper = _light_token(html, "--paper")
    assert _ratio(_light_token(html, "--ink3"), chip) >= 4.5
    assert _ratio(_light_token(html, "--ink3"), chip) >= 4.5  # ci5别名合并 comp-muted=ink3
    assert _ratio(_light_token(html, "--amber-strong"), chip) >= 4.5
    assert _ratio(_light_token(html, "--comp-danger"), paper) >= 4.5
    assert _ratio(_light_token(html, "--comp-danger"), chip) >= 4.5
    assert ".set-state-badge.on{color:var(--amber-strong)}" in html
    assert "color:var(--amber);display:inline-flex" not in html


def test_checkbox_hit_area_44():
    html = _html()
    assert "input[type=checkbox]{appearance:none" in html
    assert "width:var(--ctl);height:var(--ctl);min-height:var(--ctl)" in html  # --ctl=44px token form
    assert "input[type=checkbox]:checked::after" in html
    assert "html,body{overflow-x:clip}" in html


def test_rollback_records_new_url_only():
    html = _html()
    assert '"/v1/upgrade/rollback-records"' in html
    assert "/v1/a3s/upgrade/rollback-records" not in html


def test_ceo_empty_space_stays_in_roster_and_team():
    html = _html()
    assert html.count('e.identity==="chief"||e.role==="CEO"') >= 1
    assert html.count('x.identity==="chief"||x.role==="CEO"') >= 1


def test_space_reset_toasts():
    assert "五数是全部空间口径，已切回全部空间" in _html()


def test_motion_literals_aligned_to_tokens():
    html = _html()
    assert "transition:opacity .22s" not in html
    assert "transition:width .25s" not in html
    assert "@media(prefers-reduced-motion:reduce){*,*::before,*::after" \
        in html.replace(" ", "")


def test_adv_result_presentation():
    tsx = ORG.read_text(encoding="utf-8")
    assert "jc-adv-result-wrap" in tsx
    assert "resultSummary" in tsx
    html = _html()
    assert ".jc-adv-result-wrap{" in html
    assert ".jc-adv-result-raw>summary{min-height:44px" in html


def test_en_entries_for_residue_and_new_copy():
    d = json.loads(EN.read_text(encoding="utf-8"))
    for key in ("组织管理（空间 / 节点 / 模板 / 群聊）操作",
                "空间办公室管理操作", "文档内容，每行一段",
                "执行结果", "原始结果",
                "五数是全部空间口径，已切回全部空间"):
        assert key in d, key
    stock = [k for k in d if "只读计数不摊" in k and "{{v1}}" in k]
    assert len(stock) >= 12, stock


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
