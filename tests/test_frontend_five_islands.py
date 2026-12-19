"""五家前端融合第一批：islands 替换聊天/员工列表/创建的静态契约。"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def test_old_renderers_deleted():
    assert "function rosterHTML" not in HTML
    assert "function msgsHTML" not in HTML

def test_islands_wired():
    assert "renderRosterIsland" in HTML and "renderChatIsland" in HTML
    assert "__JARVIS_ISLANDS_START__" in HTML
    assert "JarvisIslandsBoot" in HTML

def test_create_uses_creation_drafts():
    assert "createBotDraft" in HTML and "confirmBotDraft" in HTML
    assert "discardBotDraft" in HTML

def test_workbench_sources_exist():
    for name in ("islands.tsx", "create-island.tsx", "connect-island.tsx",
                 "model-usage-island.tsx", "markdown-stream-blocks.ts",
                 "transcript-follow.ts", "entry.ts"):
        assert (ROOT / "frontend/src/workbench" / name).is_file(), name
    assert (ROOT / "docs/frontend-five-comparison-20261219.md").is_file()

def test_upstream_attribution():
    src = (ROOT / "frontend/src/workbench/markdown-stream-blocks.ts").read_text(encoding="utf-8")
    assert "OpenMausBot" in src and "Apache-2.0" in src

def test_no_patch_overlap_in_replaced_modules():
    """Hughes: no patches, no overlap. Replaced modules keep one authority."""
    workbench = "".join(
        (ROOT / "frontend/src/workbench" / name).read_text(encoding="utf-8")
        for name in ("islands.tsx", "create-island.tsx", "connect-island.tsx",
                     "model-usage-island.tsx", "entry.ts")
    )
    # Structured snapshots only: no HTML-string channel, no local style block.
    assert "dangerouslySetInnerHTML" not in workbench
    assert "<style" not in workbench
    for term in ("avatarHtml", "approvalHtml", "suggestHtml", "__jcEmptyHTML",
                 "function emptyHTML", "function suggestHTML",
                 "function permApprovalCardsHTML"):
        assert term not in HTML, term
    # The whole abandoned duplicate library is deleted: no second chat /
    # roster / task / settings components, no second state hooks, no
    # Tailwind style authority. frontend/src holds only workbench islands.
    for rel in ("frontend/src/components", "frontend/src/hooks",
                "frontend/src/types", "frontend/src/utils",
                "frontend/src/index.ts", "frontend/src/index.css",
                "frontend/tailwind.config.js", "frontend/postcss.config.js",
                "frontend/vite.config.ts"):
        assert not (ROOT / rel).exists(), rel
    src_files = sorted(
        str(p.relative_to(ROOT / "frontend/src"))
        for p in (ROOT / "frontend/src").rglob("*") if p.is_file())
    assert src_files == [
        "workbench/connect-island.tsx", "workbench/create-island.tsx",
        "workbench/entry.ts", "workbench/islands.tsx",
        "workbench/markdown-stream-blocks.ts",
        "workbench/model-usage-island.tsx",
        "workbench/transcript-follow.ts"], src_files
    pkg = (ROOT / "frontend/package.json").read_text(encoding="utf-8")
    assert "tailwind" not in pkg and "postcss" not in pkg


def test_connect_usage_islands_replace_old_html():
    """Batch C: connect wizard + model/usage/approval islands, no overlap."""
    for term in ("function mhPanelHTML", "function subConnect",
                 "function toggleCustomSub", "function addCustomSub",
                 "function pickModel", "mhKeyPresent", "_mhCache",
                 "function apprTierSelectHTML", "setUsageChart",
                 "data-us-act", 'id="view-usage"', 'id="ph-usage"',
                 "function liveOAuthNoticeHTML", "function liveOidcFill",
                 "optionsHTML"):
        assert term not in HTML, term
    for term in ("mountConnectIsland", "mountUsageIsland",
                 "mountApprovalTierIsland", "setUsageIsland",
                 "apprTierIsland"):
        assert term in HTML, term
    connect = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(encoding="utf-8")
    usage = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(encoding="utf-8")
    # Upstream attribution + licences, enterprise/ never used.
    assert "Paperclip" in connect and "MIT" in connect
    assert "Rakazo" in connect and "Apache-2.0" in connect
    assert "Paperclip" in usage and "OpenClaw" in usage
    # Key: memory-only form state, cleared on use, never persisted/logged.
    assert 'type="password"' in connect and 'autoComplete="off"' in connect
    for term in ("localStorage", "sessionStorage", "console."):
        assert term not in connect, term
    # Unpriced cost is unknown, never zero; sensitive/reserved always ask.
    assert "未知价" in usage and "cost == null" in usage
    assert "always ask" in usage
    # Wizard state machine guards double submit.
    assert "transitionConnect" in connect and "oauth-starting" in connect
