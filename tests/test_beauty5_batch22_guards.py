"""第五轮美化批22守卫：对称数字 + 跟随系统主题。

Hughes 指工作台不够对称。实测（1440x900，批21固定名）：
左区内容内缩 8/12/16 三档、右区 16；任务/成果卡 bc-sec 横向
padding 0 文字贴边（jc-comp 16）；输入框 comp-in 左 padding 12
右 8、gap 4（顶行 gap 8）；右上 comp-toggle top/right 14
（其余顶行 top 16）；左底栏通知键高 57（菜单/应用 44）。
本批统一：左栏内缩 16、bc-sec 横向 16、comp-in 两侧 8 gap 8、
comp-toggle 16/16、通知键 44。形状不动（区宽/入口不变）。

跟随系统主题（Hughes 2026-12-26 批准）：主题选项加 system，
boot 脚本/host 快照/onPref/matchMedia 监听四面同口径。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")
SET = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                .read_text(encoding="utf-8"))


def _rule(css, sel):
    return re.findall(re.escape(sel) + r"\{([^}]*)\}", css)


def test_left_column_inset_unified_16():
    assert any("padding:var(--sp-1) var(--sp-4)" in r
               for r in _rule(IDX, ".roster"))
    assert "#jcModeBadge{margin:0 var(--sp-4);align-self:flex-start}" in IDX
    for r in _rule(IDX, ".owner-summary"):
        assert "var(--sp-2) var(--sp-1)" not in r
        assert "var(--sp-3) var(--sp-2)" not in r
    assert any("padding:0 var(--sp-4)" in r
               for r in _rule(IDX, ".side-foot"))


def test_comp_cards_and_composer_symmetric():
    assert any("padding:var(--sp-3) var(--sp-4)" in r
               for r in _rule(IDX, ".bc-sec"))
    assert not any(re.search(r"padding:var\(--sp-3\) 0[;}]", r)
                   for r in _rule(IDX, ".bc-sec"))
    comp_in = [r for r in _rule(IDX, ".comp-in") if "max-width" in r]
    assert comp_in and "gap:var(--sp-2)" in comp_in[0]
    assert "padding:var(--sp-2) var(--sp-2) var(--sp-2) var(--sp-2)" \
        in comp_in[0]
    phone = [r for r in _rule(IDX, ".phone .comp-in")]
    assert phone and "gap:var(--sp-2)" in phone[0]
    # beauty6批3: phone composer 与桌面同形, padding sp-1->sp-2 对称
    assert "padding:var(--sp-2) var(--sp-2) var(--sp-2) var(--sp-2)" \
        in phone[0]


def test_top_toggle_and_foot_bell_aligned():
    # beauty6批6(Hughes截图:打印键被fixed toggle遮): toggle 入
    # header 流 static pill ctl44, 不再 fixed 覆盖 (b6守卫同口径)
    tog = [r for r in _rule(IDX, ".comp-toggle")
           if "position:static" in r]
    assert tog and "height:var(--ctl)" in tog[0]
    assert "border-radius:var(--rd-pill)" in tog[0]
    assert "position:fixed;right:var(--sp-4);top:var(--sp-4)" not in IDX
    bell = _rule(IDX, "#notifyBellDesk")
    assert any("height:var(--ctl)" in r for r in bell)


def test_follow_system_theme_all_surfaces():
    assert '<option value="system">跟随系统</option>' in SET
    assert "跟随系统" in SET.split('label: "通用"')[1].split("\n")[0]
    # boot: system + prefers-color-scheme dark -> dark, no flash
    assert '_t==="system"' in IDX
    assert "prefers-color-scheme: dark" in IDX.split("</script>")[1]
    # host snapshot keeps system, onPref applies + listens
    assert '"system"' in HOST and "prefers-color-scheme: dark" in HOST
    assert "addEventListener" in HOST
    assert "已跟随系统外观" in HOST
    # en mirrors, no Chinese residue
    for zh in ("跟随系统", "已跟随系统外观"):
        assert zh in EN and not re.search(r"[一-鿿]", EN[zh])
    kw = [k for k in EN if "跟随系统" in k and "主题" in k]
    assert kw and not re.search(r"[一-鿿]", EN[kw[0]])
