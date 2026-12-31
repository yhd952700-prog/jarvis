"""shard43: flake8 E12x/E30x cluster in 5 files must stay clean."""
import pathlib

FILES = [
    "src/common/agent_value.py",
    "src/common/context_value.py",
    "src/common/session_value.py",
    "src/documents/step_job.py",
    "src/gateway/text_tools_api.py",
]
ROOT = pathlib.Path(__file__).resolve().parent
# In repo tests/ sits one level below root; in scratch extract it is root.
BASE = ROOT if (ROOT / "src").is_dir() else ROOT.parent


def test_no_triple_blank_lines():
    for rel in FILES:
        text = (BASE / rel).read_text(encoding="utf-8")
        assert "\n\n\n\n" not in text, rel


def test_flake8_style_clean_when_available():
    try:
        from pycodestyle import Checker, StyleGuide
    except ImportError:
        return
    guide = StyleGuide(quiet=True, max_line_length=100,
                       ignore=["E501", "W503"])
    total = 0
    for rel in FILES:
        total += Checker(str(BASE / rel), options=guide.options).check_all()
    assert total == 0
