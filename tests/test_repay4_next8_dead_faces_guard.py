from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dead_faces_deleted():
    for face in ("performance", "feedback", "core"):
        assert not (ROOT / "src" / face).exists(), face


def test_no_runtime_refs_to_deleted_faces():
    hits = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == Path(__file__).name:
                continue
            text = path.read_text(errors="ignore")
            for face in ("performance", "feedback", "core"):
                if f"src.{face}" in text or f"from src import {face}" in text:
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
