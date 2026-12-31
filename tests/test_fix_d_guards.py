"""Fix batch D guards (34-item 1,3,5,6,7,9,10, 2026-12-26).

1: desktop bottom-bar labels inside the bar, icon-then-label
   same order all three keys.
3: one connect warning: connect pill is a compact button,
   owner-summary offline line no longer repeats it.
5: roster empty state carries no org chain card (org page
   keeps the chain once).
6: boot scene plain words, no backend tech text.
7: menu popup sized to content (top auto + max-content).
9: space popup before any CEO: build-space disabled with
   the order explained.
10: notify empty state says what will appear there.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
ISLANDS = (ROOT / "frontend/src/workbench/islands.tsx").read_text(
    encoding="utf-8")
NOTIFY = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(
    encoding="utf-8")
MODAL = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
BOOT = (ROOT / "frontend/src/workbench/boot-v5.js").read_text(
    encoding="utf-8")


def test_1_bottom_labels_inside_bar_same_order():
    # all three foot keys share one height with room for
    # icon + label; menu mascot no longer squished at 40px
    assert ".side-foot .side-brand,.side-foot .jc-bell," \
        ".side-foot .apps-grid{height:52px" in HTML
    assert ".side-foot .side-brand img{width:24px;height:24px" in HTML
    # apps key icon before label like menu/notify
    apps = HTML.split('id="appsGridBtn"', 1)[1].split("</button>", 1)[0]
    assert apps.index("<svg") < apps.index("foot-lb")


def test_3_one_connect_warning():
    # pill is compact, not a full-width banner
    assert "align-self:flex-start" in HTML.split(
        "jcModeBadge", 1)[1][:2000] or \
        "#jcModeBadge{align-self:flex-start" in HTML
    # owner summary offline repeat suppressed (connect pill
    # already says it); reading/failure states kept
    assert "offlineNumbersNotReal" in HTML
    seg = HTML.split("note===JCOPY.offlineNumbersNotReal", 1)[1][:200]
    assert "root.replaceChildren()" in seg


def test_5_no_roster_org_chain_card():
    assert "roster-empty-guide" not in ISLANDS
    assert "roster-empty-guide" not in HTML


def test_6_boot_plain_words():
    assert "后端暂不可达" not in BOOT
    assert "服务接口已响应" not in BOOT
    assert "正在打开工作台" in BOOT


def test_7_menu_popup_sized_to_content():
    assert "#menuPop{bottom:80px;left:16px;width:224px;" \
        "top:auto;height:max-content" in HTML


def test_9_space_order_after_ceo():
    assert "先创建 CEO，再建空间" in HTML
    assert "disabled" in MODAL.split("SpaceMenuSnap", 1)[1][:1500]


def test_10_notify_empty_next_step():
    assert "待审批、任务结果和提醒会出现在这里" in NOTIFY
    assert "有新通知时会出现在这里" not in NOTIFY
