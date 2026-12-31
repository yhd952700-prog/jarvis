"""Orphan cluster29: dotted-substring masking + corpus blind spots.

``scripts/verify_no_undocumented_orphans.py`` searched the dotted module
name as a bare substring, so ``src.ai.enoch_extra`` counted as a
reference to a dead ``src.ai.enoch`` -- the same masking shape as the
cluster27 short-name collision.  Its reference corpus also named a
deleted ``apps/`` tree while missing live code directories
(``plugins/``, ``config/``, ``.github/``, ``examples/`` ...) and root
entry-point files (``pyproject.toml``, ``docker-compose*.yml``, shell
launchers), so a module referenced only from those places was misread
as an orphan.  Both directions are pinned here.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail29", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_dotted_substring_no_longer_masks_dead_module(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/ai/enoch.py": "x = 1\n",
        "src/ai/__init__.py": "",
        "scripts/use.py": "import src.ai.enoch_extra\nx = 'src.ai.enoch2'\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.ai.enoch" in orphans


def test_real_dotted_and_path_references_still_count(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/ai/live.py": "x = 1\n",
        "src/ai/by_path.py": "x = 1\n",
        "src/ai/__init__.py": "",
        "scripts/use.py": "import src.ai.live\n",
        ".github/workflows/ci.yml": "run: python src/ai/by_path.py\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.ai.live" not in orphans
    assert "src.ai.by_path" not in orphans
    # Referencing a submodule references its package.
    assert "src.ai" not in orphans


def test_live_code_dirs_and_root_entry_files_are_corpus(tmp_path):
    guard = _load_module()
    assert "apps" not in guard.SCAN_DIRS
    for rel in (
        "plugins/p.py",
        "config/production/config.py",
        ".github/workflows/ci.yml",
        "examples/ex.py",
        "solutions/s.py",
        "eap/run.py",
        "frontend/x.ts",
        "sdk/x.py",
        "sidecar/x.js",
        "infra/x.yml",
        "pyproject.toml",
        "docker-compose.yml",
        "start-jarvis-gateway.sh",
        "Makefile",
    ):
        root = tmp_path / rel.replace("/", "_")
        _mk_repo(root, {
            "src/ai/live.py": "x = 1\n",
            "src/ai/__init__.py": "",
            rel: "import src.ai.live\n" if rel.endswith(".py")
                 else "cmd: python -m src.ai.live\n",
        })
        orphans, _ = guard.find_orphans(root)
        assert "src.ai.live" not in orphans, rel


def test_root_registry_mentions_do_not_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/ai/dead.py": "x = 1\n",
        "src/ai/__init__.py": "",
        "orphan-registry.yaml": "# history: src.ai.dead was deleted\n",
        "openapi.yaml": "x: src.ai.dead\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    assert "src.ai.dead" in orphans
