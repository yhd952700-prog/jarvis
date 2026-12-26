"""第五轮美化批27守卫：全窗口全按键横向统一续。

Hughes: 美化要所有窗口、所有按键一起美化，点进去不怪。
批23怪清单第5/12/13类可量部分本批收敛（形状不动）：
- letter-spacing 字面量异档 (.04/.08/.1/.12/.14/.2/.22/.35/
  -.02em) -> ls 档（.1->.08, .22->.2 近档合并）。
- opacity 字面量异档 (.35/.4/.45/.55/.72/.75/.85/.9) ->
  op 档（.4->.45, .72->.75, .9->.85 近档合并；0/1 状态端点保留）。
- 注入窗 z-index 字面量 (2/4/6/8/8000/9000/9999) -> z 档，
  与主壳 z-base..z-toast 同表。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def test_no_letter_spacing_literals():
    vals = re.findall(r"(?<![A-Za-z-])letter-spacing:([0-9.\-][^;}\"]*)", IDX)
    bad = [v for v in vals if v.strip() not in ("0",) and "var(" not in v]
    assert not bad, bad


def test_no_opacity_literals():
    vals = re.findall(r"(?<![A-Za-z])opacity:([0-9.][^;}\"]*)", IDX)
    bad = [v for v in vals
           if v.strip().removesuffix("!important") not in ("0", "1")
           and "var(" not in v]
    assert not bad, bad


def test_no_z_index_literals():
    vals = re.findall(r"(?<![A-Za-z-])z-index:([0-9][^;}\"]*)", IDX)
    bad = [v for v in vals if "var(" not in v]
    assert not bad, bad


def test_tiers_defined_and_used():
    for tok in ("--ls-tight:-.02em", "--ls-fold:.04em", "--ls-label:.08em",
                "--ls-sec:.12em", "--ls-brand:.14em", "--ls-wide:.2em",
                "--ls-logo:.35em", "--op-faint:.45", "--op-disabled:.55",
                "--op-dim:.75", "--op-soft:.85", "--op-shadow:.35",
                "--z-boot:9999", "--z-living:9000", "--z-living-btn:8000"):
        assert tok in IDX, tok
    for use in ("letter-spacing:var(--ls-brand)",
                "opacity:var(--op-disabled)",
                "z-index:var(--z-boot)"):
        assert use in IDX, use


def test_dual_entry_in_sync():
    assert IDX == WB
