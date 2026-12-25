"""Dark-theme + English guards (ui-dark-en wave, W3).

Regression guards for the dark/EN audit defects fixed by the sibling
slices of this wave; written against the post-fix shape:

* Monaco defines a ``jarvis-paper-dark`` theme (vs-dark base) and the
  editor theme is selected from the host ``data-theme`` attribute,
  not hard-coded to the light ``jarvis-paper`` theme.
* ``.jc-sp-primary`` text uses ``var(--on-accent)`` (which flips in
  the dark block), never the fixed ``--pure-white``.
* ``.jc-sp-err`` never uses the fixed light-theme ``--danger-fixed``;
  it uses a semantic error token that has a dark value.
* Dark ``--status-neutral`` on dark ``--raised`` meets WCAG AA
  4.5:1, recomputed here from the ``html[data-theme="dark"]`` token
  block in index.html (same luminance math as
  scripts/a11y_contrast.py / tests/test_a11y_contrast.py).
* FullCalendar ``--fc-*`` variables are overridden (scoped to the
  calendar surface) with design-token values, so the calendar
  follows the dark theme instead of FullCalendar's light defaults.
* The i18n coverage gate (scripts/i18n_coverage.py, see
  tests/test_i18n_coverage.py) scans ``host-settings.js`` -- the
  lazily loaded host settings chunk carries CJK literals that must
  not escape the English-coverage scan.

Present-only / sparse compatible, following the referenced guards:
a surface that is wholly absent from the checkout is skipped, a
surface that is present is checked strictly. index.html is the
canonical author source ui2-clean/index.html (FRONTEND-CANON;
ui2-workbench/ is its sync-generated copy), falling back to the
workbench copy only when the canonical one is absent (sparse).
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INDEX_COPIES = [ROOT / "ui2-clean" / "index.html",
                ROOT / "ui2-workbench" / "index.html"]
MONACO = ROOT / "frontend" / "src" / "lazy" / "monaco-editor.ts"
CALENDAR_SRC = [ROOT / "frontend" / "src" / "workbench" / "calendar-chunk.tsx",
                ROOT / "frontend" / "src" / "workbench" / "calendar-island.tsx"]
I18N_SCRIPT = ROOT / "scripts" / "i18n_coverage.py"
HOST_SETTINGS_COPIES = [ROOT / "ui2-workbench" / "assets" / "host-settings.js",
                        ROOT / "ui2-clean" / "assets" / "host-settings.js"]


def _present_indexes():
    # Canonical copy only (workbench is sync-generated from it);
    # fall back to the generated copy in a sparse checkout.
    for p in INDEX_COPIES:
        if p.is_file():
            return [p]
    pytest.skip("index.html absent (sparse checkout, present-only)")


def _style(index_path):
    text = index_path.read_text(encoding="utf-8")
    style = text.split("<style>", 1)[1].split("</style>", 1)[0]
    return re.sub(r"/\*.*?\*/", "", style, flags=re.S)


def _rules(style):
    """(selector, body) for innermost CSS rules."""
    return [(m.group(1).strip(), m.group(2))
            for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", style)]


def _exact_rules(style, selector):
    return [body for sel, body in _rules(style)
            if selector in [s.strip() for s in sel.split(",")]]


def _decl(body, prop):
    m = re.search(r"(?:^|;)\s*" + re.escape(prop) + r"\s*:\s*([^;]+)", body)
    return m.group(1).strip() if m else None


# --- Monaco dark theme -------------------------------------------------

def test_monaco_dark_theme_selected_by_data_theme():
    if not MONACO.is_file():
        pytest.skip("monaco-editor.ts absent (sparse checkout)")
    src = MONACO.read_text(encoding="utf-8")
    # Dark theme on the vs-dark base, light theme retained. Both the
    # literal defineTheme("jarvis-paper-dark", {base: "vs-dark"})
    # form and the computed-name form (name/base chosen by a ternary,
    # then defineTheme(name, {base, ...})) satisfy this.
    assert re.search(r"[\"']jarvis-paper-dark[\"']", src), \
        "Monaco jarvis-paper-dark theme is missing"
    assert re.search(r"[\"']jarvis-paper[\"']", src), \
        "light jarvis-paper theme must be retained"
    assert re.search(r"[\"']vs-dark[\"']", src), \
        "jarvis-paper-dark must use the vs-dark base"
    assert "defineTheme" in src, "Monaco theme is never defined"
    for key in ("editor.background", "editor.foreground"):
        assert key in src, f"Monaco theme does not set {key}"
    # Editor background/foreground, when declared as literal hex in a
    # jarvis-paper-dark definition, must be a dark AA-readable pair.
    # (Token-read definitions carry no hex here; the token contrast
    # itself is gated by the a11y contrast guard.)
    dark_def = re.search(
        r"defineTheme\(\s*[\"']jarvis-paper-dark[\"']\s*,\s*\{(.*?)\}\s*\)",
        src, flags=re.S)
    if dark_def:
        colors = dict(re.findall(
            r"[\"'](editor\.(?:background|foreground))[\"']\s*:\s*"
            r"[\"'](#[0-9a-fA-F]{3,6})[\"']", dark_def.group(1)))
        if len(colors) == 2:
            bg, fg = colors["editor.background"], colors["editor.foreground"]
            assert _luminance(bg) < _luminance(fg), (bg, fg)
            assert _contrast(fg, bg) >= 4.5, (fg, bg, _contrast(fg, bg))
    # Selection follows the host data-theme attribute: the attribute
    # is read and the dark/light names are chosen conditionally
    # (ternary in either order, or a data-theme read near the dark
    # name in a selection helper).
    assert ("data-theme" in src or "dataset.theme" in src), \
        "Monaco theme selection does not read data-theme"
    ternary = re.search(
        r"\?\s*[\"']jarvis-paper-dark[\"']\s*:\s*[\"']jarvis-paper[\"']"
        r"|\?\s*[\"']jarvis-paper[\"']\s*:\s*[\"']jarvis-paper-dark[\"']",
        src)
    near_read = re.search(
        r"(?:dataset\.theme|data-theme)[\s\S]{0,1500}?jarvis-paper-dark",
        src)
    assert ternary or near_read, \
        "jarvis-paper-dark is not selected conditionally on data-theme"
    # The editor must not be created with the light theme hard-coded
    # (a later setTheme driven by data-theme is the one exception).
    hardcoded = re.search(r"theme\s*:\s*[\"']jarvis-paper[\"']", src)
    assert not hardcoded or "setTheme" in src, \
        "editor theme is hard-coded to light jarvis-paper"


# --- Split-print primary / error colors --------------------------------

def test_jc_sp_primary_uses_on_accent_not_pure_white():
    for index in _present_indexes():
        bodies = _exact_rules(_style(index), ".jc-sp-primary")
        assert bodies, f"{index}: .jc-sp-primary rule missing"
        for body in bodies:
            assert "--pure-white" not in body, \
                f"{index}: .jc-sp-primary still uses --pure-white: {body}"
        colors = [_decl(b, "color") for b in bodies]
        assert "var(--on-accent)" in colors, \
            f"{index}: .jc-sp-primary color is {colors}, want var(--on-accent)"


# Semantic error tokens with a dark-block value (or resolving to one).
_ERR_TOKENS = {"--err-ink", "--red", "--danger-bright", "--comp-danger",
               "--kind-error"}


def test_jc_sp_err_not_danger_fixed():
    for index in _present_indexes():
        bodies = _exact_rules(_style(index), ".jc-sp-err")
        assert bodies, f"{index}: .jc-sp-err rule missing"
        for body in bodies:
            assert "--danger-fixed" not in body, \
                f"{index}: .jc-sp-err still uses --danger-fixed: {body}"
        colors = [_decl(b, "color") for b in bodies]
        ok = [c for c in colors
              if c and (m := re.fullmatch(r"var\((--[a-z0-9-]+)\)", c))
              and m.group(1) in _ERR_TOKENS]
        assert ok, (f"{index}: .jc-sp-err color is {colors}, want a "
                    f"semantic error token {sorted(_ERR_TOKENS)}")


# --- Dark status-neutral contrast --------------------------------------
# Luminance/contrast math mirrors scripts/a11y_contrast.py.

def _channel(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _rgb(hexcolor):
    h = hexcolor.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _luminance(hexcolor):
    r, g, b = _rgb(hexcolor)
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def _contrast(fg, bg):
    la, lb = _luminance(fg), _luminance(bg)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def _token_block(style, selector_pattern):
    m = re.search(selector_pattern + r"\{([^}]*)\}", style)
    assert m, f"token block {selector_pattern} missing"
    return dict(re.findall(r"(--[a-z0-9-]+)\s*:\s*([^;]+);", m.group(1)))


def _resolve_color(value, dark, root, depth=0):
    """Resolve a token value to #rrggbb (hex / rgb() / var() chain)."""
    value = value.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3,6}", value):
        r, g, b = _rgb(value)
        return "#%02x%02x%02x" % (r, g, b)
    m = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)"
                     r"(?:\s*,\s*[\d.]+)?\s*\)", value)
    if m:
        return "#%02x%02x%02x" % tuple(int(x) for x in m.groups())
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", value)
    if m and depth < 8:
        name = m.group(1)
        assert name in dark or name in root, f"unresolved token {name}"
        return _resolve_color(dark.get(name, root.get(name)),
                              dark, root, depth + 1)
    raise AssertionError(f"cannot resolve color value {value!r}")


