"""界面剩余核查守卫（2026-12-25）：文案常量/标签注册表、能力中心
三页签、保险库叫法、创建高级设置真控件与预算单位、live 透传。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def read(p):
    return p.read_text(encoding="utf-8")


def test_copy_constants_single_source():
    copy = read(WB / "copy.ts")
    assert "export const COPY" in copy
    assert "export const STATUS_LABEL" in copy
    assert "export function statusLabel" in copy
    for name in ("skills-island.tsx", "settings-island.tsx",
                 "connect-island.tsx", "model-usage-island.tsx"):
        src = read(WB / name)
        assert 'from "./copy"' in src, name
        assert '<Tag t="未连接" />' not in src, name
        assert '<span className="chip">未连接</span>' not in src, name


def test_capability_tabs_both_surfaces():
    skills = read(WB / "skills-island.tsx")
    assert 'aria-label="能力中心"' in skills
    assert "onGoApps" in skills
    assert 'snap.tab !== "skills"' not in skills
    apps = read(WB / "apps-island.tsx")
    assert 'aria-label="能力中心"' in apps
    assert "onGoSkills" in apps and "onGoTools" in apps
    host = read(ROOT / "ui2-clean/index.html")
    assert "onGoApps:function" in host
    assert "onGoSkills:function" in host
    assert "onGoTools:function" in host


def test_vault_naming_unified():
    for name in ("settings-island.tsx", "cards-island.tsx"):
        src = read(WB / name)
        assert "后端保险库" not in src, name
        assert "保险库（后端凭据库）" not in src, name


def test_create_advanced_true_controls():
    src = read(WB / "create-island.tsx")
    # CEO 不显示职位框、不选部门共享
    assert 'adv.identity !== "chief"' in src
    assert 'adv.identity === "member" && <option value="department">' in src
    # 技能/协作真控件
    assert "pluginsMcp" in src and "collabMode" in src
    assert 'id="fPluginsMcp"' in src and 'id="fCollabMode"' in src
    # 预算单位写清
    assert "每月用量提醒（tokens" in src
    # 审批值与后端枚举对齐
    assert 'value="ask_risky"' in src and 'value="auto_all"' in src
    assert "initialDuty" in src and "budgetOk" in src
    host = read(ROOT / "ui2-clean/index.html")
    assert "initialDuty:prefill" in host
    assert 'document.getElementById("fDesc")' not in host
    settings = read(WB / "settings-island.tsx")
    assert 'head("技能启停"' in settings
    assert "能力中心（技能）" not in settings


def test_live_passthrough_not_silent_drop():
    host = read(ROOT / "ui2-clean/index.html")
    assert "monthly_usage_limit" in host
    assert "collaboration_mode" in host
    assert "plugins_enabled:adv.pluginsMcp" in host
    draft = read(ROOT / "src/integrations/openmausbot/creation_draft.py")
    for key in ("monthly_usage_limit", "collaboration_mode",
                "plugins_enabled", "mcp_enabled"):
        assert key in draft, key
    gw = read(ROOT / "src/gateway/workbench.py")
    assert '"monthly_token_limit": payload["monthly_usage_limit"]' in gw
    assert 'advanced_config["collaboration"]' in gw
    assert 'advanced_config["skills_tools"]' in gw


def test_adv_summary_44():
    host = read(ROOT / "ui2-clean/index.html")
    assert "details.adv summary{min-height:var(--ctl)" in host


def test_draft_advanced_values_validated():
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from integrations.openmausbot.creation_draft import create_creation_draft

    draft = create_creation_draft(
        "负责测试", name="测试员", avatar_id=1,
        advanced={"monthly_usage_limit": 1000000,
                  "collaboration_mode": "none",
                  "plugins_enabled": False, "mcp_enabled": False})
    assert draft.advanced["monthly_usage_limit"] == 1000000
    assert draft.advanced["collaboration_mode"] == "none"
    assert draft.advanced["plugins_enabled"] is False
    for bad in ({"monthly_usage_limit": -1},
                {"monthly_usage_limit": float("nan")},
                {"monthly_usage_limit": float("inf")},
                {"monthly_usage_limit": True},
                {"collaboration_mode": "everyone"},
                {"plugins_enabled": "off"},
                {"mcp_enabled": 0}):
        try:
            create_creation_draft("负责测试", advanced=bad)
        except ValueError:
            pass
        else:  # pragma: no cover - fail closed assertion
            raise AssertionError(f"invalid advanced accepted: {bad}")
