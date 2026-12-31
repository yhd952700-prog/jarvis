"""Orphan cluster36: non-Python quoted prose strings no longer mask.

Cluster35 blanked Python prose strings, but the same sentence in the
rest of the corpus still counted as a reference: a JS/TS string, a
JSON/YAML notes value, an HTML ``title=`` or a CSS ``content:``
string naming a dead module masked the orphan (the compliance SBOM
alone carries over a thousand such prose mentions).  Only a string
that *is* a dotted path / file path / entry point, or that runs a
module (``-m`` / import / ``module:attr``), stays -- dynamic loading
and command declarations name modules exactly that way.  Measured
2026-12-31 over the integration tree (2170 modules, 9681 corpus
files): 77 non-Python files change under blanking and zero modules
lose their last production reference.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail36", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_nonpy_quoted_prose_no_longer_masks(tmp_path):
    guard = _load_module()
    dead = [
        "dead_js", "dead_template", "dead_json", "dead_yaml",
        "dead_html", "dead_css", "dead_toml",
    ]
    files = {"src/common/__init__.py": ""}
    for name in dead:
        files[f"src/common/{name}.py"] = "VALUE = 1\n"
    files.update({
        "frontend/note.js":
            'const a = "formerly src.common.dead_js, removed in 2025";\n'
            "const b = `history: src.common.dead_template gone`;\n",
        "compliance/notes.json":
            '{"notes": "adapter over src.common.dead_json, fail closed"}\n',
        "config/app.yaml":
            'notes: "formerly src.common.dead_yaml, removed"\n',
        "frontend/index.html":
            '<div title="was src.common.dead_html"></div>\n',
        "frontend/style.css":
            '.x { content: "src.common.dead_css removed"; }\n',
        "config/app.toml":
            'note = "formerly src.common.dead_toml"\n',
    })
    _mk_repo(tmp_path, files)
    orphans, _ = guard.find_orphans(tmp_path)
    for name in dead:
        assert f"src.common.{name}" in orphans, name


def test_exact_and_command_strings_still_reference(tmp_path):
    guard = _load_module()
    live = [
        "live_exact", "live_cmd", "live_import", "live_entry",
        "live_path",
    ]
    files = {"src/common/__init__.py": ""}
    for name in live:
        files[f"src/common/{name}.py"] = "VALUE = 1\n"
    files.update({
        "frontend/load.js": 'const m = "src.common.live_exact";\n',
        "config/app.yaml":
            'command: "python -m src.common.live_cmd"\n'
            'run: "python -c \'from src.common.live_import import main\'"\n',
        "pyproject.toml": 'script = "src.common.live_entry:main"\n',
        "compliance/paths.json": '{"path": "src/common/live_path.py"}\n',
    })
    _mk_repo(tmp_path, files)
    orphans, _ = guard.find_orphans(tmp_path)
    for name in live:
        assert f"src.common.{name}" not in orphans, name
