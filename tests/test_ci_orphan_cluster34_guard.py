"""Orphan cluster34: non-Python comments must not mask dead modules.

Cluster32/33 blanked Python comments and docstrings, but the same
prose in the rest of the corpus still counted as a reference: a
trailing ``# formerly src.common.dead`` in YAML/TOML/shell, a ``//``
header in sidecar TypeScript, ``/* */`` / ``<!-- -->`` blocks, ``;``
installer comments and batch ``REM`` lines.  Only comment spans are
blanked -- quoted dotted paths, entry-point declarations, URLs and
globs stay.  Measured 2026-12-31 over the integration tree: 13
modules were named only inside non-Python comments and none is an
existing module relying on the mention alone.
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_no_undocumented_orphans.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("_orphan_guardrail34", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mk_repo(root: pathlib.Path, files: dict) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def test_nonpy_comments_no_longer_mask(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/__init__.py": "",
        "src/common/dead_yaml.py": "VALUE = 1\n",
        "src/common/dead_ts.py": "VALUE = 1\n",
        "src/common/dead_block.py": "VALUE = 1\n",
        "src/common/dead_html.py": "VALUE = 1\n",
        "src/common/dead_iss.py": "VALUE = 1\n",
        "src/common/dead_bat.py": "VALUE = 1\n",
        "src/common/dead_sql.py": "VALUE = 1\n",
        "config/app.yaml": "key: value  # formerly src.common.dead_yaml\n",
        "sidecar/src/core.ts": "// Production caller: src/common/dead_ts.py\n",
        "sidecar/src/block.ts": "/* history\n   src.common.dead_block\n*/\n",
        "frontend/index.html": "<!-- see src.common.dead_html -->\n",
        "installer/jarvis.iss": "; entry was src/common/dead_iss.py\n",
        "scripts/run.bat": "REM was src.common.dead_bat\n",
        "infra/q.sql": "select 1; -- src.common.dead_sql\n",
    })
    orphans, _ = guard.find_orphans(tmp_path)
    for name in ("dead_yaml", "dead_ts", "dead_block", "dead_html",
                 "dead_iss", "dead_bat", "dead_sql"):
        assert f"src.common.{name}" in orphans, name


def test_real_nonpy_references_still_count(tmp_path):
    guard = _load_module()
    _mk_repo(tmp_path, {
        "src/common/__init__.py": "",
        "src/common/live_yaml.py": "VALUE = 1\n",
        "src/common/live_toml.py": "VALUE = 1\n",
        "src/common/live_ts.py": "VALUE = 1\n",
        "src/common/live_url.py": "VALUE = 1\n",
        "config/app.yaml": 'command: "python -m src.common.live_yaml"  # run\n',
        "pyproject.toml": 'script = "src.common.live_toml:main" # entry\n',
        "sidecar/src/core.ts": (
            'const u = "https://example.com/x";\n'
            'const m = "src.common.live_ts";\n'
            'const g = "src/**/*.py"; const n = "src.common.live_url";\n'
        ),
    })
    orphans, _ = guard.find_orphans(tmp_path)
    for name in ("live_yaml", "live_toml", "live_ts", "live_url"):
        assert f"src.common.{name}" not in orphans, name
