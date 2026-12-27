"""连接模型极简首屏守卫（beauty-audit P0 连接模型，2026-12-24）。

形态锁：API Key 三步卡置顶一屏（选供应商→粘 Key→获取模型/连接）、
订阅卡只留名+状态点且未接通说明只留一处、高级字段（显示名称/
归属空间/接口地址/协议）全折叠、孤儿键归位（其他订阅进订阅卡头、
获取可用模型与连接同行）、内部术语换人话。
真实能力不变：供应商可扩展、发现/添加/测试/默认/备用/员工绑定
桥接不动、Key 只进内存态、订阅未接通诚实标注。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSX = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]
PANEL = TSX[TSX.find("function ConnectPanel"):]


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_key_three_steps_first_one_screen():
    # API Key 卡在订阅卡之前，三步编号齐全
    assert PANEL.find("用 API Key 连接") < PANEL.find("订阅登录")
    for step in ("选供应商", "粘贴 API Key", "获取模型，点连接"):
        assert step in PANEL, step
    assert PANEL.count('className="stepk"') == 3
    # 获取可用模型与连接同行（孤儿键归位），连接是主动作
    actions = PANEL[PANEL.find("jc-connect-actions"):]
    actions = actions[:actions.find("</div>")]
    assert "获取可用模型" in actions and "jc-connect-go" in actions
    assert "添加供应商\"" not in PANEL
    go = rule(".jc-connect-go")
    assert "flex:1" in go and "min-height:var(--ctl-modal)" in go


def test_subscription_name_and_dot_only_one_note():
    # 卡面只留名+状态点，无重复小字
    assert "jc-sub-dot" in PANEL and "jc-sub-ico" not in PANEL
    assert "<small>" not in PANEL
    assert "官方授权 · 连接后端后可用" not in TSX
    # 未接通说明只留一处（jc-sub-note），无第二处 safenote 重复
    assert PANEL.count("jc-sub-note") == 1
    assert "原型模式未连接后端，订阅" not in TSX
    assert "未接通后端：订阅授权" not in TSX
    # 诚实标注仍在：灰点说明 + aria 状态 + 官方授权回本页
    assert "暂无官方订阅授权，先用 API Key" in PANEL  # ci16 b20 honest presets
    assert "官方授权 · 授权后自动回本页" in PANEL
    assert "subStatus(supported, note)" in PANEL
    dot = rule(".jc-sub-dot")
    assert "border-radius:50%" in dot
    assert "var(--green)" in rule(".jc-sub-dot.on")


def test_advanced_fields_folded_no_big_empty_box():
    assert "接口高级设置" not in TSX
    assert 'className="jc-adv"' not in PANEL
    adv = PANEL[PANEL.find("jc-connect-adv"):]
    adv = adv[:adv.find("</details>")]
    for field in ("显示名称（可选）", "归属空间（谁能用）",
                  "接口地址（可选，不懂就留空）", "接口协议"):
        assert field in adv, field
    assert "高级设置（一般不用改）" in PANEL
    # 首屏三步区不含高级字段
    steps = PANEL[:PANEL.find("jc-connect-adv")]
    assert "显示名称" not in steps and "接口地址" not in steps


def test_orphan_other_subscription_in_card_head():
    # fix-f: single subscription-login entry in head; other
    # subscriptions live inside the opened entry
    head = PANEL[PANEL.find("jc-sub-head"):PANEL.find("jc-sub-note")]
    assert "进入订阅登录" in head and "jc-sub-other" in head
    assert PANEL.find("其他订阅") > PANEL.find("sub-grid")
    assert PANEL.count("其他订阅") == 1


def test_plain_language_terms():
    # 首屏+供应商卡人话；高级目录区（ModelExtra）原词保留不在此锁
    head = TSX[:TSX.find("function ModelExtraCard")] + PANEL
    for term in ("供应商类型", "模型编号", "Token 地址（Token URL）",
                 "Scopes（空格分隔）", "OIDC Issuer", "能力全部开放"):
        assert term not in head, term
    for term in ("令牌地址", "授权范围（Scopes，空格分隔）",
                 "改归属空间（谁能用，不动 Key）"):
        assert term in TSX, term
    # 宿主 toast 同步人话，无幽灵步骤/裸字段
    for term in ("discovery_supported: false", "先在第一步填",
                 "第二步手动填写", "未真实连接、未保存任何凭证"):
        assert term not in INDEX, term
    assert "先在第 2 步粘贴 API Key" in INDEX


def test_real_capabilities_kept():
    # 桥接全保留：发现/添加/测试/默认/备用/绑定/订阅
    for hook in ("bridge.onDiscoverKey", "bridge.onAddProvider",
                 "bridge.onTest", "bridge.onSetGlobal",
                 "bridge.onSetFallback", "bridge.onSubConnect",
                 "bridge.onCustomSub", "bridge.onModelExtra",
                 "bridge.onSaveOwnership", "transitionConnect"):
        assert hook in TSX, hook
    # Key 只进内存态：密码框、无前端存储
    assert 'type="password"' in TSX
    assert "localStorage" not in TSX and "sessionStorage" not in TSX
    # 员工默认/备用/任务绑定高级区仍在
    assert "员工模型绑定与自动选模型" in TSX
    assert "设为默认" in TSX and "设为备用" in TSX


def test_i18n_and_built_chunk_registered():
    en = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                    .read_text(encoding="utf-8"))
    for key in ("用 API Key 连接", "选供应商", "获取模型，点连接",
                "高级设置（一般不用改）",
                "还没连接后端，订阅登录暂时不能用。"):
        assert key in en, key
    chunk = (ROOT / "ui2-clean/assets/secondary-islands.js").read_text(
        encoding="utf-8")
    assert "用 API Key 连接" in chunk
    assert "jc-sub-dot" in chunk
