"""深层窗口美化第四批守卫（台账 46/47/48/49/50/51/52/53/54/60，
2026-12-24）。

目录模型/员工绑定危险键与空选项诚实说明、本地模型与用量账本
演示诚实卡、用量内联 style 清零归令牌、审批档位行式与未连接
标注、应用分区空态按筛选分文案与撤销危险色、技能/工具分区
标题规格与删除危险色、知识文件内联归类与危险键、日历员工
命名与 FullCalendar 键高、创建空间命名与选中态。live 原后端
调用不变，不删功能，不改定版三区四入口。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
CONNECT = (WB / "connect-island.tsx").read_text(encoding="utf-8")
USAGE = (WB / "model-usage-island.tsx").read_text(encoding="utf-8")
SETTINGS = (WB / "settings-island.tsx").read_text(encoding="utf-8")
APPS = (WB / "apps-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
CARDS = (WB / "cards-island.tsx").read_text(encoding="utf-8")
FILES = (WB / "files-island.tsx").read_text(encoding="utf-8")
CAL = (WB / "calendar-island.tsx").read_text(encoding="utf-8")
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_catalog_binding_and_local_honest():
    # 46 目录模型命名 + 吊销/删除危险色
    assert "目录模型（发现 / 新增 / 默认 / 测试 / 吊销）" in CONNECT
    assert "旧目录面" not in CONNECT
    assert 'btn("catalogRevoke", "吊销目录 Key", true)' in CONNECT
    assert 'btn("catalogDelete", "删除目录模型", true)' in CONNECT
    assert '"chip" + (danger ? " chip-danger" : "")' in CONNECT
    # 47 员工/模型空选项诚实说明 + 本地模型演示诚实卡
    assert "还没有员工可选：先创建员工" in CONNECT
    assert "还没有可选模型：先连接供应商并发现模型" in CONNECT
    assert 'title="本地模型与离线管理"' in CONNECT
    assert "连接后在这里显示本地模型状态。" in CONNECT
    assert "本地模型管理入口暂未接通。" in CONNECT
    assert "{COPY.unconnected}" in CONNECT
    assert 'className="card jc-honest"' in CONNECT
    assert ".jc-honest .chip{min-height:var(--ctl)" in CSS


def test_usage_tokens_and_ledger_honest():
    # 48 内联 style 清零（uPlot 令牌回退色除外，见设计令牌天花板）
    assert "style={{" not in USAGE
    assert 'className="usage-line"' in USAGE
    assert ".usage-line{display:flex" in CSS
    assert 'className="card usage-card-gap"' in USAGE
    assert 'className="usage-sr-only"' in USAGE
    # 硬预算移除危险色 + 账本演示诚实卡
    assert "chip chip-danger" in USAGE
    assert 'title="用量成本与账本"' in USAGE
    assert "还没连接后端：账本、评估与花费硬闸连接后在这里显示" in USAGE
    # 筛选选中态走 aria-pressed 既有规格
    assert 'aria-pressed={snap.days === v}' in USAGE
    assert '.chip[aria-pressed="true"]' in CSS


def test_approval_tier_row():
    # 49 与权限组同式：行标题审批档位、控件 ctl44、未连接标注
    assert '<Line t="审批档位"' in SETTINGS
    assert 'className="appr-tier-wrap"' in USAGE
    assert "未连接 · 只存本机" in USAGE
    assert ".appr-tier-wrap .set-sel{flex:1 1 0;min-width:0;" \
        "min-height:var(--ctl)}" in CSS
    assert 'aria-label="审批档位"' in USAGE


def test_apps_skills_tools_partitions():
    # 50 空态按筛选分文案 + 撤销危险色 + 异常中心标题规格
    assert "还没有已连接的应用" in APPS
    assert "没有需要处理的应用" in APPS
    assert "这个分类暂无应用" in APPS
    assert "还没连接后端：连接状态以连接后为准" in APPS
    assert 'className="chip chip-danger"' in APPS
    assert '<h3 className="jc-sec-h">异常中心</h3>' in APPS
    # 分区池真按筛选过滤（已连接/需要处理），不只换选中态
    assert 'st.filter==="connected"&&!rowSnap(a,list).connected' in INDEX
    assert 'lb!=="需要处理"&&lb!=="待授权"' in INDEX
    # 51/52 分区标题规格、原型/演示词清、删除危险色、面板诚实卡
    assert SKILLS.count('className="jc-sec-h"') >= 4
    assert "原型模式" not in SKILLS and "演示模式" not in SKILLS
    assert SKILLS.count("chip chip-danger") >= 3
    # ci-da: 标题文案已收进 COPY 注册表（单一权威），岛内走
    # COPY.externalPluginsMcp，注册表值仍须逐字为原标题。
    assert 'title={COPY.externalPluginsMcp}' in SKILLS
    assert '"externalPluginsMcp":"外部插件与 MCP 管理"' in INDEX
    assert 'title="技能库管理"' in SKILLS
    # ci19: 未连接诚实卡合并为一（插件/MCP/技能库同卡，不重复）
    assert SKILLS.count('className="card jc-honest"') == 1
    assert "还没连接后端：连接后在这里管理外部插件" in SKILLS
    assert ".jc-sec-h{font-size:var(--fs-17)" in CSS


def test_knowledge_files_calendar():
    # 53 cards 内联归类：仅剩动态状态色一处
    assert CARDS.count("style={{") == 1
    assert "style={{ color: snap.color }}" in CARDS
    assert "原型模式" not in CARDS
    assert '<NotConnectedState className="sub p35-note"' in CARDS  # beauty4批2未连接单源
    assert "连接后在这里管理个人与企业知识库，不显示假数据。" in CARDS
    assert CARDS.count("chip chip-danger") >= 5
    assert ".jc-inline-acts{display:flex" in CSS
    assert ".jc-file-chip{cursor:pointer;min-height:var(--ctl)" in CSS
    # files 回收站危险键
    assert FILES.count('className="bc-danger"') == 4
    assert ".bc-acts button.bc-danger{border-color:var(--red)" in CSS
    # 54 日历内联清零、员工命名、结构化空行、FC 键高
    assert "style={{" not in CAL
    assert "员工不进会" in CAL and "Bot 不进会" not in CAL
    assert "演示模式" not in CAL
    assert 'className="jc-empty-line"' in CAL
    assert ".jc-cal .fc-button{min-height:var(--ctl)}" in CSS
    assert CAL.count("chip chip-danger") == 2
    # 桌面+手机双容器同渲：懒加载 pending 按目标分槽，不丢桌面挂载
    loader = (WB / "secondary-loader.ts").read_text(encoding="utf-8")
    assert 'calendarPending.set(String(args[0] ?? ""), args)' in loader
    assert 'pending.set(name + "@" + target, [name, args])' in loader


def test_space_create():
    # 60 创建空间命名统一、员工命名、空成员诚实说明、选中态
    assert "<h3>创建空间</h3>" in MODAL
    assert "哪些员工在这个空间" in MODAL
    assert "哪些 Bot" not in MODAL
    assert "还没有员工，可先建空间，之后再加成员。" in MODAL
    assert "空间把员工、任务与记录分开" in MODAL
    assert ".sp-chip{min-height:var(--ctl)}" in CSS
    assert ".sp-chip.on{background:var(--surface-selected)" in CSS
    # 输入高归 44（既有末规则）
    assert "height:44px;min-height:var(--ctl)" in CSS
