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
# 2026-12-24 设计系统收敛: undefined vars清零, 只剩Radix运行时变量
LEGACY_UNDEFINED_VARS = {
                         # Radix runtime-set vars (not design tokens):
                         "--radix-popover-trigger-width",
                         "--radix-popover-content-transform-origin",
                         "--radix-select-available-height",
                         "--radix-select-content-transform-origin",
                         "--radix-select-trigger-width"}
# ci-i 2026-12-21:定版 host CSS predates full tokenization; the
# literals below are frozen legacy ceilings measured on the定版
# file (ui2-workbench/index.html). Counts may only shrink; any
# growth fails. Tokenizing the定版 CSS itself is UI-owner work.
LEGACY_LITERAL_COLORS_MAX = 0  # ci-ar 2026-12-23: 25->0 全量令牌化
LEGACY_LITERAL_RGBA_MAX = 7
# ci-ap 2026-12-23: margin/gap 字面 px 全量令牌化（同 px 同形，14/11 -> 0），天花板随真减下调至 0，防回潮。
# ci-ar 2026-12-23: padding 24/margin 3/gap 2/radius 16/font 26 全量令牌化 -> 0。
LEGACY_LITERAL_SPACING_MAX = {"padding": 0, "margin": 0, "gap": 0,
                              "border-radius": 0, "font-size": 0,
                              "line-height": 0}
LEGACY_FALLBACK_HEX_MAX = 0  # ci-ar 2026-12-23: 14->0
LEGACY_FRONTEND_LITERAL_MAX = {
    "frontend/src/lazy/monaco-editor.ts": 12,
    "frontend/src/workbench/avatar-editor.tsx": 1,
    "frontend/src/workbench/connect-island.tsx": 0,
    "frontend/src/workbench/living3d-chunk.ts": 2,
    "frontend/src/workbench/log-viewer.tsx": 9,
    "frontend/src/workbench/modal-island.tsx": 1,
    "frontend/src/workbench/model-usage-island.tsx": 5,
    "frontend/src/workbench/org-stage-island.tsx": 2,
    "frontend/src/workbench/settings-island.tsx": 4,
    "frontend/src/workbench/task-island.tsx": 2,
    "frontend/src/workbench/xterm-terminal.tsx": 5,
}
# Inline <svg> outside icons.tsx: command-palette search glyph only.
LEGACY_INLINE_SVG_FILES = {"command-palette-island.tsx"}
# Host-page inline <svg> in static HTML (menu buttons etc.), frozen count.
# ci-ap 2026-12-23: 8 处相同汉堡图标收单源 DOM 注入，宿主内联 svg 16 -> 8，天花板随真减下调。
LEGACY_HOST_SVG_MAX = 8
# Third-party brand colors in APPS data table are data, not design tokens.
BRAND_DATA_MARKERS = ("const APPS=", "const APP_ICONS=")


