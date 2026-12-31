"""Beauty round 2 batch 1 guards (rows 1-13 shell + L1, 2026-12-25).

Global interaction foundation in ui2-clean/index.html right after the
token area: every button gets hover lift/background, active press,
focus-visible ring, unified disabled and tokenized transitions via
:where() (zero specificity, component rules win), reusing the existing
--dur-fast/--ease-out/--surface-hover/--shadow-card/--focus-ring
tokens -- no new design tokens (ceiling 119 at round2; 127 after beauty4 batch1 motion + batch2 scrollbar tokens).
prefers-reduced-motion stays the guarantees-layer global rule.
Unified state spec classes: .jc-state (+ --error/--offline/--loading)
aligned with the state-island.tsx single-source components
(LoadingSkeleton/EmptyState/ErrorRetry/LiveBanner data-jc-state hooks).
Row fixes locked here: .jc-th-sort hit area (was 17px tall) and the
icons.tsx single-source stroke width unified to 1.9.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
ICONS = ROOT / "frontend" / "src" / "workbench" / "icons.tsx"


# ci45: batch comment markers were stripped by the ci43 gzip comment
# trim; guards anchor to each block's first CSS rule instead (same
# ordering/block semantics, no visual change).
def _css():
    s = INDEX.read_text(encoding="utf-8")
    return s[: s.index("</style>")]


def test_foundation_block_after_tokens():
    css = _css()
    i = css.index(':where(button,a,summary,input,select,textarea,[role="button"],[tabindex]){transition:')
    # after the token definitions, before the app shell layout rules
    assert css.index("--dur-fast:120ms") < i < css.index(".app{display:grid")


def test_hover_active_focus_disabled_transition():
    css = _css()
    assert "@media(hover:hover) and (pointer:fine)" in css
    assert (':where(button:not(:disabled),[role="button"]):hover'
            "{background-color:var(--surface-hover);"
            "transform:translateY(-1px);box-shadow:var(--shadow-card)}") in css
    assert (':where(button:not(:disabled),summary,[role="button"]):active'
            "{transform:translateY(0) scale(.98);box-shadow:none}") in css
    assert (":where(button,a,summary,input,select,textarea,[tabindex])"
            ":focus-visible{outline:2px solid var(--focus-ring);"
            "outline-offset:2px}") in css
    assert (':where(button:disabled,input:disabled,select:disabled,'
            'textarea:disabled,[aria-disabled="true"])'
            "{opacity:var(--op-disabled);cursor:not-allowed}") in css
    # transition tokenized, no literal durations in the foundation block
    block = css[css.index(':where(button,a,summary,input,select,textarea,[role="button"],[tabindex]){transition:'):css.index(".app{display:grid")]
    assert "transition:background-color var(--dur-fast) var(--ease-out)" in block
    assert not re.search(r"transition:[^}]*\d+m?s\b", block)
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", block)


def test_no_new_tokens_127_ceiling():
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批1+5/批2滚动条+3,119->127


def test_reduced_motion_global_guarantee():
    css = _css()
    assert ("@media(prefers-reduced-motion:reduce)"
            "{*,*::before,*::after{animation:none;transition:none;"
            "scroll-behavior:auto}}") in css


def test_unified_state_spec_classes():
    css = _css()
    for cls in (".jc-state{", ".jc-state-ico{", ".jc-state-title{",
                ".jc-state-desc{", ".jc-state-act{",
                ".jc-state--error", ".jc-state--offline",
                ".jc-state--loading{", ".jc-state-loading{",
                '.empty-state[data-jc-state="error"]',
                '#liveBanner[data-jc-state="offline"]'):
        assert cls in css, cls
    # skeleton single source stays tokenized + reduced-motion safe
    assert ".jc-skeleton-bar{" in css
    assert "animation:jcSkeletonPulse" in css


def test_th_sort_hit_area():
    css = _css()
    # batch3 (rows28-45) raised the sort key ctl-sm36 -> ctl44/fs-13;
    # the base rule keeps rd-8. Assert the raised spec wins somewhere
    # and the base radius rule remains.
    assert "#view-work .jc-th-sort,#phone .jc-th-sort" in css
    assert re.search(r"\.jc-th-sort\{[^}]*border-radius:var\(--rd-8\)",
                     css)


def test_icon_stroke_unified():
    if not ICONS.exists():
        return  # sparse checkout
    widths = set(re.findall(r'strokeWidth="([0-9.]+)"',
                            ICONS.read_text(encoding="utf-8")))
    assert widths == {"1.9"}, widths
