"""other a39 guard: skill catalog Chinese copy complete + anchor ratchet.

CI 52942131630 FAILED303: beauty6 b22 catalog zh red at alphagenome
(87 entries: 25 zh_name without any CJK, 54 zh_desc missing the
closing period, 8 zh_desc over 80 chars from the Google template)
and anchor_check red with 187 broken anchors, all in vendored
skills/ third-party text (0 in own docs).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_skill_catalog_zh_complete():
    zh = json.loads((ROOT / "scripts/skill-catalog-zh.json").read_text(
        encoding="utf-8"))
    catalog = (ROOT / "frontend/src/workbench/skill-catalog.ts").read_text(
        encoding="utf-8")
    entries = json.loads(catalog[catalog.index("=") + 1:].strip()
                         .rstrip(";"))
    assert len(entries) >= 2000
    for name, _cat, _desc, zh_name, zh_desc in entries:
        assert zh_name and any("一" <= ch <= "鿿"
                               for ch in zh_name), name
        assert zh_desc.endswith("。") and len(zh_desc) <= 80, name
        assert zh[name] == [zh_name, zh_desc], name


def test_anchor_baseline_ratchet_shape():
    lines = (ROOT / "scripts/audit_anchor_baseline.txt").read_text(
        encoding="utf-8").splitlines()
    entries = [line for line in lines if line and not line.startswith("#")]
    assert len(entries) == 176
    assert entries == sorted(entries)
    assert len(set(entries)) == len(entries)
    for line in entries:
        rel, target = line.split("\t", 1)
        assert rel.startswith("skills/"), rel
        assert "#" in target, target
    test_src = (ROOT / "tests/test_anchor_check_20261226.py").read_text(
        encoding="utf-8")
    assert "audit_anchor_baseline.txt" in test_src
    assert "bad_set - baseline" in test_src
    assert "baseline - bad_set" in test_src
