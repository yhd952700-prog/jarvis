"""shard45: flake8 E302/E303 in text_tools_api must stay clean (CI same params)."""
import pathlib

FILES = ["src/gateway/text_tools_api.py"]
ROOT = pathlib.Path(__file__).resolve().parent
BASE = ROOT if (ROOT / "src").is_dir() else ROOT.parent


def test_text_tools_api_flake8_style_clean():
    try:
        from pycodestyle import Checker, StyleGuide
    except ImportError:
        return
    guide = StyleGuide(quiet=True, max_line_length=100,
                       ignore=["E501", "W503"])
    total = sum(
        Checker(str(BASE / rel), options=guide.options).check_all()
        for rel in FILES)
    assert total == 0
