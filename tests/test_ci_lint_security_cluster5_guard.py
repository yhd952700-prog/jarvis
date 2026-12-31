"""Lint cluster5 guard: unused-import suppressions stay cleared.

Probe imports use __import__ and re-exports are declared in
__all__, so no file needs an unused-import noqa comment. CI also
runs flake8 over tests/ and scripts/ (F,E9), not only src/.
"""
import io
import pathlib
import tokenize

ROOT = pathlib.Path(__file__).resolve().parents[1]
CODE = "F" + "401"


def test_no_unused_import_noqa_comments():
    offenders = []
    for base in ("src", "tests", "scripts"):
        for path in sorted((ROOT / base).rglob("*.py")):
            text = path.read_text(errors="ignore")
            if CODE not in text:
                continue
            try:
                tokens = tokenize.generate_tokens(io.StringIO(text).readline)
                for tok in tokens:
                    if tok.type == tokenize.COMMENT and CODE in tok.string \
                            and "noqa" in tok.string:
                        offenders.append(
                            f"{path.relative_to(ROOT)}:{tok.start[0]}")
            except tokenize.TokenError:
                offenders.append(f"{path.relative_to(ROOT)}:tokenize")
    assert offenders == []


def test_ci_flake8_covers_tests_and_scripts():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert ci.count("flake8 tests/ scripts/ --select=F,E9") >= 2
    assert "flake8 src/" in ci
    flake_cfg = (ROOT / ".flake8").read_text()
    assert "flake8 tests/ scripts/ --select=F,E9" in flake_cfg
