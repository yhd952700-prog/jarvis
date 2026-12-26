"""设置五页美化守卫（beauty-audit P1 设置五页，2026-12-24）。

形态锁：五组行式统一（左标题说明、右控件列定宽等宽，手机整行）、
通用首屏精华+高级折叠、日期示例用当天、时区人话、开关无重复
药丸、通知两键同式、原型词残留清理（诚实未连接保留）、员工/
例行/保险库命名收敛、权限收卡+始终先问为状态标签、用量空态
收敛+两卡等高居中、深层卡查看结构化详情（缺什么明说）、折叠
标题人话分组+整行可点右箭头、桌面版暖色按钮。真实设置/权限/
用量/保险库逻辑与后端调用不变，不假数据。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
SETTINGS = (WB / "settings-island.tsx").read_text(encoding="utf-8")
CARDS = (WB / "cards-island.tsx").read_text(encoding="utf-8")
USAGE = (WB / "model-usage-island.tsx").read_text(encoding="utf-8")
ORG = (WB / "org-stage-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
HOST = "\n".join(l for l in INDEX.splitlines() if len(l) < 400)
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]
HOST_SETTINGS = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")
EN = json.loads((WB / "locales/en.json").read_text(encoding="utf-8"))


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_row_form_unified_equal_controls():
    # 左标题说明 / 右控件列定宽，五组同式；旧 set-card 一行两端
    # 对齐压标题规则已删
    line = rule(".set-wrap .set-line")
    assert "display:grid" in line
    assert "grid-template-columns:minmax(0,1fr) minmax(220px,320px)" in line
    row = rule(".set-wrap .set-row")
    assert "grid-template-columns:minmax(0,1fr) minmax(220px,320px)" in row
    assert ".set-card .set-line>div{display:flex" not in CSS
    ctl = rule(".set-wrap .set-ctl>.set-btn,.set-wrap .set-ctl>.chip,"
               ".set-wrap .set-ctl>.set-sel,.set-wrap .set-ctl>input,"
               ".set-wrap .set-ctl>select,.set-wrap .set-ctl>.jf-select")
    assert "flex:1 1 0" in ctl and "min-height:var(--ctl)" in ctl
    # 表单网格等宽（保险库/例行多输入不再挤右列竖排）
    grid = rule(".set-wrap .set-ctl-grid")
    assert "grid-template-columns:1fr 1fr" in grid
    assert CARDS.count("set-ctl set-ctl-grid") == 0  # fix-b routine form deduped to work tab
    # 手机控件整行等宽
    assert ".set-wrap .set-line,.set-wrap .set-row{grid-template-columns:1fr" in CSS
    # 设置区居中对称
    wrap = rule(".set-wrap")
    assert "justify-content:center" in wrap and "margin:0 auto" in wrap


def test_general_first_screen_and_human_labels():
    # 日期示例用当天，不卡旧日期
    assert "2026-12-19" not in SETTINGS
    assert "const now = new Date()" in SETTINGS
    assert "{y}-{mo}-{da}（年-月-日）" in SETTINGS
    # 时区人话，值仍是 IANA 真值
    for label in ("蒂华纳（美西时间）", "上海（中国时间）", "香港时间",
                  "世界时（UTC）"):
        assert label in SETTINGS
    assert '"America/Tijuana", "蒂华纳（美西时间）"' in SETTINGS
    # 开关无已开启/已关闭重复药丸
    assert 'className={"set-state-badge" + (on ? " on" : "")}' not in SETTINGS
    assert "已开启，点按关闭" in SETTINGS  # aria 仍报状态
    # 通知行真设置（fix H item25）：每位员工单独开关，一键去员工设置，
    # 不再挂错位的搜索/通知中心键
    assert 'className="set-btn" onClick={() => bridge.onGroup("bot")}>员工设置</button>' in SETTINGS
    # 首屏精华：开机动画/吉祥物收高级折叠，外观只留五项
    assert 'id="advanced"' in SETTINGS and "<b>高级</b>" in SETTINGS
    assert SETTINGS.index('id="advanced"') > SETTINGS.index("通知与输入")
    assert SETTINGS.index("开机动画") > SETTINGS.index('id="advanced"')


def test_no_prototype_wording_honest_offline_kept():
    for src in (SETTINGS, HOST_SETTINGS):
        assert "原型模式" not in src
    assert "未接通 · 原型模式" not in HOST
    assert "还没连接后端" in SETTINGS
    assert "未连接后端" in HOST
    # 员工组提醒/例行未连接只说一遍（卡头一处，列表空态不再重复）
    assert CARDS.count("还没连接后端：提醒") == 1
    assert "暂无提醒，在上方写一句就能新建。" in CARDS


def test_naming_converged():
    # 员工（非 Bot）/ 例行（非例程）/ 保险库（非保险箱）
    for gone in ("导入 Bot", "导出 Bot", "新 Bot", "每位 Bot", "保险箱"):
        assert gone not in SETTINGS
    assert "例程" not in CARDS and "<b>提醒</b>" in CARDS
    assert '"bot","员工"' in HOST_SETTINGS
    # W1：设置面板申请使用动作删（内页条目行「申请使用」唯一面），面板改名主人隐私
    assert "申请使用保险库条目" not in SETTINGS
    assert 'title="主人隐私"' in SETTINGS and "主人隐私与保险库" not in SETTINGS
    assert "ownQuick" not in SETTINGS and "ownQuick" not in CARDS
    assert "后端保险库" not in HOST


def test_perm_card_and_state_label():
    assert '<div className="k">审批与权限</div>' in SETTINGS
    # 始终先问是状态标签，不是按键药丸
    assert '<span className="set-state-badge on">始终先问你</span>' in SETTINGS
    assert 'Tag t="恒先问"' not in SETTINGS
    # 内容收卡有结构说明行，下半不再纯空白靠 min-height 撑
    assert "例外名单里的事永远先经你批准" in SETTINGS
    assert "min-height:0" in rule(".set-wrap .card,.set-wrap .set-card")


def test_usage_empty_converged_equal_cards():
    # 五药丸+下一步退役，诚实空态保留不假数据
    assert "dim-row" not in USAGE and "next-steps" not in USAGE
    assert "暂无真实用量" in USAGE
    assert "按模型、员工、任务和日期显示真实消耗与费用" in USAGE
    # 两卡等高居中对称
    cards = rule(".set-wrap .usage-cards")
    assert "grid-template-columns:1fr 1fr" in cards
    assert "align-items:stretch" in cards
    assert "height:100%" in rule(".set-wrap .usage-cards .card")
    assert 'className="cards usage-cards"' in USAGE


def test_deep_cards_detail_and_fold_titles():
    # 查看结果结构化详情：标题+结果+缺什么（后端连接）明说
    assert 'className="p35-note"' in SETTINGS
    assert "现在缺的是后端连接，所以先不显示任何数字" in SETTINGS
    # 折叠标题人话分组，无顿号长串
    for title in ("例行与提醒", "能力与记忆", "连接与数据",
                  "系统类", "日常操作", "高级操作"):
        assert title in SETTINGS
    assert "连接 · 操作台 · 白名单" not in SETTINGS
    assert "可操作二 ·" not in SETTINGS
    # 折叠整行可点+右箭头（summary flex + chev 旋转）
    assert 'className="fold-chev"' in SETTINGS
    assert "justify-content:space-between" in rule(
        ".set-wrap .adv-fold>summary")
    assert "rotate(90deg)" in rule(".set-wrap .adv-fold[open] .fold-chev")
    # 下载桌面版暖色按钮，非蓝色裸链接
    assert 'className="set-btn set-btn-link"' in SETTINGS
    assert "text-decoration:none" in rule(".set-wrap .set-btn-link")


def test_new_strings_in_en_dict():
    for key in ("始终先问你", "例行与提醒", "能力与记忆", "连接与数据",
                "系统类", "日常操作", "高级操作", "高级",
                "蒂华纳（美西时间）", "提醒与例行", "新建例行",
                "主人隐私", "密码工具", "连接服务"):
        assert key in EN and EN[key]
