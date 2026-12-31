"""线5删旧第十八批守卫（2026-12-29）。

认账：现行文档真迁层，非真删，证明不算完成不算还账。
全树旧6面残留分类后，现行文档仍指旧面者真迁 owner/search；
历史/归档/release-lock/openapi生成物/load_shed/api_usage/main
文档串为批删同步项，不在本批手改。Hughes批前一条不删。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = [r"accounts/backup/export(?![-\w])", r"accounts/backup/import(?![-\w])",
        r"accounts/delete-my-data(?![-\w])", r"accounts/recovery/local(?![-\w])",
        r"accounts/export/all(?![-\w])", r"knowledge/query(?![-\w])"]
CURRENT_DOCS = ["docs/account-ui-ia.md", "docs/account-hierarchy.md",
                "docs/capability-map.md",
                "docs/knowledge_base/api-reference/knowledge_api.md",
                "docs/memory/MEMORY-LAYERS.md"]
NEW6 = ["owner/backup/export", "owner/backup/import", "owner/delete-my-data",
        "owner/recovery/local", "owner/export/all", "knowledge/search"]


def _texts():
    out = []
    for rel in CURRENT_DOCS:
        p = ROOT / rel
        assert p.is_file() and p.stat().st_size > 500, rel
        out.append((rel, p.read_text(encoding="utf-8", errors="ignore")))
    return out


def test_current_docs_zero_old_surfaces():
    for rel, text in _texts():
        for frag in OLD6:
            assert not re.search(frag, text), (rel, frag)


def test_current_docs_point_at_new_surfaces():
    blob = "\n".join(t for _, t in _texts())
    for frag in NEW6:
        assert frag in blob, frag


def test_delete_batch_still_registered_not_deleted():
    text = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R21" in text
    assert "Hughes" in text
