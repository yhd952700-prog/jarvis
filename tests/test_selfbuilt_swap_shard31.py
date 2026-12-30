"""shard31 guard: orphan melody_value judgement deleted, not revived.

The melody-sweep key-signature judgement had zero production
callers (git grep integration: only its dated test outside the
module itself). Real key-signature behaviour lives in the midi
core (src/music/midi parse_midi refuses malformed signatures),
not an uncalled Python mirror.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_melody_value_deleted():
    assert not (ROOT / "src/common/melody_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "melody_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
