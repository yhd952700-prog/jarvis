"""repay4-next48: known-gaps must not present deleted feedback as live.

src/feedback was truly deleted with no live equivalent, but
docs/known-gaps.md (facts true today) still described its service as a
present in-process dict. Dead references must carry a tombstone marker.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEAD = "src/feedback/"
MARKERS = ("truly deleted", "tombstone", "已真删")


def _lines():
    text = (ROOT / "docs/known-gaps.md").read_text(encoding="utf-8")
    return text.splitlines()


def test_known_gaps_marks_deleted_feedback():
    bad = [
        (i + 1, line)
        for i, line in enumerate(_lines())
        if DEAD in line and not any(m in line for m in MARKERS)
    ]
    assert bad == []


def test_known_gaps_no_live_feedback_claim():
    text = "\n".join(_lines())
    assert "src/feedback/feedback_service.py:13` 仍是" not in text
    assert "反馈服务有接口 | 进程内" not in text
    assert "无活等价" in text


def test_deleted_feedback_absent():
    assert not (ROOT / "src/feedback").exists()
