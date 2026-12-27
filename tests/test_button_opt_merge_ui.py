"""按键优化分片 B 合并守卫（2026-12-20，基线 e4842a22）。

钉死合并对应关系防回潮：
- 聊天顶栏只留「员工资料 + 更多」，分屏对比/打印收进更多菜单，
  能力保留（jcSplitPrint 双动作 + 右键菜单同动作仍在）；
- 右区接管/交还唯一入口在电脑岛，botconsole 不再重复渲染接管槽，
  act 处理保留供自动化调用；
- 改名区分：暂停员工≠暂停桌面、文件与成果；保险库唯一入口直达内页、
  九宫格 title 与 aria 一致；
- 命令面板统一入口：动作（创建 Bot/派任务）+ 工作页签直达
  （JarvisWork.openTab）+ 页面（连接模型/连接应用/技能/工具）；
- 冲突28 菜单四项与用量只在设置不回退；双入口 md5 一致。
"""
from __future__ import annotations

import hashlib
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
AUTHOR = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
# 作者源 = 剥 islands 注入块（bundle 内文案不算宿主入口）
HOST = AUTHOR.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
    AUTHOR.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
COMPUTER = (ROOT / "frontend" / "src" / "workbench"
            / "computer-island.tsx").read_text(encoding="utf-8")
MENUS = (ROOT / "frontend" / "src" / "workbench"
         / "menus-island.tsx").read_text(encoding="utf-8")
ORG = (ROOT / "frontend" / "src" / "workbench"
       / "nav-island.tsx").read_text(encoding="utf-8")  # ci22 b76 NAV
MOBILE = (ROOT / "frontend" / "src" / "workbench"
          / "mobile-island.tsx").read_text(encoding="utf-8")
# ci-i: command palette modularized to lazy global-search asset.
PALETTE = (ROOT / "ui2-clean" / "assets"
           / "global-search.js").read_text(encoding="utf-8")
HOST_ALL = HOST + PALETTE


def test_chat_top_merged_into_more_menu():
    # ci-i 2026-12-21定版: top-right three keys direct
    # （员工资料/分屏对比/打印）, never folded into a 更多 menu
    # (workbench_gate REQUIRED/FORBIDDEN). The old button-opt
    # merge-into-more shape is superseded and must not return.
    assert 'b.textContent="员工资料"' in HOST
    assert 'bc.textContent="分屏对比"' in HOST
    assert 'bp.textContent="打印"' in HOST
    assert '"更多 ▾"' not in HOST and "jcChatMoreMenu" not in HOST
    # 能力保留：split-print bridge + right-click menu + deep links
    assert "jcSplitPrint" in HOST
    assert 'onAction("compare")' in MENUS and 'onAction("print")' in MENUS
    assert 'q.get("compare")' in HOST and 'q.get("print")' in HOST


def test_takeover_single_entry_in_computer_island():
    bc = HOST.split('id="botconsole-g1-js"', 1)[1].split("</script>", 1)[0]
    # botconsole 不再渲染重复接管槽
    assert '"Hughes 接管","takeover"' not in bc
    assert '"释放接管","release"' not in bc
    # 唯一入口在电脑岛（接管/交还派工），同 adapter 动作
    assert 'bridge.onAction("takeover")' in COMPUTER
    assert 'bridge.onAction("release")' in COMPUTER
    assert "交还派工" in COMPUTER
    # 删入口≠删能力：botconsole act 处理与宿主 compAction 均保留
    assert 'else if(kind==="takeover")' in bc
    assert 'else if(kind==="release")' in bc
    assert 'A.opsTakeover(id)' in HOST and 'A.opsRelease(id)' in HOST
    # 接管中提示指向唯一交还入口
    assert "交还入口在上方电脑区「交还派工」" in bc


