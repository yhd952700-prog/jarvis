"""beauty6-b72 guards: button rename 32 groups sitewide, zh+en sync.

Hughes nodded 2026-12-27 06:16 PST on the button-name comparison
("可以"). 30 groups rename exactly as compared; 2 groups
(裁定/记住) were marked 待Hughes定 in the comparison itself and
stay pending his call, honestly not claimed. Position/layout/
shape/navigation unchanged. Queued after: position/spacing
(nodded 06:16), layout/shape/navigation comparisons await nod.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
SRC = ROOT / "frontend/src/workbench"
EN = SRC / "locales/en.json"

# old button label -> new label (30 groups, comparison wording)
RENAMES = {
    "执行删除": "删除", "执行搜索": "搜索", "查看详情": "详情",
    "关闭详情": "收起", "归档员工": "归档", "删除员工": "删除",
    "导出此会话": "导出", "导出全部会话": "导出全部",
    "导出 CSV": "导出表格", "打印 / 导出 PDF": "打印",
    "导出掩码备份": "导出备份", "画面流真帧": "看画面",
    "看桌面画面": "桌面", "看浏览器画面": "浏览器",
    "跟随尾部": "跟随最新", "登记并出草稿": "生成草稿",
    "建空间并指派": "建空间", "材料已补齐，继续": "继续",
    "改向发送": "转派发送", "请示负责人": "问负责人",
    "技能库分类与用量": "技能分类", "审计记录": "操作记录",
    "订阅这台设备": "订阅通知", "设置 PIN": "设置密码",
    "连Notion": "连接 Notion", "连 Slack": "连接 Slack",
    "连 WordPress": "连接 WordPress", "去连接模型": "连接模型",
    "随机一款": "换一个", "随机名字": "换个名字",
    "重试读取": "重试", "测强度": "测一测", "校验": "检查",
    "清除显示": "清屏", "＋ 添加节点": "＋ 添加",
    "＋ 添加条目": "＋ 添加", "← 全部会话": "← 返回",
    "知道了": "好",
}


def _src_text():
    return "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in sorted(SRC.glob("*.tsx")))


def test_old_button_labels_gone_from_source():
    src = _src_text()
    for old in RENAMES:
        # button-label contexts only: >old< / "old" / old</button>
        assert f">{old}<" not in src, old
        assert f'"{old}"' not in src, old
        assert f">{old}</button>" not in src, old


def test_new_labels_present_and_en_synced():
    src = _src_text()
    en = json.loads(EN.read_text(encoding="utf-8"))
    for new in set(RENAMES.values()):
        assert new in src, new
        assert new in en and en[new].strip(), new


def test_host_carries_renames_and_marker():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b72" in host
    for old in ("执行搜索", "画面流真帧", "跟随尾部", "登记并出草稿",
                "订阅这台设备", "随机一款", "清除显示", "← 全部会话"):
        assert old not in host, old


def test_work_page_sample_and_back_ghost():
    host = HOST.read_text(encoding="utf-8")
    css = host.split("beauty6-b72", 1)[1].split("</style>", 1)[0]
    # back: small ghost key, breadcrumb never covered, Esc kept
    assert ".jc-crumb-back{min-height:32px" in css
    assert "background:transparent" in css
    assert 'btn.textContent="← 返回"' in host
    assert "返回上一级" not in host.split("jc-crumb-back")[1][:200]
    assert 'e.key!=="Escape"' in host
    # work sample: lighter bg, soft selected capsule, dropdown capped,
    # empty state centred, approval card unified, hierarchy
    assert "#view-work" in css and "color-mix" in css
    assert 'aria-pressed="true"' in css
    assert "max-width:220px" in css
    assert ".empty-state" in css and "max-width:560px" in css
    assert ".jc-appr .appr-row" in css
    src = (SRC / "task-island.tsx").read_text(encoding="utf-8")
    assert "还没有员工" in src and "＋ 创建员工" in src
    assert "onCreateEmployee" in src
    assert "onCreateEmployee:function(){openCreate()}" in host


def test_taste_spec_exists():
    spec = (ROOT / "docs/HUGHES-TASTE-SPEC-20261227.md").read_text(
        encoding="utf-8")
    for k in ("清爽浅色", "配角小", "层次", "吉祥物家族", "三区",
              "名字说人话", "去向不迷路", "每批自检"):
        assert k in spec, k


def test_notify_and_apps_taste():
    host = HOST.read_text(encoding="utf-8")
    css = host.split("beauty6-b72", 1)[1].split("</style>", 1)[0]
    assert ".jc-npanel .hd button{min-width:32px" in css
    assert "background:transparent" in css
    assert ".jc-apps-pills" in css and "flex-wrap:nowrap" in css
    assert "#appsWrap .app-card" in css