def _css():
    for p in sorted((ROOT / "ui2-clean" / "assets").glob("*.js")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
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
    # ci36: prefers-contrast token redefinition (beauty6-b131 item034
    # 高对比: --line deepened under more-contrast) is token-area, not
    # component CSS. Exempt only a media block whose every inner rule
    # is :root/dark custom-property definitions; a component rule or
    # literal declaration inside it does not match and still fails.
    contrast = re.search(
        r"@media\(prefers-contrast:more\)\{"
        r"((?:(?::root|html\[data-theme=\"dark\"\])"
        r"\{(?:--[a-z0-9-]+:[^};]+;?)+\})+)\}", body)
    if contrast:
        root = root + "\n" + contrast.group(0)
        body = body[:contrast.start()] + body[contrast.end():]
    # ci41: accent preset blocks (beauty6-b173) redefine only
    # existing root tokens, same token-area principle as dark/
    # contrast above; a component declaration inside does not
    # match and still fails.
    accent = re.findall(
        r'html(?:\[data-theme="dark"\])?\[data-accent="[a-z]+"\]'
        r"\{(?:--[a-z0-9-]+:[^};]+;?)+\}", body)
    for block in accent:
        root = root + "\n" + block
        body = body.replace(block, "", 1)
    # ci41-ui2: scoped token-definition rules (season/accent-swatch/
    # img-viewer/body shadow tokens) redefine only custom
    # properties, same token-area principle as dark/contrast/accent
    # above; a rule with any component declaration does not match
    # and its literals still fail below.
    scoped = re.findall(
        r"[^{}]+\{(?:--[a-z0-9-]+:[^};]+;?)+\}", body)
    for block in scoped:
        root = root + "\n" + block
        body = body.replace(block, "", 1)
    body = re.sub(r"html\{color-scheme:[a-z]+\}", "", body)
    # Strip comments from the component area.
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    return root, body


def test_css_component_area_has_no_literal_colors():
    _, body = _css()
    assert len(re.findall(r"#[0-9a-fA-F]{3,8}\b", body)) \
        <= LEGACY_LITERAL_COLORS_MAX
    assert len(re.findall(r"\brgba?\([^)]*\)", body)) \
        <= LEGACY_LITERAL_RGBA_MAX


def test_css_component_area_has_no_literal_spacing_radius_fontsize():
    _, body = _css()
    for prop, ceiling in LEGACY_LITERAL_SPACING_MAX.items():
        hits = [m.group(0) for m in
                re.finditer(prop + r"(?:-[a-z]+)?\s*:([^;}]+)", body)
                if re.search(r"\d+(?:\.\d+)?px", m.group(1))]
        assert len(hits) <= ceiling, (prop, len(hits), hits[:3])


def test_css_var_refs_resolve_to_root_tokens():
    root, body = _css()
    defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    refs = set(re.findall(r"var\((--[a-z0-9-]+)", body))
    assert refs - defined <= LEGACY_UNDEFINED_VARS, refs - defined
    # Literal fallbacks are a second token source: frozen ceiling.
    assert len(re.findall(r"var\(--[a-z0-9-]+,\s*#[0-9a-fA-F]", body)) \
        <= LEGACY_FALLBACK_HEX_MAX


def test_dark_block_only_redefines_root_tokens():
    for p in sorted((ROOT / "ui2-clean" / "assets").glob("*.js")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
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
    # Frozen per-file ceilings (ci-i); a new file or growth fails.
    import collections
    counts = dict(collections.Counter(f for f, _ in bad))
    for f, n in counts.items():
        assert n <= LEGACY_FRONTEND_LITERAL_MAX.get(f, 0), (f, n)


def test_icons_single_source():
    for p in sorted(SRC.rglob("*.tsx")):
        if p.name == "icons.tsx":
            continue
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"<svg\b[^>]*>", t):
            # Org-chart edge diagram is not an icon; the palette
            # search glyph is the one registered legacy exception.
            assert "org-edges" in m.group(0) \
                or p.name in LEGACY_INLINE_SVG_FILES, (p.name, m.group(0))
    for p in sorted((ROOT / "ui2-clean" / "assets").glob("*.js")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
    text = INDEX.read_text(encoding="utf-8")
    assert text.count("<svg") <= LEGACY_HOST_SVG_MAX
    for marker in BRAND_DATA_MARKERS:
        assert text.count(marker) == 1, marker


# 2026-12-24 设计系统收敛天花板: 变体数只许减, 禁exact-value新档位
TOKEN_FAMILY_MAX = {"--spx-": 2, "--fs-": 10,  # ci-repair-beauty-fe: +--fs-18 (beauty5批2 +键18px定版令牌化)
                    "--rd-": 6,
                    "--surface-": 3, "--gray-": 0, "--shade-": 0,
                    "--veil-": 3}
TOKEN_TOTAL_MAX = 127  # beauty4批1动效+5(119->124)+批2滚动条+3(124->127)+批3删死令牌--danger-fixed(127->126); ci-repair-beauty-fe +--fs-18(126->127); ci5 batch27/28新档+20后别名合并-20回127,天花板不抬


def test_token_variant_ceilings():
    root, body = _css()
    defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    # dark block redefines subset; count :root definitions only
    for p in sorted((ROOT / "ui2-clean" / "assets").glob("*.js")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
    text = INDEX.read_text(encoding="utf-8")
    style = text.split("<style>", 1)[1].split("</style>", 1)[0]
    root_only = style.partition("}\n")[0]
    root_defined = set(re.findall(r"(--[a-z0-9-]+)\s*:", root_only))
    assert len(root_defined) <= TOKEN_TOTAL_MAX, len(root_defined)
    for prefix, ceiling in TOKEN_FAMILY_MAX.items():
        n = len([t for t in root_defined if t.startswith(prefix)])
        assert n <= ceiling, (prefix, n)
    # z-index / font-weight must use named tiers, no literal variants
    assert not re.findall(r"z-index\s*:\s*\d+", body)
    assert not re.findall(r"font-weight\s*:\s*\d+", body)
    # hand-written shadows: only registered ring/fade exceptions
    shadows = [v.strip() for v in
               re.findall(r"box-shadow\s*:\s*([^;}]+)", body)]
    hand = [v for v in shadows if not v.startswith("var(--shadow-")
            and v != "none"]
    assert len(hand) <= 3, hand


def test_naming_convergence_no_legacy_terms():
    # 例行 is the sole routine name; 保险库 sole vault name;
    # main surfaces say 空间 not 公司 (deep company-entity form
    # labels in org management are backend entity names, retained).
    for p in sorted(SRC.rglob("*.tsx")) + sorted(SRC.rglob("*.ts")):
        t = p.read_text(encoding="utf-8")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
    for p in sorted((ROOT / "ui2-clean" / "assets").glob("*.js")):
        t = p.read_text(encoding="utf-8", errors="ignore")
        for term in ("例程", "保险箱", "定时任务"):
            assert term not in t, (p.name, term)
    text = INDEX.read_text(encoding="utf-8")
    for term in ("例程", "保险箱", "定时任务", "未命名公司",
                 "公司空间概览"):
        assert term not in text, term
    # Approval entries converge on one openApprovals registration;
    # skills/tools share one island component (capability centre).
    assert text.count('register("ownerSummary"') == 1