def test_renames_disambiguate():
    # ci-i: pause/resume labels render in the islands bundle;
    # right-zone refresh is the short定版 label.
    assert 'e.paused?"恢复员工":"暂停员工"' in AUTHOR
    assert "暂停桌面" in COMPUTER  # 与暂停员工区分
    assert '"刷新"' in HOST and "刷新任务与成果" not in HOST
    assert '["files","文件与成果"]' in HOST
    # W1 保险库整合：命令面板只留一条直达内页，保险库设置已删
    assert '["保险库","vault","查看 / 申请使用 / 锁定 / 新增 / 掩码导出"]' in HOST_ALL
    assert "保险库设置" not in HOST_ALL and "保险库条目\",\"vault" not in HOST_ALL
    assert "后端保险库" not in HOST and "ownQuick" not in HOST
    assert 'id="appsGridBtn" aria-label="连接应用、技能、工具与聊天渠道" ' \
           'title="连接应用、技能、工具与聊天渠道"' in HOST


def test_command_palette_unified_entries():
    assert '["创建员工","打开创建表单"' in PALETTE
    assert '["派任务","给当前员工派任务"' in PALETTE
    assert "JarvisWork.openTab(p[1])" in PALETTE
    assert 'api.openTab=function(tab)' in HOST
    for tab in ('"tasks"', '"calendar"', '"routines"', '"memory"', '"files"'):
        assert tab in HOST.split("api.openTab=function(tab)", 1)[1][:160]
    for page in ('["连接模型","models",""]', '["连接应用","apps",""]',
                 '["技能","skills",""]', '["工具","tools",""]',
                 '["组织架构","org",""]'):
        assert page in PALETTE, page
    assert '"动作":0' in PALETTE and '"工作":4' in PALETTE


def test_menu_four_and_usage_in_settings_only():
    for src in (ORG, MOBILE):
        for label in ("工作", "组织架构", "连接模型", "设置"):
            assert label in src
        assert "用量预算" not in src
    # 用量只在设置组（命令面板用量直达设置组，不建一级页）
    assert '["用量","usage","设置"]' in PALETTE
    assert 'id="view-usage"' not in HOST


def test_dual_entry_md5_identical():
    other = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert hashlib.md5(AUTHOR.encode()).hexdigest() == \
        hashlib.md5(other).hexdigest()


def test_settings_secondary_dedupe_chips_and_palette_missing():
    settings = (ROOT / "frontend" / "src" / "workbench"
                / "settings-island.tsx").read_text(encoding="utf-8")
    for label in ('bridge.onGroup("bot")}>员工设置</button>',
                  'bridge.onGo("models")}>连接模型</button>',
                  'bridge.onGo("work")}>',
                  'bridge.onGo("apps")}>连接应用</button>',
                  'bridge.onSimple("devices")}>设备管理</button>',
                  'bridge.onGo("vault")}>打开保险库</button>',
                  "搜索"):  # ci22 short label
        assert label in settings, label
    chunk = (ROOT / "ui2-clean" / "assets"
             / "secondary-islands.js").read_text(encoding="utf-8")
    assert "员工设置" in chunk and "全局搜索" in chunk
    for entry in ('["成果中心","成果列表与下载"', '["审批聚合","待批准事项"',
                  '["复制任务深链","复制当前工作页链接"',
                  '["用量下钻","单次调用用量"',
                  '["连接健康全检","逐个检查已连接应用"'):
        assert entry in PALETTE, entry


def test_ceo_unique_and_org_form_landing():
    root = pathlib.Path(__file__).resolve().parents[1]
    create = (root / "frontend/src/workbench/create-island.tsx").read_text(encoding="utf-8")
    assert 'first ? "贾维斯"' in create and "CEO 已有" in create
    assert 'adv.identity === "member" &&' in create  # dept only for members
    iface = (root / "frontend/src/workbench/iface-i-actions.tsx").read_text(encoding="utf-8")
    assert "公司 ID" not in iface and '"label": "选择空间", "type": "space"' in iface
    index = (root / "ui2-clean/index.html").read_text(encoding="utf-8", errors="ignore")
    assert "details.jc-adv label{display:grid" in index
