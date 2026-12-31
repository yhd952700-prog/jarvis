"""线5删旧第十七批守卫（2026-12-29）。

认账：tests 旧面真迁层，非真删，证明不算完成不算还账。
第十六批盘点 tests/ 非 proof 守卫旧 6 面命中 62 行，本批真迁
owner/search：行为测试直调正式面、knowledge 改读 hits[].text、
adapter/load_shed/api_usage 断言同步，旧面在非 proof tests 零残留。
Hughes 批前一条不删，不代盖章。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = [r"accounts/backup/export(?![-\w])", r"accounts/backup/import(?![-\w])",
        r"accounts/delete-my-data(?![-\w])", r"accounts/recovery/local(?![-\w])",
        r"accounts/export/all(?![-\w])", r"knowledge/query(?![-\w])"]
NEW6 = ["owner/backup/export", "owner/backup/import", "owner/delete-my-data",
        "owner/recovery/local", "owner/export/all", "knowledge/search"]


def _test_texts():
    for p in sorted((ROOT / "tests").rglob("*.py")):
        if "test_oldapi_delete_proof" in p.name:
            continue
        yield p, p.read_text(encoding="utf-8", errors="ignore")


def test_non_proof_tests_zero_old_surfaces():
    texts = list(_test_texts())
    assert len(texts) > 100, len(texts)  # 防 sparse 空转假绿
    for frag in OLD6:
        hits = [str(p.relative_to(ROOT)) for p, t in texts
                if re.search(frag, t)]
        assert hits == [], (frag, hits[:5])


def test_migrated_surfaces_present_in_tests():
    blob = "\n".join(t for _, t in _test_texts())
    for frag in NEW6:
        assert frag in blob, frag
    # knowledge 迁 search 后改读 hits[].text，不再读 sources[].content
    live = (ROOT / "tests/test_knowledge_live.py").read_text()
    assert '"/v1/knowledge/search"' in live
    assert 'hit["text"]' in live or "hits" in live


def test_delete_list_registers_r20_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R20" in doc
    seg = doc.split("批 R20")[1][:1600]
    for token in ("62", "真迁", "不算还账", "批前不删"):
        assert token in seg, token
