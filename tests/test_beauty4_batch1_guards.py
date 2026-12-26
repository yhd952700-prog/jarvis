"""Beauty round 4 batch 1 guards (rows 1-42, 2026-12-25).

Motion feel + mascot avatar follows real state. Before measure
(desktop/mobile, 13 statuses seeded, mock API): dot waiting amber2
2.16:1 and paused status-neutral 1.75:1 vs light panel (non-text
3:1 fail, beauty3 C-8), 8 transitions fell back to default ease,
ambient animation literals scattered, boot timings inline.
Fixes: ambient motion tokens (values unchanged), every transition
carries var(--ease-out), dot 13 states -> 5 semantic tiers from the
single DOT_TIER map (waiting --amber 5.28, muted --ink3 6.23),
STATES/BADGE text colors deepened likewise, boot timings gathered
into JM_MOTION constants (values verbatim). Shape/function kept.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
ISLANDS = ROOT / "frontend" / "src" / "workbench" / "islands.tsx"
BOOT = (ROOT / "frontend" / "src" / "workbench"
        / "jarvis-mascot-family-boot-override.js")

LS_STATES = ["idle", "listening", "thinking", "planning", "working",
             "tool_running", "awaiting_approval", "waiting_for_input",
             "blocked", "completed", "error", "paused", "offline"]


def _html():
    return INDEX.read_text(encoding="utf-8")


def _css():
    return _html().split("<style>", 1)[1].split("</style>", 1)[0]


def _lum(hex_color):
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
           for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _contrast(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_ambient_motion_tokens_registered():
    css = _css()
    for tok in ("--ease-in-out:cubic-bezier(.42,0,.58,1)",
                "--dur-pulse:1.4s", "--dur-bob:1.6s",
                "--dur-breathe:3.2s", "--dur-ambient:7s"):
        assert tok in css, tok
    # ambient users ride the tokens, values unchanged
    for use in ("animation:jcSkeletonPulse var(--dur-pulse) "
                "var(--ease-in-out) infinite",
                "animation:breathe var(--dur-breathe) "
                "var(--ease-in-out) infinite",
                "animation:bob var(--dur-bob) var(--ease-in-out) infinite",
                "animation:ls-idle var(--dur-ambient) "
                "var(--ease-in-out) infinite",
                "animation:phSheetIn var(--dur-drawer) var(--ease-out)"):
        assert use in css, use
    # no keyword curves left in component CSS
    assert " ease-in-out" not in css
    assert not re.search(r"animation:[^;}]*\sease-out\b", css)


def test_every_transition_carries_ease_out():
    css = _css()
    bad = []
    for m in re.finditer(r"transition:([^;}]+)", css):
        val = m.group(1).strip()
        if val == "none":
            continue
        for part in val.split(","):
            if "var(--ease-out)" not in part:
                bad.append(part.strip())
    assert bad == [], bad
    # jc-switch duplicate trio deduped to one definition
    assert css.count(".jc-switch span{position:absolute") == 1


def test_reduced_motion_still_global():
    css = _css()
    assert ("@media(prefers-reduced-motion:reduce)"
            "{*,*::before,*::after{animation:none;transition:none;"
            "scroll-behavior:auto}}") in css
    assert "body.reduce-motion *,body.perf-reduced *" \
        "{animation:none;transition:none}" in css
    boot = BOOT.read_text(encoding="utf-8")
    assert "@media(prefers-reduced-motion:reduce)" in boot


def test_dot_tier_single_source_covers_13_states():
    html = _html()
    m = re.search(r"const DOT_TIER=\{([^}]+)\}", html)
    assert m, "DOT_TIER missing"
    pairs = dict(re.findall(r'(\w+):"(\w+)"', m.group(1)))
    assert sorted(pairs) == sorted(LS_STATES), pairs
    assert set(pairs.values()) == {"on", "working", "waiting",
                                   "alert", "muted"}
    assert pairs["awaiting_approval"] == "waiting"
    assert pairs["waiting_for_input"] == "waiting"
    assert pairs["blocked"] == pairs["error"] == "alert"
    assert pairs["paused"] == pairs["offline"] == "muted"
    # host snapshot carries the tier; roster only renders it
    assert "dotTier:dotTierOf(st)" in html
    src = ISLANDS.read_text(encoding="utf-8")
    assert '"dot dot-" + employee.dotTier' in src
    assert "background: employee.statusColor" not in src
    # LS_ANIM keys still cover the same 13 states (+collaborating)
    anim = re.search(r"var LS_ANIM=\{([^}]+)\}", html).group(1)
    keys = set(re.findall(r"(\w+):\"", anim))
    assert set(LS_STATES) <= keys, keys


def test_dot_tier_contrast_3_to_1_both_themes():
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    dark = re.search(r'html\[data-theme="dark"\]\{([^}]*)\}', css).group(1)

    def token(block, name):
        return re.search(re.escape(name) + r":(#[0-9a-fA-F]{3,6})",
                         block).group(1)

    tiers = {"on": "--green", "working": "--blue", "waiting": "--amber",
             "alert": "--red", "muted": "--ink3"}
    for tier, tok in tiers.items():
        assert f".dot-{tier}{{background:var({tok})}}" in css, tier
        light = _contrast(token(root, tok), token(root, "--panel"))
        dark_c = _contrast(token(dark, tok), token(dark, "--panel"))
        assert light >= 3.0, (tier, "light", light)
        assert dark_c >= 3.0, (tier, "dark", dark_c)
    # legacy low-contrast dot classes gone
    assert ".dot.on{" not in css and ".dot.paused{" not in css
    assert ".dot.sys{" not in css
    # dot color change rides the fast motion token
    assert "transition:background-color var(--dur-fast) " \
        "var(--ease-out)" in css


def test_state_text_colors_contrast():
    html = _html()
    assert 'c:"var(--amber2)"' not in html
    assert 'paused:{n:"已暂停",en:"Paused",c:"var(--ink3)"}' in html
    css = _css()
    assert "outline:2.5px solid var(--amber2)" not in css
    assert css.count("outline:2.5px solid var(--amber)") == 2


def test_boot_motion_constants_values_verbatim():
    boot = BOOT.read_text(encoding="utf-8")
    assert "var JM_MOTION = {" in boot
    for val in ('brand: ".9s cubic-bezier(.2,.8,.2,1) .12s"',
                'mascot: ".72s cubic-bezier(.16,1,.3,1)"',
                'scan: "1.55s ease-in-out"',
                'progress: ".5s ease 2.08s"'):
        assert val in boot, val
    # style block references constants, no inline timing literals left
    style = boot.split("style.textContent = `", 1)[1].split("`;", 1)[0]
    assert "${JM_MOTION.brand}" in style
    assert not re.search(r"animation:jm-[a-z-]+ [\d.]", style)
    assert "transition:opacity ${JM_MOTION.fade}" in style


def test_token_ceiling_127():
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)  # beauty4批2滚动条+3,124->127


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
