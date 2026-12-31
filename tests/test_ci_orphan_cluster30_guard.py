"""Orphan cluster30: corpus blind spots + registry rot.

Cluster29 widened the corpus, but live code trees were still outside it
(``ui2-clean``/``ui2-workbench`` shipped frontends, ``release-lock``
tooling, ``go-engine``, ``signing``, ``compliance``,
``.clusterfuzzlite``, ``.semgrep`` -- 177 code files) and shipped-code
suffixes inside scanned dirs were invisible (687 vendored ``.mts``
runtime files, the SDK languages, installer ``.iss``/``.nsi``, web
assets, service units -- 858 files).  A module referenced only from
those places was misread as an orphan.  Separately, stale registry
entries only warned (rotting in CI logs), and duplicate / typo'd /
misclassified acknowledgements silently acknowledged nothing.  All
three directions are pinned here.
"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail30", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_live_trees_and_shipped_suffixes_are_corpus(tmp_path):
    guard = _load_module()
    for rel in (
        "ui2-clean/assets/x.py",
        "ui2-workbench/assets/x.js",
        "release-lock/tool.py",
        "release-lock/setup.iss",
        "go-engine/main.go",
        "signing/sign.ps1",
        "compliance/manifest.json",
        ".clusterfuzzlite/Dockerfile",
        ".semgrep/rules.yml",
        "src/integrations/openclaw/ts_runtime/x.mts",
        "sdk/java/Client.java",
        "sdk/swift/Client.swift",
        "sdk/csharp/Client.cs",
        "installer/setup.nsi",
        "frontend/index.html",
        "infra/app.service",
    ):
        root = tmp_path / rel.replace("/", "_")
        _mk_repo(root, {
            "src/ai/live.py": "x = 1\n",
            "src/ai/__init__.py": "",
            rel: "cmd: python -m src.ai.live\n",
        })
        orphans, _ = guard.find_orphans(root)
        assert "src.ai.live" not in orphans, rel


def test_prose_suffixes_still_do_not_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/ai/dead.py": "x = 1\n",
        "src/ai/__init__.py": "",
        "packaging/licenses/NOTICE.txt": "src.ai.dead\n",
        "examples/README.md": "src.ai.dead\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.ai.dead" in orphans


def _registry(tmp_path, body: str) -> pathlib.Path:
    path = tmp_path / "orphan-registry.yaml"
    path.write_text(body, encoding="utf-8")
    return path


def test_registry_rejects_duplicate_typo_and_unknown_class(tmp_path):
    guard = _load_module()
    entry = (
        "  - module: src.lonely\n"
        "    classification: library-staged\n"
        "    reason: staged\n"
    )
    with pytest.raises(SystemExit, match="duplicate"):
        guard.load_registry(_registry(tmp_path, "acknowledged:\n" + entry + entry))
    with pytest.raises(SystemExit, match="not a dotted src"):
        guard.load_registry(_registry(
            tmp_path,
            "acknowledged:\n  - module: lonely\n"
            "    classification: library-staged\n    reason: staged\n"))
    with pytest.raises(SystemExit, match="classification"):
        guard.load_registry(_registry(
            tmp_path,
            "acknowledged:\n  - module: src.lonely\n"
            "    classification: whatever\n    reason: staged\n"))
    ok = guard.load_registry(_registry(tmp_path, "acknowledged:\n" + entry))
    assert ok["src.lonely"]["classification"] == "library-staged"


def test_stale_entry_fails_but_list_mode_stays_informational(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/used.py": "VALUE = 1\n",
        "scripts/use_it.py": "from src.used import VALUE\n",
    })
    registry = _registry(
        tmp_path,
        "acknowledged:\n  - module: src.used\n"
        "    classification: library-staged\n"
        "    reason: no longer an orphan\n")
    args = ["--root", str(tmp_path), "--registry", str(registry)]
    assert guard.main(args) == 1
    assert guard.main([*args, "--list"]) == 0
