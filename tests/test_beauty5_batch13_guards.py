"""Beauty5 batch13 guard: enum-3 full sweep anchors.

Batch13 ran the enum-3 full per-key sweep batch12 left unrun
(fixed name 9dd0ecf1): desktop 20 states unique 238 nav 24/24
sweep 71 (changed 47, nochange 20, notfound 4), mobile unique
230 nav 26/26 sweep 33 (changed 20, nochange 13, notfound 0),
errors 0, overflow 0, navfail [] both ends. Item diff vs the
batch11 enum-2 sweep is exactly the enum-3 effect: six
fold-hidden connect selects removed both ends (old changed 4 +
nochange 2), zero added, and the four connect fold summaries
flipped nochange -> changed (opening the fold now reveals new
labels in the signature). Remaining nochange/notfound items are
a subset of the 49 batch12-classified items; no new true
defect. Pin the four summaries and six fold-hidden selects so
the enum-3 sweep surface cannot silently drift.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONNECT = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(
    encoding="utf-8", errors="ignore")


def test_connect_fold_summaries_present():
    # The four summaries that flipped nochange -> changed in enum-3.
    for summary in (
        "高级设置（一般不用改）",
        "员工模型绑定与自动选模型",
        "目录模型（发现 / 新增 / 默认 / 测试 / 吊销）",
        "厂商预设与供应商账号",
    ):
        assert f"<summary>{summary}</summary>" in CONNECT


def test_fold_hidden_selects_still_in_source():
    # Removed from the enum-3 sweep only because they sit inside
    # closed folds; they must remain reachable after opening one.
    assert 'label="供应商归属空间"' in CONNECT
    for label in ("协议", "员工", "绑定模型", "备用模型",
                  "自动选模型开关"):
        assert f'aria-label="{label}"' in CONNECT


def test_suggestion_chips_present():
    # Desktop notfound 4 are sweep-order consumption (batch12
    # fresh-context clicks all work); chips must stay in source.
    for chip in ("列今天的工作计划", "看待批准的事",
                 "查看全部任务", "成果文件"):
        assert chip in INDEX