def test_dark_status_neutral_contrast_on_raised():
    for index in _present_indexes():
        style = _style(index)
        root = _token_block(style, r":root")
        dark = _token_block(style, r"html\[data-theme=[\"']dark[\"']\]")
        for name in ("--status-neutral", "--raised"):
            assert name in dark, f"{index}: dark block lacks {name}"
        fg = _resolve_color(dark["--status-neutral"], dark, root)
        bg = _resolve_color(dark["--raised"], dark, root)
        ratio = _contrast(fg, bg)
        assert ratio >= 4.5, (
            f"{index}: dark --status-neutral {fg} on --raised {bg} "
            f"= {ratio:.2f}:1, want >= 4.5:1")


# --- FullCalendar --fc-* overrides -------------------------------------

# The two most visible light-default leaks (page background + grid
# borders) must be covered by name; at least five token-backed
# overrides in total keep the rest of the surface theme-following.
_FC_REQUIRED = {"--fc-border-color", "--fc-page-bg-color"}
_FC_MIN_OVERRIDES = 5


def test_fullcalendar_fc_vars_overridden_with_tokens():
    overrides = {}

    def record(name, value, dark_scoped=False):
        # Only token-backed values follow the theme; a literal is
        # acceptable only when scoped to the dark block itself.
        if "var(--" in value or dark_scoped:
            overrides.setdefault(name, value.strip())

    for index in _present_indexes():
        for selector, body in _rules(_style(index)):
            if not any(k in selector for k in
                       (".jc-cal", ".fc", ":root", "data-theme")):
                continue
            for name, value in re.findall(r"(--fc-[a-z0-9-]+)\s*:\s*([^;]+)",
                                          body):
                record(name, value, "data-theme" in selector)
    for src_path in CALENDAR_SRC:
        if not src_path.is_file():
            continue  # present-only: absent calendar source is skipped
        src = src_path.read_text(encoding="utf-8")
        for name, value in re.findall(
                r"[\"'](--fc-[a-z0-9-]+)[\"']\s*:\s*[\"']([^\"']+)[\"']", src):
            record(name, value)
    missing = _FC_REQUIRED - set(overrides)
    assert not missing, (
        f"FullCalendar vars not overridden with tokens: {sorted(missing)} "
        f"(found: {sorted(overrides)})")
    assert len(overrides) >= _FC_MIN_OVERRIDES, (
        f"only {len(overrides)} token-backed --fc-* overrides "
        f"{sorted(overrides)}, want >= {_FC_MIN_OVERRIDES}")


