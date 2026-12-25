"""Beauty round 3 batch 2 guards (rows 43-84, 2026-12-25).

Motion/micro-interaction, spacing, dark+English residue, measured
WCAG AA contrast, 44px touch. Before shots (130, both ends, mock
API): contrast fail 0, overflow 0, pageerror 0; true defects fixed,
shape/function unchanged: desktop message hover actions 35px ->
44px (ctl, same as mobile) with optical gap; CSS ::after footer
labels (notifications/apps/menu) get html[lang=en] overrides (they
stayed Chinese in English mode); Activepieces detail line gets
parameterized en entries (composed line never matched fragment
entries); avatar zoom range gets accent-color token (native blue
was off-palette); notifyIn/errShake duration literals aligned to
--dur-slow/--ease-out tokens.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
EN = ROOT / "frontend" / "src" / "workbench" / "locales" / "en.json"


def _html():
    return INDEX.read_text(encoding="utf-8")


def test_msg_acts_touch_44_desktop_and_mobile():
    html = _html()
    assert ".msg .msg-acts button{min-width:var(--ctl);" \
        "height:var(--ctl)" in html
    assert "body.mobile .msg .msg-acts button{min-width:var(--ctl);" \
        "height:var(--ctl)" in html
    assert ".msg .msg-acts button{min-width:var(--ctl-sm)" not in html


def test_en_pseudo_footer_labels():
    html = _html()
    assert 'html[lang=en] #notifyBellDesk::after' \
        '{content:"Notifications"}' in html
    assert 'html[lang=en] .ph-foot .jc-bell::after' \
        '{content:"Notifications"}' in html
    assert 'html[lang=en] .ph-foot .apps-grid::after' \
        '{content:"Apps"}' in html
    assert 'html[lang=en] .ph-foot .ph-brand::after' \
        '{content:"Menu"}' in html


def test_activepieces_detail_en_parameterized():
    d = json.loads(EN.read_text(encoding="utf-8"))
    for key in (
        "{{v1}} · 本地运行时未探活通过（未装或版本不符）"
        " · 无凭据，{{v2}}",
        "{{v1}} · 本地运行时版本锁探活通过 · 无凭据，{{v2}}",
        "员工须获工具授权；写操作（对外发送）始终须先批准，"
        "无授权不执行",
    ):
        assert key in d, key


def test_avatar_range_accent_token():
    assert ".jc-avatar-zoom input{flex:1;min-height:var(--ctl);" \
        "accent-color:var(--amber)}" in _html()


def test_motion_literals_aligned_to_tokens():
    html = _html()
    assert "animation:notifyIn .35s" not in html
    assert "animation:notifyIn var(--dur-slow) var(--ease-out)" in html
    assert "animation:errShake .25s" not in html
    assert "animation:errShake var(--dur-slow) var(--ease-out) 2" in html
    assert "@media(prefers-reduced-motion:reduce){*,*::before,*::after" \
        in html.replace(" ", "")


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
    assert (ROOT / "ui2-clean" / "assets" / "en-dict.js").read_bytes() == \
        (ROOT / "ui2-workbench" / "assets" / "en-dict.js").read_bytes()
