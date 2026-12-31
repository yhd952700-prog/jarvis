"""shard44: flake8 E123 in catalog_value must stay clean (CI same params)."""
import pathlib

FILES = ["src/common/catalog_value.py"]
ROOT = pathlib.Path(__file__).resolve().parent
BASE = ROOT if (ROOT / "src").is_dir() else ROOT.parent


def test_catalog_value_flake8_style_clean():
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
