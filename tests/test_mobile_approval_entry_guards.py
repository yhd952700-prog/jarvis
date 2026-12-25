"""手机审批真入口守卫（主人视角④，2026-12-24）。

三处小修的源码级守卫，与界面同轮更新（Hughes 2026-12-24 规矩）：
1. 开机动画跳过键触控高度 >= 44px（源码与构建资产双查）。
2. 聊天建议 chip「看待批准的事」点击直达待批审批列表，
   不发聊天消息（sendSuggestion 拦截在 sendCore 之前）。
3. 全局搜索「审批聚合」直达待批列表，不再开通知中心。
2/3 与主人汇总条②同源同一函数：JarvisClean.ownerSummary
.openApprovals（汇总条闭包 openAppr，GET /v1/approvals?status=pending
真列表、可批准/拒绝），不造第二审批路径。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
GLOBAL_SEARCH = ROOT / "ui2-clean" / "assets" / "global-search.js"
BOOT_SRC = (ROOT / "frontend" / "src" / "workbench"
            / "jarvis-mascot-family-boot-override.js")
BOOT_ASSET = (ROOT / "ui2-clean" / "assets"
              / "jarvis-mascot-family-boot-override.js")


def _skip_min_height(text):
    m = re.search(r"\.jm-skip\{[^}]*min-height:(\d+)px", text)
    assert m, ".jm-skip min-height 未找到"
    return int(m.group(1))


def test_boot_skip_touch_height_at_least_44():
    assert _skip_min_height(BOOT_SRC.read_text(encoding="utf-8")) >= 44
    # 构建资产（vite build:boot 产物）与源码同口径，不手改副本冒充。
    assert _skip_min_height(BOOT_ASSET.read_text(encoding="utf-8")) >= 44


def test_owner_summary_exposes_single_approval_entry():
    html = INDEX.read_text(encoding="utf-8")
    # 唯一审批直达函数 openAppr 经 register 暴露，chip/搜索/汇总条同源。
    assert "openApprovals:openAppr" in html
    assert html.count("function openAppr(anchor)") == 1
    # 真列表路径：与五数 pending_approvals 同查询。
    assert "listWorkflowApprovals" in html
    assert "/v1/approvals?status=pending" in html


def test_suggestion_chip_opens_approvals_not_send_message():
    html = INDEX.read_text(encoding="utf-8")
    assert '"看待批准的事"' in html  # chip 仍在（真入口优先于删除）
    m = re.search(r"function sendSuggestion\(t\)\{(.*?)\}sendCore\(t\)\}",
                  html, re.S)
    assert m, "sendSuggestion 拦截结构未找到"
    body = m.group(1)
    assert 't==="看待批准的事"' in body
    assert "JarvisClean.ownerSummary.openApprovals()" in body
    assert "return" in body  # 命中 chip 直接返回，绝不落到 sendCore


def test_global_search_approval_opens_pending_not_notify():
    js = GLOBAL_SEARCH.read_text(encoding="utf-8")
    line = next(ln for ln in js.splitlines() if '"审批聚合"' in ln)
    assert "JarvisClean.ownerSummary.openApprovals()" in line
    assert "notify.open" not in line


def test_synced_copies_match_source():
    # sync-workbench 双入口逐字节相等（运行时副本不漂移）。
    for rel in ("index.html", "assets/global-search.js",
                "assets/jarvis-mascot-family-boot-override.js"):
        src = (ROOT / "ui2-clean" / rel).read_bytes()
        dst = (ROOT / "ui2-workbench" / rel).read_bytes()
        assert src == dst, rel


def test_opening_click_not_closed_by_outside_click_handler():
    # chip/搜索打开面板的同一次点击冒泡到 document 时，
    # 「点面板外关闭」必须放行，否则面板开后即关（实拍发现）。
    html = INDEX.read_text(encoding="utf-8")
    assert 't.closest("button.suggest-chip")' in html
    assert 't.closest("#jcGs")' in html
