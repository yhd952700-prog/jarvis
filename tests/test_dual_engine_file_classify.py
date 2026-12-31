"""File classification: TS sole authority (dual131 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import file_classify as contract
from src.gateway.a2b import classify_file


def test_contract_methods_and_envelope():
    assert frozenset({"classify"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_keyword_groups_beat_extensions():
    assert classify_file("发票.pdf") == {
        "group": "发票", "method": "rule",
        "reason": "文件名/路径里有发票相关的词，按规则分的。"}
    assert classify_file("INVOICE-2026.xlsx")["group"] == "发票"
    assert classify_file("报销单.png")["group"] == "发票"
    assert classify_file("合同协议.docx")["group"] == "合同"
    assert classify_file("agreement.zip")["group"] == "合同"
    # invoice group precedes contract group
    assert classify_file("发票合同.pdf")["group"] == "发票"
    # path hint participates in keyword scan
    assert classify_file("scan001.pdf", "财务/发票/2026")["group"] == "发票"


def test_extension_groups_in_order():
    cases = [
        ("a.PNG", "图片", ".png"), ("b.jpg", "图片", ".png"),
        ("c.xlsx", "表格", ".xls"), ("d.csv", "表格", ".xls"),
        ("e.pdf", "文档", ".doc"), ("f.md", "文档", ".doc"),
        ("g.mp3", "音频", ".mp3"), ("h.MKV", "视频", ".mp4"),
        ("i.7z", "压缩包", ".zip"),
    ]
    for name, group, first_ext in cases:
        assert classify_file(name) == {
            "group": group, "method": "rule",
            "reason": f"扩展名是 {first_ext} 这一类，按规则分的。"}, name


def test_other_and_edge_names():
    assert classify_file("README") == {
        "group": "其他", "method": "rule",
        "reason": "没匹配上任何规则，先放“其他”。"}
    assert classify_file("")["group"] == "其他"
    assert classify_file("archive.tar.gz")["group"] == "压缩包"
    assert classify_file("photo.png.bak")["group"] == "其他"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        classify_file("发票.pdf")
