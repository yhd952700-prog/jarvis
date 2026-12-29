"""Beauty round 4 batch 3 guards (rows 85-126, 2026-12-25).

Dark fine-tune + full contrast regression. Before audit: 127 root
tokens, dark block covered 51; 11 colour tokens uncovered
(--veil-0/1/3, --err-tint-04/08/25, --pure-white, --near-black,
--danger-fixed, --print-line, --print-muted). Per-face verdict:
veil-3 (composer focus halo, brown .18) and err-tint (light-red
tints) were near-invisible on dark surfaces (error border blend
1.26:1 vs dark error bg, halo 1.12:1 vs dark paper) and now have
dark bright values; veil-0/1 (crop mask/shadow), pure-white/
near-black/print-* (print surfaces, avatar stage) are fixed by
design and registered; --danger-fixed had zero uses (dead) and is
deleted (ceiling 127->126); --spx-6 was used once but never
defined (beauty3 C-11) and now uses --sp-2; --fc-* calendar vars
reference themed tokens on .jc-cal so they adapt. Shape/function
kept; no follow-system theme added (shape decision for Hughes).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
SRC = ROOT / "frontend" / "src" / "workbench"

# colour tokens intentionally identical in both themes
FIXED = {"--veil-0", "--veil-1", "--pure-white", "--near-black",
         "--print-line", "--print-muted"}


def _html():
    return INDEX.read_text(encoding="utf-8")


def _blocks():
    css = _html().split("<style>", 1)[1].split("</style>", 1)[0]
    root = re.search(r":root\{([^}]*)\}", css).group(1)
    dark = re.search(r'html\[data-theme="dark"\]\{([^}]*)\}', css).group(1)
    parse = lambda b: dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", b))
    return parse(root), parse(dark)


def test_dark_veil_err_tint_values():
    _, dark = _blocks()
    assert dark["--veil-3"].strip() == "rgba(226,166,90,.25)"  # ci24: harmonized to dark amber #e2a65a, exact-locked
    assert dark["--err-tint-04"].strip() == "rgba(255,147,133,.06)"
    assert dark["--err-tint-08"].strip() == "rgba(255,147,133,.12)"
    assert dark["--err-tint-25"].strip() == "rgba(255,147,133,.45)"


def test_uncovered_colour_tokens_are_only_registered_fixed():
    root, dark = _blocks()
    colour = {k for k, v in root.items()
              if re.search(r"#[0-9a-f]{3,8}\b|rgba?\(", v)}
    assert colour - set(dark) == FIXED
    assert not (FIXED & set(dark))  # fixed means no dark override
    # ci10 gzip trim removed the registration comment; the FIXED
    # set above is the registration, each token defined in :root
    assert FIXED <= set(root)


def test_dead_token_deleted_and_spx6_closed():
    html = _html()
    assert "--danger-fixed" not in html
    assert "--spx-6" not in html
    assert "margin-top:var(--sp-2)" in html


def test_no_undefined_var_uses():
    root, dark = _blocks()
    defined = set(root) | set(dark)
    # ci41-ui2: scoped token definitions (season/accent-swatch/
    # img-viewer/body shadow) live outside :root/dark; a var is
    # undefined only if defined nowhere in the host CSS.
    css = INDEX.read_text(encoding="utf-8").split("<style>", 1)[1] \
        .split("</style>", 1)[0]
    defined |= set(re.findall(r"(--[a-z0-9-]+)\s*:", css))
    files = [INDEX] + sorted(SRC.rglob("*.tsx")) + sorted(SRC.rglob("*.ts")) \
        + sorted(SRC.rglob("*.js"))
    used = set()
    for f in files:
        used |= set(re.findall(r"var\((--[a-z0-9-]+)",
                               f.read_text(encoding="utf-8", errors="ignore")))
    # --jm-*/--jb5-* boot layer self-contained (boot-v5.js scoped defs),
    # --radix-* runtime-injected
    undef = {u for u in used - defined
             if not u.startswith(("--jm-", "--jb5-", "--radix-"))}
    assert undef == set(), undef


def test_no_dead_root_tokens():
    root, _ = _blocks()
    files = [INDEX] + sorted(SRC.rglob("*.tsx")) + sorted(SRC.rglob("*.ts")) \
        + sorted(SRC.rglob("*.js"))
    text = "\n".join(f.read_text(encoding="utf-8", errors="ignore")
                     for f in files)
    dead = [k for k in root if f"var({k})" not in text
            and f"var({k}," not in text]
    assert dead == [], dead


def test_fc_calendar_vars_reference_themed_tokens():
    m = re.search(r"\.jc-cal\{[^}]*\}", _html())
    assert m
    for name, val in re.findall(r"(--fc-[a-z-]+):([^;}]+)", m.group(0)):
        assert val.startswith("var(--"), (name, val)


def _rgb(v):
    v = v.strip()
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.match(r"rgba?\(([^)]+)\)", v)
    p = [float(x) for x in m.group(1).split(",")]
    return tuple(p[:3]) + ((p[3],) if len(p) > 3 else ())


def _lum(c):
    f = lambda x: (x / 255 / 12.92) if x / 255 <= 0.03928 \
        else ((x / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def _cr(a, b):
    x, y = _lum(a), _lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def test_text_token_contrast_aa_both_themes():
    root, dark = _blocks()
    for theme in (root, {**root, **dark}):
        for fg in ("--ink", "--ink2", "--ink3", "--red", "--amber",
                   "--green", "--blue", "--err-ink"):
            for bg in ("--paper", "--panel", "--raised"):
                assert _cr(_rgb(theme[fg]), _rgb(theme[bg])) >= 4.5, \
                    (fg, bg, _cr(_rgb(theme[fg]), _rgb(theme[bg])))


def test_dark_err_border_and_halo_visibility():
    root, dark = _blocks()
    merged = {**root, **dark}
    err_bg = _rgb(merged["--kind-error-bg"])
    tint = _rgb(dark["--err-tint-25"])
    blend = tuple(tint[i] * tint[3] + err_bg[i] * (1 - tint[3])
                  for i in range(3))
    assert _cr(blend, err_bg) >= 2.0  # was 1.26 with light value
    paper = _rgb(merged["--paper"])
    halo = _rgb(dark["--veil-3"])
    blend = tuple(halo[i] * halo[3] + paper[i] * (1 - halo[3])
                  for i in range(3))
    assert _cr(blend, paper) >= 1.5  # was 1.12 with light value
    # red text stays AA on the dark hover tint over panel
    panel = _rgb(merged["--panel"])
    hov = _rgb(dark["--err-tint-08"])
    blend = tuple(hov[i] * hov[3] + panel[i] * (1 - hov[3])
                  for i in range(3))
    assert _cr(_rgb(merged["--red"]), blend) >= 4.5


def test_mirror_index_identical():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
