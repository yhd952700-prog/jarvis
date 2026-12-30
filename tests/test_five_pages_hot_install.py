"""Five-pages hot install guard (Hughes 2026-12-30 11:43)."""
from src.common.five_pages_hot import five_pages_status


def test_five_pages_cover_all_houses_and_wechat_off():
    status = five_pages_status()
    pages = {p["page"] for p in status["pages"]}
    assert pages == {"connect-apps", "skills", "tools", "chat-channels",
                     "memory-knowledge"}
    names = {h["name"] for p in status["pages"] for h in p["houses"]}
    for want in ("corsair", "google-workspace-cli", "github-mcp-server",
                 "graphify", "spec-kit", "langbot", "dsh-im",
                 "claude-mem", "hindsight", "mem0", "cognee", "graphiti"):
        assert want in names, want
    wechat = [h for p in status["pages"] for h in p["houses"]
              if h["name"] == "wechat-bot"][0]
    assert wechat["default_enabled"] is False
    assert "封号" in wechat["risk"]
    spec = [h for p in status["pages"] for h in p["houses"]
            if h["name"] == "spec-kit"][0]
    assert spec["licence"] == "MIT"
    assert isinstance(spec["installed"], bool)


def test_status_counts_add_up():
    status = five_pages_status()
    total = sum(len(p["houses"]) for p in status["pages"])
    assert status["house_count"] == total
    assert 0 <= status["installed_count"] <= total


def test_install2_wiring_truth():
    status = five_pages_status()
    by = {h["name"]: h for p in status["pages"] for h in p["houses"]}
    # graphify already declared (codegraph extra + release lock):
    # licence is Apache-2.0 AND MIT, wiring must not say pending.
    assert by["graphify"]["licence"] == "Apache-2.0 AND MIT"
    assert by["graphify"]["wiring"] == "declared"
    # spec-kit truly declared dependency this batch.
    assert by["spec-kit"]["wiring"] == "declared"
    # github-mcp entry is the in-repo MCP preset (docker + vault).
    assert by["github-mcp-server"]["wiring"] == "mcp-preset"
    # not-yet houses stay honestly pending, never fake-installed.
    for name in ("corsair", "langbot", "dsh-im", "claude-mem", "cognee"):
        assert by[name]["wiring"] == "pending", name
