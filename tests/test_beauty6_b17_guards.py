"""Beauty6 b17: employee profile item-by-item vs backend.

Backend authority: src/workbench/advanced_config.py six groups.
The profile view reads advanced_config truth; the edit form must
derive from the same source (saving must never overwrite backend
peer list / notifications / soft limit / disabled lists / security
codes with snapshot-label defaults), and every backend field the
create form (b16) promised is set in the profile must really be
settable there -- nothing silently invisible.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
    encoding="utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
BACKEND = (ROOT / "src/workbench/advanced_config.py").read_text(
    encoding="utf-8")


def test_b17_edit_init_same_source_as_view():
    # editInit derives from advCfgOf (advanced_config), not only from
    # snapshot label fields the host does not derive from the config.
    init = PROFILE.split("function editInit")[1].split("function buildForm")[0]
    for token in ("advCfgOf", "peer_agent_ids", "notifications",
                  "soft_limit_usd", "disabled_skills",
                  "permission_profile", "approval_policy"):
        assert token in init, token


def test_b17_skills_tools_full_edit():
    for field in ("disabled_apps", "plugins_enabled", "mcp_enabled",
                  "tool_categories"):
        assert field in BACKEND and field in PROFILE, field
    # Separate switches, six tool categories, apps list from host APPS.
    assert "fPlugins" in PROFILE and "fMcp" in PROFILE
    for cat in ("browser", "computer", "terminal", "files", "mcp",
                "plugins"):
        assert cat in PROFILE, cat
    assert "allApps" in PROFILE and "allApps:" in HOST
    # buildForm writes form state, not prev-preservation, for these.
    form = PROFILE.split("function buildForm")[1].split(
        "function ProfileEdit")[0]
    assert "disabled_apps: f.disabledApps" in form
    assert "plugins_enabled: f.plugins" in form
    assert "mcp_enabled: f.mcp" in form
    assert "tool_categories: f.toolCategories" in form


def test_b17_memory_budget_full_edit():
    for field in ("department_shared", "space_knowledge",
                  "company_knowledge", "warn_at_ratio",
                  "model_resource_note"):
        assert field in BACKEND and field in PROFILE, field
    form = PROFILE.split("function buildForm")[1].split(
        "function ProfileEdit")[0]
    assert "warn_at_ratio: warnRatio" in form and "f.warnRatio" in form
    assert "model_resource_note: f.modelNote" in form


def test_b17_notify_group_and_perm_labels():
    # Notifications belong to the collaboration group (view group 5),
    # not budget. Permission labels match create form four profiles;
    # two labels for one custom code are gone.
    assert PROFILE.index("通知方式") < PROFILE.index('sub(5, "预算与限制"')
    for label in ("继承全局默认", "只读与拟稿", "自定义"):
        assert label in PROFILE, label
    assert "开发工程师" not in PROFILE
    assert "运营执行" not in PROFILE
