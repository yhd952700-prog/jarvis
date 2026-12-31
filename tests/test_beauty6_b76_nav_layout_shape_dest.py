"""beauty6-b76: menu nav empty root fix + layout/shape/destination
sitewide (Hughes nodded all three comparisons 2026-12-27 06:51-52).

Root cause nav empty: NavView lived in lazy secondary-islands chunk;
file:// dynamic import CORS-blocked, proxy queued renderNav and the
catch swallowed it, so #nav stayed empty and four entries were
unreachable. Fix: nav moves to first-screen main bundle
(nav-island.tsx), sole authority, org-stage no longer owns it.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
NAV = ROOT / "frontend/src/workbench/nav-island.tsx"
ENTRY = ROOT / "frontend/src/workbench/entry.ts"
ORG = ROOT / "frontend/src/workbench/org-stage-island.tsx"


def _b76():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b76" in host
    return host.split("beauty6-b76", 1)[1].split("</style>", 1)[0]


def test_nav_in_main_bundle_not_lazy():
    assert NAV.exists()
    src = NAV.read_text(encoding="utf-8")
    for label in ("工作", "日历", "组织架构", "连接模型", "设置"):
        assert label in src
    assert 'aria-current' in src
    entry = ENTRY.read_text(encoding="utf-8")
    assert 'from "./nav-island"' in entry
    assert "mountNavIsland" in entry
    org = ORG.read_text(encoding="utf-8")
    assert "export function NavView" not in org


def test_host_render_nav_uses_main_bundle():
    host = HOST.read_text(encoding="utf-8")
    assert "mountNavIsland" in host.split("function renderNav", 1)[1][:400]


def test_layout_centre_lead_hierarchy():
    css = _b76()
    assert ".app{grid-template-columns:248px minmax(0,1fr)}" in css
    assert "#view-chat.on{grid-template-columns:minmax(0,1fr) 320px}" in css
    assert ".page h2{font-size:var(--fs-24);font-weight:var(--fw-bold)}" in css
    assert ".page .sub{color:var(--ink3);font-size:var(--fs-13)}" in css
    assert ".page .cards{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}" in css


def test_shape_one_family():
    css = _b76()
    assert ".menu-pop,.modal,.jc-npanel{border-radius:var(--rd-16);box-shadow:var(--shadow-float)}" in css
    assert ".card,.page .cards>*{border-radius:var(--rd-16);box-shadow:var(--shadow-card)}" in css
    assert ".av,.avatar{border-radius:var(--rd-12)}" in css


def test_destination_breadcrumb_highlight():
    css = _b76()
    assert "#menuPop .nav button.on{background:var(--surface-selected);color:var(--ink);font-weight:var(--fw-med)}" in css
    assert ".jc-crumb-path b{color:var(--ink);font-weight:var(--fw-med)}" in css
    assert ".jc-crumb-path a{color:var(--ink3);text-decoration:none}" in css
