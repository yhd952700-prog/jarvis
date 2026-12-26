"""界面剩余核查守卫（2026-12-25）：文案常量/按域标签注册表、能力中心
四页签、保险库叫法、创建高级设置真控件与预算单位、live 透传。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def read(p):
    return p.read_text(encoding="utf-8")


def test_copy_constants_single_source():
    copy = read(WB / "copy.ts")
    assert "export const COPY" in copy
    # 状态表按域注册，扁平总表/扁平函数已删（同码不同域说法不同）
    for name in ("TASK_STATUS_LABEL", "TERMINAL_STATUS_LABEL",
                 "COMPUTER_STATE_LABEL", "COMPUTER_OUTCOME_LABEL"):
        assert f"export const {name}" in copy, name
    assert "export const STATUS_LABEL" not in copy
    assert "export function statusLabel" not in copy
    # 已删死常量（零引用，capabilityTools 旧值「工具」与统一叫法冲突）
    for dead in ("unconnectedBackend", "capabilityApps",
                 "capabilitySkills", "capabilityTools"):
        assert dead not in copy, dead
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
    # 两面同为四页签（连接应用/技能/聊天工具/外部工具接口），只用
    # aria-selected 不叠 aria-pressed；apps 四按钮逐个写，skills
    # 一个直写 + 三个 map 渲染
    for src, literal_tabs in ((skills, 2), (apps, 4)):
        seg = src.split('aria-label="能力中心"', 1)[1].split("</div>", 1)[0]
        assert seg.count('role="tab"') == literal_tabs, seg
        assert "aria-pressed" not in seg, seg
        for label in ("连接应用", "技能", "聊天工具", "外部工具接口"):
            assert label in seg, label
    assert '[["skills", "技能"], ["tools", "聊天工具"],' in skills
    assert '["mcp", "外部工具接口"]]' in skills
    # apps 第 4 页签接线点：宿主 onGoMcp 双端 show/phShow("skills")
    # 后 JarvisSkills.openTab("mcp")（与 onGoSkills/onGoTools 同写法）
    assert "onGoMcp" in apps
    # 弹层统一叫「聊天工具」；复合 aria-label 同步改名
    # 「连接应用、技能与聊天工具」（batch B 页签序 apps/skills/tools；menus/mobile/宿主静态处 + en 词条）
    menus = read(WB / "menus-island.tsx")
    assert '["tools", "聊天工具"' in menus
    assert '["tools", "工具"' not in menus
    assert 'aria-label="连接应用、技能与聊天工具"' in menus
    mobile = read(WB / "mobile-island.tsx")
    assert 'aria-label="连接应用、技能与聊天工具"' in mobile
    assert "连接应用、工具与技能" not in menus + mobile
    en = read(WB / "locales/en.json")
    assert '"连接应用、技能与聊天工具": "Connect apps, skills and chat tools"' in en
    host = read(ROOT / "ui2-clean/index.html")
    assert "onGoApps:function" in host
    assert "onGoSkills:function" in host
    assert "onGoTools:function" in host
    assert 'onGoMcp:function(){if(document.body.classList.contains("mobile"))' \
        'phShow("skills");else show("skills");' \
        'if(window.JarvisSkills)JarvisSkills.openTab("mcp")}' in host
    author = _host_author(host)
    assert 'aria-label="连接应用、技能与聊天工具"' in author
    assert "连接应用、工具与技能" not in author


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


def _copy_entries():
    copy = read(WB / "copy.ts")
    block = copy.split("export const COPY = {", 1)[1].split("} as const;", 1)[0]
    return dict(re.findall(r'^\s+(\w+):\s*"([^"]*)"', block, re.M))


# allowlist：以下文件归 W1/他线所有，同句尚未迁入 copy.ts；其所有者
# 迁入后删对应行，守卫随即对该文件生效。只豁免精确整句字面量。
MIGRATED_ALLOWLIST = {
    ("modal-island.tsx", "spaceOnlyHint"),
    ("cards-island.tsx", "spaceOnlyTitle"),
    ("cards-island.tsx", "allSpacesTitle"),
    ("cards-island.tsx", "loadingBackend"),
    ("settings-island.tsx", "auditLogEmpty"),
    ("org-stage-island.tsx", "allSpacesOption"),
}


def _host_author(host=None):
    """宿主作者区：剥 islands bundle 与 copy 生成片段后的 index.html。"""
    if host is None:
        host = read(ROOT / "ui2-clean/index.html")
    author = re.sub(
        r"/\*__JARVIS_ISLANDS_START__\*/.*?/\*__JARVIS_ISLANDS_END__\*/",
        "", host, flags=re.S)
    return re.sub(
        r"/\*__JARVIS_COPY_START__\*/.*?/\*__JARVIS_COPY_END__\*/",
        "", author, flags=re.S)


# 已迁宿主的 COPY 长句：作者区只许 JCOPY 引用，字面量再现即红。
HOST_MIGRATED_KEYS = (
    "offlineNoFakeSuccess", "offlineManageUnavailable",
    "offlineNotExecuted", "opFailedNoFake", "statusReadFailed",
    "offlineNumbersNotReal", "createFirstEmployee", "vaultEntrySpace",
    "approvalAskRisky", "loadingBackend",
)


def test_copy_inline_generated_from_copy_ts():
    import json

    entries = _copy_entries()
    generated = read(ROOT / "ui2-clean/copy.inline.js")
    expect = ('JarvisClean.register("copy",Object.freeze('
              + json.dumps(entries, ensure_ascii=False,
                           separators=(",", ":"))
              + "));\n")
    assert generated == expect, \
        "copy.inline.js 与 copy.ts 生成不一致（跑 inject-copy.mjs）"
    host = read(ROOT / "ui2-clean/index.html")
    assert generated in host, "copy.inline.js 未逐字内联进 index.html"
    for marker in ("/*__JARVIS_COPY_START__*/", "/*__JARVIS_COPY_END__*/"):
        assert host.count(marker) == 1, marker
    foundation = read(ROOT / "ui2-clean/foundation.inline.js")
    hermes = read(ROOT / "ui2-clean/hermes.inline.js")
    assert (host.index(foundation) + len(foundation)
            < host.index("/*__JARVIS_COPY_START__*/")
            < host.index(generated) < host.index(hermes)), \
        "copy 片段须在 foundation 后、hermes 前"
    pkg = read(ROOT / "frontend/package.json")
    assert "node scripts/inject-copy.mjs" in pkg


def test_host_migrated_literals_not_back():
    entries = _copy_entries()
    author = _host_author()
    assert author.count("const JCOPY=JarvisClean.copy;") >= 1
    for key in HOST_MIGRATED_KEYS:
        assert key in entries, key
        assert entries[key] not in author, \
            f"COPY.{key} 字面量在宿主作者区回潮（应 JCOPY.{key}）"
        assert f"JCOPY.{key}" in author, f"宿主无 JCOPY.{key} 引用"


def test_copy_no_zero_reference():
    entries = _copy_entries()
    assert entries, "COPY 解析为空"
    assert "vault" not in entries
    sources = [p for p in WB.glob("*.tsx")] + [
        p for p in WB.glob("*.ts") if p.name != "copy.ts"]
    blob = "\n".join(read(p) for p in sources)
    author = _host_author()
    for key in entries:
        # 岛内 COPY.<key> 或宿主作者区 JCOPY.<key> 任一引用即非死常量
        assert f"COPY.{key}" in blob or f"JCOPY.{key}" in author, \
            f"COPY.{key} 零引用"


def test_migrated_literals_not_back_in_islands():
    # 已迁长句以精确整句字面量（引号/JSX 文本）在岛内再现即红；
    # 更长句子里包含该短语（如「…入口暂未接通」）是另一整句，不误报。
    entries = _copy_entries()
    bad = []
    for path in sorted(WB.glob("*.tsx")):
        src = read(path)
        for key, value in entries.items():
            if (path.name, key) in MIGRATED_ALLOWLIST:
                continue
            if re.search(r'["`>]' + re.escape(value) + r'["`<]', src):
                bad.append(f"{path.name}: COPY.{key} 字面量回潮")
    assert not bad, bad


def test_status_tables_by_domain_not_self_made():
    expect = {
        "task-island.tsx": ("TASK_STATUS_LABEL",),
        "terminal-island.tsx": ("TERMINAL_STATUS_LABEL",),
        "xterm-terminal.tsx": ("TERMINAL_STATUS_LABEL",),
        "computer-island.tsx": ("COMPUTER_STATE_LABEL",
                                "COMPUTER_OUTCOME_LABEL"),
    }
    for name, tables in expect.items():
        src = read(WB / name)
        assert 'from "./copy"' in src, name
        for table in tables:
            assert table in src, (name, table)
        # 自备状态表不回潮
        assert not re.search(
            r"const (STATUS_LABEL|STATE_LABEL|OUTCOME_LABEL)\b", src), name
    task = read(WB / "task-island.tsx")
    assert "Object.entries(TASK_STATUS_LABEL)" in task
