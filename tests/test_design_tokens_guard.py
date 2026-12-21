"""Design-token + icon guard (fe-suggest-d B, SUGGESTIONS-ALL #14).

Sole token authority: the token definition area in
ui2-workbench/index.html -- :root (light, default) plus the optional
html[data-theme="dark"] override block, which may only redefine
tokens already defined in :root (--sp/--spx spacing, --fs font-size,
--rd radius, --lh line-height, semantic colors). Component CSS and
frontend/src style objects must reference tokens; new literal
colors/spacing/radius/font-size fail here.
Sole icon source: frontend/src/workbench/icons.tsx (islands) and
APP_ICONS + jcIconNodes (host page). New inline <svg> elsewhere fails.
Legacy registries below are ceilings, not allowances to grow.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-workbench" / "index.html"
SRC = ROOT / "frontend" / "src"

# Pre-existing undefined var() refs (invalid declarations, visual state
# frozen; defining them would change rendering). Count may only shrink.
LEGACY_UNDEFINED_VARS = {"--accent", "--bg", "--card", "--muted", "--surface"}
# Host-page inline <svg> in static HTML (menu buttons etc.), frozen count.
LEGACY_HOST_SVG_MAX = 14
# Third-party brand colors in APPS data table are data, not design tokens.
BRAND_DATA_MARKERS = ("const APPS=", "const APP_ICONS=")


def _css():
    text = INDEX.read_text(encoding="utf-8")
    style = text.split("<style>", 1)[1].split("</style>", 1)[0]
    root, _, body = style.partition("}\n")
    # Token definition area = :root + optional dark override block
    # (dark values live there, never in component CSS). Only the exact
    # dark selector is exempted; any other rule stays in the body and
    # its literals fail below.
    dark = re.search(r'html\[data-theme="dark"\]\{[^}]*\}', body)
    assert dark, "dark token override block missing"
    root = root + "\n" + dark.group(0)
    body = body[:dark.start()] + body[dark.end():]
    body = re.sub(r"html\{color-scheme:[a-z]+\}", "", body)
    # Strip comments from the component area.
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return root, body


def test_css_component_area_has_no_literal_colors():
    _, body = _css()
    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", body)
    assert not re.findall(r"\brgba?\([^)]*\)", body)


def test_css_component_area_has_no_literal_spacing_radius_fontsize():
    _, body = _css()
    for prop in ("padding", "margin", "gap", "border-radius",
                 "font-size", "line-height"):
        for m in re.finditer(prop + r"(?:-[a-z]+)?\s*:([^;}]+)", body):
            assert not re.search(r"\d+(?:\.\d+)?px", m.group(1)), (
                prop, m.group(0)[:120])


def test_css_var_refs_resolve_to_root_tokens():
    root, body = _css()
    defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    refs = set(re.findall(r"var\((--[a-z0-9-]+)", body))
    assert refs - defined <= LEGACY_UNDEFINED_VARS, refs - defined
    # No literal fallbacks: a fallback is a second, hidden token source.
    assert not re.findall(r"var\(--[a-z0-9-]+,\s*#[0-9a-fA-F]", body)


def test_dark_block_only_redefines_root_tokens():
    text = INDEX.read_text(encoding="utf-8")
    style = text.split("<style>", 1)[1].split("</style>", 1)[0]
    root, _, body = style.partition("}\n")
    dark = re.search(r'html\[data-theme="dark"\]\{([^}]*)\}', body)
    assert dark, "dark token override block missing"
    root_defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    dark_defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", dark.group(1)))
    # A dark-only token would be undefined in the default light theme.
    assert dark_defined <= root_defined, dark_defined - root_defined


def test_frontend_src_has_no_literal_style_values():
    bad = []
    for p in sorted(SRC.rglob("*.tsx")) + sorted(SRC.rglob("*.ts")):
        if p.name == "org-layout.ts":
            continue  # org-chart geometry numbers, not CSS style
        t = p.read_text(encoding="utf-8")
        for pat in (r"#[0-9a-fA-F]{3,8}\b", r"\brgba?\(",
                    r"\b(?:gap|margin\w*|padding\w*|fontSize|borderRadius"
                    r"|letterSpacing): [1-9]\d*\b",
                    r'\b(?:margin|padding): "[^"]*\d+px'):
            for m in re.finditer(pat, t):
                bad.append((str(p.relative_to(ROOT)), m.group(0)))
    assert not bad, bad


def test_icons_single_source():
    for p in sorted(SRC.rglob("*.tsx")):
        if p.name == "icons.tsx":
            continue
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"<svg\b[^>]*>", t):
            # Org-chart edge diagram is not an icon.
            assert "org-edges" in m.group(0), (p.name, m.group(0))
    text = INDEX.read_text(encoding="utf-8")
    assert text.count("<svg") <= LEGACY_HOST_SVG_MAX
    for marker in BRAND_DATA_MARKERS:
        assert text.count(marker) == 1, marker
