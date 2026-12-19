"""sup-frontend 收尾回归（2026-12-17）。

1) vault corrupt_entry_ids 前端中文警告（主保险库卡/p35d 小卡/
   p35f 条目/掩码导出四处，后端已隔离明示，前端不得静默吞掉）。
2) ops 423/403 英文原始错误（ops_locked/not_owner）改中文友好
   提示：adapter errorText 按 code 映射，_zhErr 同步兜底。
3) bug-audit P2 低风险三项：Esc 关弹窗/抽屉、toast 避弹窗底钮
   （.modal-btns/.ic-acts）、电脑抽屉关闭入口（手机/窄屏显示，
   宽屏桌面隐藏）。
桌面/手机同一渲染源，静态契约在此锁，真机尺寸见 Playwright 截图。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_vault_corrupt_ids_rendered_chinese_warning():
    # 清理版现行锚点（等强退役）：st.corrupt 单源，桌面/手机
    # vaultWrap/phVaultWrap 同一 render，不静默吞掉损坏条目。
    assert "corrupt:[]" in HTML
    assert ("st.corrupt=Array.isArray(d.corrupt_entry_ids)"
            "?d.corrupt_entry_ids:[];") in HTML
    # 第四批片B: 条目列表 island 化,损坏警告经结构化快照 corruptCount
    # 进 org-stage island 渲染,文案不变;单端渲染清另一端。
    assert "corruptCount:st.corrupt.length" in HTML
    isl = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
        encoding="utf-8")
    assert "条记录损坏" in isl
    assert "已隔离显示，不影响其他条目；原始数据未删除。" in isl
    assert 'isl.renderVault(_m?"phVaultWrap":"vaultWrap",snap)' in HTML
    assert 'isl.renderVault(_m?"vaultWrap":"phVaultWrap",null)' in HTML


def test_ops_423_english_error_mapped_to_chinese():
    assert "ZH_ERR_BY_CODE" in ADAPTER
    assert 'ops_locked: "操作台已锁定' in ADAPTER
    assert 'not_owner: "只有 Hughes（Owner）能用操作台' in ADAPTER
    assert "if (e.code && ZH_ERR_BY_CODE[e.code]) return ZH_ERR_BY_CODE[e.code];" in ADAPTER
    # index 侧 toastErr 路径同步按 code 兜底
    assert '_code==="ops_locked"' in HTML
    assert '_code==="not_owner"' in HTML
    # 英文原文不得硬编码进前端文案
    assert "The ops console is locked" not in HTML
    assert "The ops console is locked" not in ADAPTER
    assert "Only the owner can use the ops console" not in HTML


def test_esc_closes_modal_and_drawers():
    seg = HTML.split("bug审计P2: Esc")[1].split("bug审计P1")[0]
    assert 'e.key!=="Escape"' in seg
    assert "closeModal()" in seg
    assert 'getElementById("phComp")' in seg
    assert 'getElementById("compPanel")' in seg
    assert "comp-expanded" in seg
    assert "closeDrawer()" in seg


def test_toast_avoids_modal_buttons():
    # 清理版现行锚点（等强退役）：toast 单规则置顶部且 pointer-events
    # 穿透，结构上避开弹窗底部按钮区（.modal-foot sticky bottom），
    # 不再靠 toastPlace 动态避让，也无 bottom 基线+覆盖双规则。
    # F-03 去重后 toast 级联终态：bottom:92px 抬离弹窗按钮区 +
    # pointer-events 穿透（旧 top:18px/bottom:auto 落败声明已删）
    assert ".toast{top:auto;bottom:92px;" in HTML
    assert "pointer-events:none!important" in HTML
    assert ".modal-foot{position:sticky;bottom:0;" in HTML


def test_computer_drawer_has_close_entry():
    assert 'class="bc-comp-close"' in HTML
    assert 'aria-label="关闭电脑区"' in HTML
    # 宽屏桌面常驻右栏不显示，手机与窄屏抽屉显示
    assert ".bc-comp-close{display:none" in HTML
    assert "body.mobile .bc-comp-close{display:inline-flex}" in HTML
    assert ".bc-comp-close{display:inline-flex}}" in HTML
    # 关闭动作同时收手机抽屉/窄屏抽屉/展开态
    # F-05: 关闭钮改 data-act 委托 jcCloseComp，动作体同收三处
    btn = HTML.split('class="bc-comp-close"')[1][:400]
    assert 'data-act="jcCloseComp"' in btn
    act = HTML.split("function jcCloseComp()")[1][:400]
    assert "phComp" in act and "compPanel" in act and "comp-expanded" in act
