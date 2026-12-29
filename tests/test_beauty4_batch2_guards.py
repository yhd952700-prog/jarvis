"""Beauty round 4 batch 2 guards (rows 43-84, 2026-12-25).

Empty/loading/error/not-connected unification + mobile gesture /
keyboard focus / scrollbar. Before measure (desktop/mobile, mock
API): aria-busy 0 everywhere, skeleton bars flashed immediately,
scrollbars system-default (scrollbar-width/color auto, no tokens),
.tap-card:focus-visible had a double-paren invalid declaration,
.search input outline:0 with no :focus-within compensation,
apps-pop/jf-select focus compensated by background only, sheet
release snapped with no rebound transition, not-connected keys in
the connect card stayed enabled with no reason, self-written
empty/error/offline markup remained on task/trash/evidence/apps/
data-table surfaces. Shape/function kept.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
SRC = ROOT / "frontend" / "src" / "workbench"


def _html():
    return INDEX.read_text(encoding="utf-8")


def _css():
    return _html().split("<style>", 1)[1].split("</style>", 1)[0]


def _src(name):
    return (SRC / name).read_text(encoding="utf-8")


def test_skeleton_delay_and_aria_busy():
    s = _src("state-island.tsx")
    assert "export const SKELETON_DELAY_MS = 400;" in s
    assert "window.setTimeout(() => setShown(true), SKELETON_DELAY_MS)" in s
    assert 'aria-busy="true"' in s
    assert "data-jc-skeleton-delay={SKELETON_DELAY_MS}" in s
    # bars render only once shown; label/status from first frame
    assert "{shown && (" in s
    assert 'role="status"' in s


def test_error_retry_no_double_fire():
    s = _src("state-island.tsx")
    assert "const [retrying, setRetrying] = useState(false);" in s
    assert "if (!onRetry || retrying) return;" in s
    assert "disabled={retrying}" in s
    assert "onRetry?: () => void | Promise<void>;" in s
    # both inline/card and page buttons go through fire()
    assert s.count("onClick={fire}") == 2
    assert "onClick={onRetry}" not in s


def test_not_connected_state_single_authority():
    s = _src("state-island.tsx")
    assert "export function NotConnectedState" in s
    assert s.count('data-jc-state="offline"') >= 2
    assert ('export const NOT_CONNECTED_REASON = '
            '"未连接后端，连接后可用";') in s
    # migrated surfaces use it; no self-written offline divs remain there
    # beauty6 b6: files unconnected placeholder merged into the
    # task card (return null), so files carries only the trash one
    for name, n in (("cards-island.tsx", 2), ("files-island.tsx", 1),
                    ("evidence-island.tsx", 1),
                    ("computer-island.tsx", 1)):
        assert _src(name).count("<NotConnectedState") == n, name
    assert '<div className="bc-note">未连接后端' not in _src(
        "cards-island.tsx")
    assert '<div className="bc-note">任务读取失败' not in _src(
        "cards-island.tsx")


def test_state_component_adoption_counts():
    counts = {}
    for pat in ("EmptyState", "LoadingSkeleton", "ErrorRetry",
                "NotConnectedState"):
        counts[pat] = sum(
            p.read_text(encoding="utf-8").count("<" + pat)
            for p in SRC.glob("*.tsx"))
    # Exact adoption counts (batch2 floors, then beauty6 b6 merged
    # the files unconnected placeholder into the task card: 6->5;
    # exact dict is stricter than the old floors in both directions)
    assert counts == {"EmptyState": 50, "LoadingSkeleton": 20,  # ci16: +1 EmptyState
                      "ErrorRetry": 12, "NotConnectedState": 5}, counts
    assert "if (!snap.live) return null;" in _src("files-island.tsx")
    # data-table + apps empty lines migrated off bare <p>
    assert "<EmptyState" in _src("data-table.tsx")
    assert _src("apps-island.tsx").count(
        '<p className="jc-empty-line">暂无') == 0


def test_not_connected_keys_disabled_with_reason():
    s = _src("connect-island.tsx")
    assert 'import { NOT_CONNECTED_REASON } from "./state-island";' in s
    assert "disabled={busy || !snap.live}" in s
    assert "NOT_CONNECTED_REASON" in s.split("const btn =")[1][:600]
    # subscription keys likewise
    # ci16 b20: subscription keys share the one disabled gate
    assert s.count("disabled={busy || !snap.live}") == 1
    assert "disabled={busy || !snap.live || supported === false}" in s


def test_tap_card_focus_visible_valid():
    css = _css()
    assert ".tap-card:focus-visible{outline:2px solid " \
        "var(--focus-ring);outline-offset:2px}" in css
    assert "var(--focus-ring))" not in css


def test_outline_compensation_registered():
    css = _css()
    # .search input outline:0 now compensated by container ring
    assert ".search:focus-within{outline:2px solid " \
        "var(--focus-ring);outline-offset:2px}" in css
    # apps-pop / jf-select: background-only compensation replaced
    assert ".apps-pop button:focus-visible{outline:2px solid " \
        "var(--focus-ring);outline-offset:-2px}" in css
    assert ".jf-select-item[data-highlighted]{outline:2px solid " \
        "var(--focus-ring);outline-offset:-2px}" in css
    assert ".apps-pop button.on,.apps-pop button:focus-visible{" \
        "background:var(--surface-selected)}" in css
    # remaining outline:none are registered compensations only:
    # comp-in input (container :focus-within amber ring) and
    # jf-search-input (own :focus-visible ring, higher specificity)
    assert ".comp-in:focus-within{border-color:var(--amber)" in css
    assert ".comp-in input:focus-visible{outline:none}" in css
    assert ".jf-search-input:focus-visible{outline:2px solid " \
        "var(--focus-ring);outline-offset:2px}" in css
    assert css.count("outline:none") == 2, css.count("outline:none")


def test_scrollbar_tokens_light_dark():
    css = _css()
    # ci5别名合并: scroll-* 别名删除, 直接引用 border-strong/ink3/transparent
    for tok in ("--border-strong:", "--ink3:"):
        assert tok in css, tok
    assert "--scroll-thumb" not in css
    # referenced tokens have distinct light/dark values, so the
    # scrollbar resolves per theme without a second colour literal
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    dark = css[css.index('html[data-theme="dark"]{'):]
    dark = dark[:dark.index("}\n")]
    for tok in ("--border-strong:", "--ink3:"):
        assert tok in root and tok in dark, tok
    assert "scrollbar-width:thin" in css
    assert "scrollbar-color:var(--border-strong) transparent" in css
    assert "::-webkit-scrollbar-thumb{background:" \
        "var(--border-strong)" in css
    assert "::-webkit-scrollbar-thumb:hover{background:" \
        "var(--ink3)}" in css
    # fine-pointer only: phones keep the system overlay scrollbar
    # ci45: marker comment stripped by ci43 gzip trim; anchor to the
    # scrollbar rule itself, fine-pointer media must precede it.
    i = css.index("scrollbar-width:thin;"
                  "scrollbar-color:var(--border-strong) transparent")
    assert "@media(hover:hover) and (pointer:fine)" in css[max(0, i - 400):i]
    # beauty6 b6: pills wrap visible instead of horizontal scroll,
    # so the hidden-scrollbar rule is retired with the scroll itself
    assert (".jc-apps-pills{display:flex;gap:var(--sp-2);flex-wrap:wrap;"
            "overflow:visible;margin:0 0 var(--sp-2);"
            "padding-bottom:var(--sp-1)}") in css
    assert ".jc-apps-pills::-webkit-scrollbar{display:none}" in css
    # ci22 b82 category one-row: pills scroll-x with fade mask,
    # scrollbar hidden both engines (webkit rule above + thin-none)
    assert css.count("scrollbar-width:none") == 4  # b102 work-tabs + b103 apps-pills one-row scroll


def test_sheet_drag_rebound_and_thresholds():
    css = _css()
    assert '.ph-sheet:not([data-dragging="true"]){transition:' \
        'transform var(--dur-drawer) var(--ease-out)}' in css
    s = _src("mobile-island.tsx")
    assert "const GESTURE_CLOSE_PX = 72;" in s
    assert "const GESTURE_FLICK_V = 0.45;" in s
    assert "const SHEET_RESIST_AFTER = 120;" in s
    assert 'data-dragging={dragging ? "true" : undefined}' in s
    # edge-swipe shares the same threshold pair, no second literals
    assert "mx > GESTURE_CLOSE_PX || vx > GESTURE_FLICK_V" in s
    assert "72 ||" not in s and "0.45)" not in s


def test_token_ceiling_127():
    css = _css()
    root = css[css.index(":root{"):css.index("html{color-scheme")]
    tokens = set(re.findall(r"(--[a-z0-9-]+)\s*:", root))
    assert len(tokens) <= 127, sorted(tokens)
    assert {"--border-strong", "--ink3"} <= tokens
    assert not {"--scroll-thumb", "--scroll-track",
                "--scroll-thumb-hover"} & tokens  # ci5别名合并


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()
