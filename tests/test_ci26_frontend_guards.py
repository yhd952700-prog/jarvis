"""ci26-frontend exact locks: CI 52189981986 frontend shard.

Shape unchanged; tokenized literals stay tokenized at exact
values, restored copy stays, i18n generated-catalog exclusion
stays paired with the EN rendering branch.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = ROOT / "frontend/src/workbench"


def test_ci26_tokenized_literals_exact():
    assert "line-height:calc(var(--lh-normal)*1.6)" in INDEX
    assert "line-height:2.4" not in INDEX
    assert "gap:calc(var(--sp-1)/2)" in INDEX
    assert "padding:0 calc(var(--sp-6) + var(--sp-1))" in INDEX
    assert "padding:var(--sp-1) var(--sp-6) 0" in INDEX
    assert ".face{background:var(--surface-selected);" \
        "box-shadow:0 0 0 1px var(--line)}" in INDEX


def test_ci26_restored_copy():
    assert "还没连接后端，不显示假连接。" in (
        WB / "apps-island.tsx").read_text(encoding="utf-8")
    assert 'aria-label="收起"' in (
        WB / "task-island.tsx").read_text(encoding="utf-8")
    assert 'wkBtn("file-detail-close","关闭详情")' in INDEX


def test_ci26_i18n_catalog_exclusion_paired():
    cov = (ROOT / "scripts/i18n_coverage.py").read_text(
        encoding="utf-8")
    assert '_GENERATED_CATALOGS = ("skill-catalog.ts",)' in cov
    skills = (WB / "skills-island.tsx").read_text(encoding="utf-8")
    assert "skillLangEn() ? skillEnName(c[0]) : c[3]" in skills
    assert "skillLangEn() ? skillEnDesc(c[2]) : c[4]" in skills
