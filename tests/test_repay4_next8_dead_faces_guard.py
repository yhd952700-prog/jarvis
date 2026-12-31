import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Runtime refs only: an actual import statement. Bare substring hits are
# the deletion registries/comments in sibling guard tests naming the dead
# faces (11 files) -- flagging those made this guard red on its own
# paperwork while zero real imports existed.
_IMPORT = re.compile(
    r"^\s*(?:from|import)\s+src\.(performance|feedback|core)(?:[\s.]|$)"
    r"|^\s*from\s+src\s+import\s+.*\b(performance|feedback|core)\b",
    re.MULTILINE,
)


def test_dead_faces_deleted():
    for face in ("performance", "feedback", "core"):
        assert not (ROOT / "src" / face).exists(), face


def test_no_runtime_refs_to_deleted_faces():
    hits = []
    for base in ("src", "tests"):
        for path in (ROOT / base).rglob("*.py"):
            if path.name == Path(__file__).name:
                continue
            if _IMPORT.search(path.read_text(errors="ignore")):
                hits.append(str(path.relative_to(ROOT)))
    assert hits == []
