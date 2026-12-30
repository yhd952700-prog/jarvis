"""shard15 guard: orphan companion_value judgement deleted, not revived."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_companion_value_deleted():
    assert not (ROOT / "src/common/companion_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "sidecar", "packaging", "installer"):
        for path in (ROOT / base).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "companion_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
