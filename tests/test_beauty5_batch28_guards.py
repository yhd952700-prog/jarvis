"""第五轮美化批28守卫：全窗口全按键横向统一续。

Hughes: 美化要所有窗口、所有按键一起美化，点进去不怪。
批23怪清单第5/12/13类可量部分本批收敛（形状不动）：
- line-height 字面量异档 (1/1.4/1.5/1.6/1.7) -> lh 档
  (1->lh-flat 新档, 1.4->lh-snug, 1.5->lh-normal,
  1.6/1.7->lh-relaxed 近档合并；0 图片容器保留)。
- gap 字面量 (6/8/10/12/14px) -> sp 档（半档向下近档）。
- padding 字面量 px -> sp 档（半档向下近档，0 保留）。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def _vals(prop):
    return re.findall(r"(?<![A-Za-z-])" + prop + r":([^;}\"]+)", IDX)


def test_no_line_height_literals():
    bad = [v for v in _vals("line-height")
           if v.strip() not in ("0",) and "var(" not in v
           and re.fullmatch(r"[0-9.]+", v.strip())]
    assert not bad, bad


def test_no_gap_literals():
    bad = [v for v in _vals("gap")
           if v.strip() not in ("0",) and "var(" not in v
           and re.fullmatch(r"[0-9]+px", v.strip())]
    assert not bad, bad


def test_no_padding_literals():
    bad = []
    for v in _vals("padding"):
        toks = v.strip().split()
        if toks and all(re.fullmatch(r"0|[0-9]+px", t) for t in toks) \
                and any(t != "0" for t in toks):
            bad.append(v)
    assert not bad, bad


def test_tiers_defined_and_used():
    assert "--lh-flat:1;" in IDX
    for use in ("line-height:var(--lh-flat)",
                "line-height:var(--lh-relaxed)",
                "gap:var(--sp-2)", "padding:var(--sp-6)"):
        assert use in IDX, use


def test_dual_entry_in_sync():
    assert IDX == WB
