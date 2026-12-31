from src.selfmod.gates import classify_frontend_change
from src.selfmod.models import FileEdit


def _edit(path):
    return FileEdit(path=path, content="x")


def _diff(path, *lines):
    body = "\n".join(lines)
    return f"--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n{body}\n"


def test_minor_typo_spacing_icon():
    d = _diff("frontend/src/a.tsx", "-<span>设罝</span>", "+<span>设置</span>", "+  margin: 4px;")
    assert classify_frontend_change([_edit("frontend/src/a.tsx")], d)["tier"] == "minor"


def test_major_layout_color_font_entry():
    for line in ("+  display: grid;", "+  color: red;", "+  font-family: serif;", '-<button>旧入口</button>'):
        d = _diff("frontend/src/a.tsx", line)
        assert classify_frontend_change([_edit("frontend/src/a.tsx")], d)["tier"] == "major", line


def test_major_over_limits_and_non_frontend():
    many = [_edit(f"frontend/src/{i}.tsx") for i in range(4)]
    assert classify_frontend_change(many, _diff("frontend/src/0.tsx", "+x"))["tier"] == "major"
    big = _diff("frontend/src/a.tsx", *["+x"] * 61)
    assert classify_frontend_change([_edit("frontend/src/a.tsx")], big)["tier"] == "major"
    assert classify_frontend_change([_edit("src/ai/x.py")], _diff("src/ai/x.py", "+x"))["tier"] == "non-frontend"
    mixed = [_edit("frontend/src/a.tsx"), _edit("src/ai/x.py")]
    assert classify_frontend_change(mixed, _diff("frontend/src/a.tsx", "+x"))["tier"] == "non-frontend"
