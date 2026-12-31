"""shard28 guard: orphan rhythm_value judgement deleted, not revived.

The rhythm-sweep time-signature judgement had zero production
callers (git grep HEAD: only its dated test outside the module
itself). Real time-signature behaviour lives in the midi core
(src/music/midi parse_midi refuses malformed signatures), not
an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rhythm_value_deleted():
    assert not (ROOT / "src/common/rhythm_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "rhythm_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
