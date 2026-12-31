"""线5删旧第十四批守卫（2026-12-29）。

认账：界面5面真迁层非真删，迁完不算删旧还账。
workbench-ui单例空档claim取得后真迁ui2双index：
4面accounts->owner同handler零行为差；knowledge
query->search改读hits[].text。旧面删除仍须Hughes批，
报批随界面迁完+FILES裁定+Boss重盖章追加。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UIS = ["ui2-workbench/index.html", "ui2-clean/index.html"]
OLD = ["/v1/accounts/backup/export", "/v1/accounts/delete-my-data",
       "/v1/accounts/recovery/local", "/v1/accounts/export/all",
       "/v1/knowledge/query"]
NEW = ["/v1/owner/backup/export", "/v1/owner/delete-my-data",
       "/v1/owner/recovery/local", "/v1/owner/export/all",
       "/v1/knowledge/search"]


def _ui(path):
    text = (ROOT / path).read_text(errors="ignore")
    assert len(text) > 100000, path  # 非空防sparse假绿
    return text


def test_ui_old_paths_gone_new_paths_present():
    for path in UIS:
        text = _ui(path)
        for old in OLD:
            assert old not in text, (path, old)
        for new in NEW:
            assert new in text, (path, new)
        assert text.count("/v1/owner/delete-my-data") == 2, path


def test_knowledge_consumer_reads_hits_text():
    for path in UIS:
        text = _ui(path)
        seg = text.split('act==="knQuery"')[1][:600]
        assert "d.hits" in seg, path
        assert "x.text" in seg, path
        assert "d.sources" not in seg, path


def test_delete_list_registers_r17_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R17" in doc
    seg = doc.split("批 R17")[1][:1200]
    for token in ("真迁", "hits", "不算还账"):
        assert token in seg, token
