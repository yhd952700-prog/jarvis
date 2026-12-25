"""弹窗系统美化守卫（台账弹窗行 55/58/60-71/74/80/84/86，
2026-12-24）。

形态锁：弹窗居中不再贴顶；取消/主按钮等宽等高对称；
确认删除/撤销危险色；手机按钮同排堆叠统一；弹窗打开时
toast 移底部不盖标题；标题留关闭键位防截断。
依赖锁：i18next 26.3.4 精确钉版、DOMPurify overrides 3.5.0。
真实逻辑/审批/危险确认不变。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
APPS = (WB / "apps-island.tsx").read_text(encoding="utf-8")
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]
PKG = json.loads((ROOT / "frontend/package.json").read_text(
    encoding="utf-8"))


def last_rule(sel):
    ms = list(re.finditer(re.escape(sel) + r"\{([^}]*)\}", CSS))
    assert ms, sel
    return ms[-1].group(1)


def test_dialog_centered_not_top():
    scrim = last_rule(".scrim")
    assert "align-items:center" in scrim
    assert "justify-items:center" in scrim
    assert "margin:auto" in last_rule(".scrim .modal")


def test_foot_buttons_equal_width_height():
    both = last_rule(".modal-foot .btn-g,.modal-foot .btn-p")
    assert "flex:1 1 50%" in both and "min-height:var(--ctl-modal)" in both
    assert ".ic-acts .btn-g,.ic-acts .btn-p{flex:1 1 50%" in CSS
    # 取消是描边键不是裸文字
    assert ".modal-foot .btn-g{border:1px solid " \
        "var(--border-strong)" in CSS


def test_delete_revoke_danger_color():
    assert 'className="btn-p ic-danger"' in SKILLS
    assert "确认删除" in SKILLS
    assert 'className="btn-p ic-danger"' in APPS
    assert "确认撤销" in APPS
    # 通用确认/行内确认危险路径保留
    assert 'danger ? " ic-danger"' in MODAL
    danger = last_rule(
        ".modal-foot .btn-p.ic-danger,.ic-acts .btn-p.ic-danger")
    assert "background:var(--danger-bright)" in danger


def test_mobile_stacking_uniform_and_toast_avoids_title():
    assert "@media (max-width:640px){.modal-foot,.ic-acts" \
        "{flex-direction:row}" in CSS
    toast = last_rule("body:has(.scrim.on) .toast")
    assert "bottom:18px" in toast and "top:auto" in toast


def test_title_not_truncated_by_close():
    h3 = last_rule(".modal h3")
    assert "padding-right:calc(var(--ctl) + var(--sp-3))" in h3
    assert "overflow-wrap:anywhere" in h3


def test_dependency_versions_pinned():
    assert PKG["dependencies"]["i18next"] == "26.3.4"
    assert PKG["overrides"]["dompurify"] == "3.5.0"
