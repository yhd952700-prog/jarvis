"""第五轮美化批26守卫：全窗口全按键横向统一续。

Hughes: 美化要所有窗口、所有按键一起美化，点进去不怪。
批23怪清单第5/13类可量部分本批收敛（形状不动）：
- Living3D/开机注入窗的圆角字面量异档 (999/20/18/14/13/10/3px)
  -> 全局圆角档 rd-pill/24/16/12/8，与主壳同档。
- 同窗字号字面量 (9/16/21px 等) -> fs 档；字重 600/750
  -> fw-med/fw-bold 档。
- 主壳已 token 化部分不回潮：无 border-radius/font-size/
  font-weight 数字字面量残留。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def test_no_radius_literals():
    assert not re.findall(r"border-radius:[0-9]+px", IDX)


def test_no_font_size_literals():
    assert not re.findall(r"font-size:[0-9]+px", IDX)


def test_no_font_weight_literals():
    assert not re.findall(r"font-weight:[0-9]+", IDX)


def test_living3d_uses_global_tiers():
    for marker in ("#jcLiving3D .jcL3Panel{position:absolute;top:14px;bottom:76px;width:248px;border:1px solid rgba(221,239,224,.13);border-radius:var(--rd-16)",
                   "#jcLiving3D .jcL3Eyebrow{font-size:var(--fs-10)",
                   "#jcLiving3D .jcL3Metric b{display:block;font-size:var(--fs-20)"):
        assert marker in IDX, marker


def test_dual_entry_in_sync():
    assert IDX == WB
