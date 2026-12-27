"""工作页美化守卫（beauty-audit P1 工作/聊天内页，2026-12-24）。

形态锁：中央空态有结构（建议面板+任务/会话/成果真入口）、
会话/搜索/导出/共享话题药丸键、右栏任务/成果两卡（全部任务
入口并入任务卡头、无窄孤儿键、无折叠条）、(stopped) 英文残留
与「演示」内部词不外露、任务行可点进详情、派任务空输入明确
校验。真实能力不变：任务/搜索/导出/交付逻辑与桥接不动，
定版右区六键短标签不动。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
ISLANDS = (WB / "islands.tsx").read_text(encoding="utf-8")
SESSION = (WB / "session-island.tsx").read_text(encoding="utf-8")
ROOM = (WB / "room-island.tsx").read_text(encoding="utf-8")
COMPUTER = (WB / "computer-island.tsx").read_text(encoding="utf-8")
CARDS = (WB / "cards-island.tsx").read_text(encoding="utf-8")
FILES = (WB / "files-island.tsx").read_text(encoding="utf-8")
TASK = (WB / "task-island.tsx").read_text(encoding="utf-8")
FORM = (WB / "form-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
# 宿主源码行（内联 bundle 长行是构建产物，构建后才更新，不作源码断言）
HOST = "\n".join(l for l in INDEX.splitlines() if len(l) < 400)
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]
EN = json.loads((WB / "locales/en.json").read_text(encoding="utf-8"))


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_central_empty_state_structured_with_real_entries():
    assert 'className="work-empty"' in ISLANDS
    assert '{"想先做什么？"}' in ISLANDS  # ci23 dedup exact title
    # T5 去重：欢迎只留任务/成果入口，会话记录归聊天工具栏唯一入口
    for kind in ('"tasks"', '"results"'):
        assert "onWorkEntry?.(" + kind + ")" in ISLANDS
    assert 'onWorkEntry?.("sessions")' not in ISLANDS
    for label in ("查看全部任务", "成果文件"):
        assert label in ISLANDS
    # 宿主真路由：任务页/会话面板/文件与成果 tab，不假入口
    assert "onWorkEntry:k=>" in HOST
    assert "jcOpenSessions()" in HOST
    assert 'JarvisWork.openTab("files")' in HOST
    # 既有空态三步引导保留，不重复冲突
    assert "empty-steps" in ISLANDS and "创建第一位员工" in ISLANDS
    # ci17: 基础规则居中+rd-24 exact; rule()首匹配会命中更早的
    # .stream .work-empty margin override, 故锚定行首基础规则并双钉override
    base = re.search(r"(?m)^\.work-empty\{([^}]*)\}", CSS)
    assert base, ".work-empty base rule"
    assert "text-align:center" in base.group(1)
    assert "var(--rd-24)" in base.group(1)
    assert ".stream .work-empty{margin-top:clamp(var(--sp-4),16vh,calc(var(--sp-10)*4))}" in CSS


def test_session_tools_are_pill_buttons():
    assert SESSION.count('className="chip jc-tool-pill"') == 4
    for label in ("会话", "搜索消息", "导出", "共享话题"):
        assert ">" + label + "</button>" in SESSION
    # 宿主横条走 class，不再内联 style 裸排
    assert 'bar.className="on jc-chat-tools"' in HOST
    assert 'bar.style.cssText="gap:6px' not in HOST
    # 四键均为 chip jc-tool-pill：复合选择器（特异性更高）锁定
    # min-height var(--ctl)=44px，胜过基础 .jc-tool-pill 的
    # var(--sp-10)=40px，实际生效 44px（深层美化第六批 81）。
    assert ".chip.jc-tool-pill{min-height:var(--ctl)}" in CSS
    # 会话/共享话题面板内键同药丸规格，不裸文字
    inner = rule(".jc-sessions .row2 button,.jc-room .row2 button")
    assert "border-radius:var(--rd-pill)" in inner


def test_right_zone_two_cards_no_triple_repeat():
    # 宿主窄孤儿键已删；U1 全部任务原地展开这位员工的任务，不跳任务页
    assert 'el("button","bc-alltasks"' not in HOST
    assert 'bridge.onAct("bcAllTasks")' not in CARDS
    assert "展开这位员工的全部任务 ›" in CARDS
    # 任务卡常驻 section，不再空态折叠条
    assert 'className="bc-sec bc-fold" data-bc-zone="tasks"' not in CARDS
    assert 'data-bc-zone="tasks"' in CARDS
    # U1 右区任务空态按员工口径，旧全部任务跳转文案退役
    assert "这位员工还没有被指派任务。派一个任务后，这里只显示这位员工的任务。" in CARDS
    assert "还没有任务。派出的任务会显示在这里。" not in CARDS
    # beauty6 b6: task+results unconnected placeholder merged here,
    # files island returns null unconnected (no second empty card)
    assert 'text="任务和成果连接后端后显示在这里，不显示假任务、假成果。"' in CARDS
    assert 'text="任务连接后显示。"' not in CARDS
    assert "if (!snap.live) return null;" in FILES
    # 成果卡口径：任务/成果两卡，交付文件标题退役
    assert "<h4>成果</h4>" in FILES
    assert "<h4>交付文件</h4>" not in FILES
    assert 'data-bc-zone="results"' in FILES
    # 宿主 bridge 真处理任务详情（全部任务 U1 原地展开，无跳转）
    assert 'kind==="bcTaskDetail"' in HOST
    # 定版右区六键短标签不动
    for label in ('"暂停"', '"停止"', '"接管"', '"成果"', '"日志"', '"刷新"'):
        assert label in HOST


def test_no_stopped_or_demo_wording_in_work_scope():
    assert "（stopped）" not in COMPUTER
    assert ': "stopped"}' not in COMPUTER
    assert "还没有活跃会话，连接后显示真实画面" in COMPUTER
    assert "STATE_LABEL.stopped" in COMPUTER
    for src in (ROOM, SESSION, TASK):
        # 用户可见文案无演示词（源码注释里的内部说明不在此列）
        assert '"演示' not in src
        assert "演示本地" not in src
    assert "共享话题还没有连接后端" in ROOM
    # fix J 降噪：可见未连接后端清零，本机会话只说本机
    assert "本机会话" in SESSION
    assert "本机会话（未连接后端）" not in SESSION
    for gone in ("会话（演示）", "共享话题（演示）", "演示本地会话",
                 "本机演示数据里没有命中", "已导出演示会话"):
        assert gone not in HOST
    assert "会话（未连接后端）" in HOST
    assert "共享话题（未连接后端）" in HOST


def test_task_rows_clickable_to_detail():
    # 任务表标题可点进详情（live），带箭头暗示
    assert 'className="work-task-open"' in TASK
    assert "bridge.onDetail(row.original.id)" in TASK
    # 右栏任务行可点
    assert 'className="bc-task-open"' in CARDS
    assert 'bridge.onAct("bcTaskDetail", t.id)' in CARDS
    hover = rule(".work-task-open:hover")
    assert "var(--surface-hover)" in hover
    assert "cursor:pointer" in rule(".bc-task-open")


def test_dispatch_empty_input_feedback():
    # 统一 DispatchForm 空输入明确提示，不静默 return（2026-12-26 合一）
    assert 'setErr("先写任务内容，再点" + submitLabel + "。")' in FORM
    assert 'role="alert">{err}' in FORM
    assert "<DispatchForm" in TASK
    assert "if (!value || busy) return;" not in TASK


def test_new_strings_in_en_dict():
    for key in ("还没有活跃会话，连接后显示真实画面",
                "查看全部任务", "成果文件",
                "这位员工还没有被指派任务。全部任务（含未指派）点右上「全部任务」看。",
                "先写任务内容，再点派任务。"):
        assert key in EN and EN[key]
