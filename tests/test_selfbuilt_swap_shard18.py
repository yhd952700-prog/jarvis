"""shard18 guard: orphan harmony_value judgement deleted, not revived.

The real sustain-pedal behaviour lives in the midi core and stays
covered by tests/test_harmony_sweep_20261226.py; the Python
harmony_value mirror had zero production callers.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_harmony_value_deleted():
    assert not (ROOT / "src/common/harmony_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "sidecar", "packaging", "installer"):
        for path in (ROOT / base).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "harmony_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
