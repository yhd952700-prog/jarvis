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
    # index 侧按钮错误路径经 adapter errorText 按 code 映射中文
    # （旧 _zhErr/_code 兜底已退役，单通道不双写映射表）
    assert "JarvisAdapter.errorText(e)" in HTML
    assert "ZH_ERR_BY_CODE" not in HTML.split("ZH_ERR_BY_CODE = {")[0].split("function _btnErr")[-1]
    # 英文原文不得硬编码进前端文案
    assert "The ops console is locked" not in HTML
    assert "The ops console is locked" not in ADAPTER
    assert "Only the owner can use the ops console" not in HTML


def test_esc_closes_modal_and_drawers():
    seg = HTML.split('JarvisClean.on(document,"keydown",e=>{if(e.isComposing||e.repeat)return;')[1].split("function jcOpenModule")[0]  # ci45: comment markers stripped by ci43 gzip trim, anchor to handler code
    assert 'e.key!=="Escape"' in seg
    assert "closeModal()" in seg
    assert 'getElementById("phComp")' in seg
    assert 'getElementById("compPanel")' in seg
    assert "comp-expanded" in seg
    # 核销（fe23）：closeDrawer 已由菜单 island 化等强替代——Esc 同收
    # 桌面菜单与手机抽屉，旧函数名不再是行为锚点。
    assert "toggleMenu(false)" in seg
    assert "toggleMobileMenu(false)" in seg


def test_toast_avoids_modal_buttons():
    # 清理版现行锚点（等强退役）：toast 单规则置顶部且 pointer-events
    # 穿透，结构上避开弹窗底部按钮区（.modal-foot sticky bottom），
    # 不再靠 toastPlace 动态避让，也无 bottom 基线+覆盖双规则。
    # 定版终态：toast 置顶（top:18px/bottom:auto）结构上避开弹窗
    # 底部按钮区 + pointer-events 穿透，不靠动态避让。
    assert ".toast{position:fixed;left:50%;top:calc(var(--ctl-lg) + var(--sp-8));bottom:auto;" in HTML
    # 核销（fe23）：!important 已由级联层根治清零（fe9），穿透改由
    # .toast 基规则 pointer-events:none 承担，避让语义不变。
    toast_base = HTML.split(".toast{position:fixed;")[1].split("}")[0]
    assert "pointer-events:none" in toast_base
    assert ".modal-foot{position:sticky;bottom:0;" in HTML


def test_computer_drawer_has_close_entry():
    # 核销（fe23）：关闭钮已 island 化（computer-island className +
    # bridge.onClose），宿主 onClose 仍落 jcCloseComp 同收三处；
    # 旧静态 class=/data-act 字面不再是行为锚点。
    isl = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(
        encoding="utf-8"
    )
    assert isl.count('className="bc-comp-close"') == 2
    assert 'aria-label="关闭电脑区"' in isl
    assert "onClick={() => bridge.onClose()}" in isl
    assert "onClose:()=>jcCloseComp()" in HTML
    # 宽屏桌面常驻右栏不显示，手机与窄屏抽屉显示
    assert ".bc-comp-close{display:none" in HTML
    assert "body.mobile .bc-comp-close{display:inline-flex}" in HTML
    assert ".bc-comp-close{display:inline-flex}}" in HTML
    act = HTML.split("function jcCloseComp()")[1][:400]
    assert "phComp" in act and "compPanel" in act and "comp-expanded" in act