# --- i18n coverage scan includes host-settings.js ----------------------

def test_i18n_coverage_scan_includes_host_settings():
    present = [p for p in HOST_SETTINGS_COPIES if p.is_file()]
    if not present or not I18N_SCRIPT.is_file():
        pytest.skip("host-settings.js / i18n_coverage.py absent "
                    "(sparse checkout, present-only)")
    # The chunk really carries CJK copy, so scanning it is not vacuous.
    for chunk in present:
        text = chunk.read_text(encoding="utf-8", errors="ignore")
        assert re.search(r"[\u4e00-\u9fff]", text), \
            f"{chunk}: expected CJK literals in host-settings.js"
    script = I18N_SCRIPT.read_text(encoding="utf-8")
    # Strip docstrings/comments: a mention in prose is not a scan.
    code = re.sub(r'"""(?:.|\n)*?"""|\'\'\'(?:.|\n)*?\'\'\'', "", script)
    code = "\n".join(line.split("#", 1)[0] for line in code.splitlines())
    scanned = (
        "host-settings" in code
        or "host-*.js" in code
        or "assets/*.js" in code
        or "assets/**/*.js" in code
        or ("assets" in code and ".js" in code
            and ("rglob" in code or "glob" in code)))
    assert scanned, ("scripts/i18n_coverage.py does not scan "
                     "host-settings.js (no reference or covering glob "
                     "in code)")
