"""orphan cluster48: two uncovered 303 reds, root-fixed.

- dump_jsonl 3000-deep row passed the visit budget and the
  writer emitted it in CI; depth bound now matches
  json_codec (64), judged before the writer runs.
- a26 guard compared a real-now stamp to import-time NOW;
  shard queue lag (353s in CI) read as a judgement failure.
"""
from pathlib import Path

from src.common import jsonl_codec

ROOT = Path(__file__).resolve().parents[1]


def test_dump_jsonl_deep_refused_before_writer(monkeypatch):
    class _Writer:
        def __init__(self, buf):
            self.buf = buf

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def write_all(self, rows):
            self.buf.write(str(rows))

    class _Lib:
        Writer = _Writer

    monkeypatch.setattr(jsonl_codec, "_lib", lambda: _Lib)
    deep = cur = []
    for _ in range(3000):
        nxt = []
        cur.append(nxt)
        cur = nxt
    assert jsonl_codec.dump_jsonl([deep]) is None
    cyc = []
    cyc.append(cyc)
    assert jsonl_codec.dump_jsonl([cyc]) is None
    assert jsonl_codec.dump_jsonl([{"a": [1, {"b": 2}]}]) \
        is not None


def test_a26_guard_uses_fresh_now():
    text = (ROOT / "tests/test_ci_check_cluster_a26_guard.py") \
        .read_text(encoding="utf-8")
    assert "stamp - datetime.now(timezone.utc)" in text
    assert "stamp - NOW" not in text
