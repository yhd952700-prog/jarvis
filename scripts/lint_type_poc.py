"""Batch 14 POC: ruff + ty whole official sets.

Division ruling (no second authority on either face):
ruff 0.17.4 (MIT, wheel LICENSE verbatim, Copyright (c)
2022 Charles Marsh; the uv.lock dev-dependency pin, while
the status preset notes the newer 0.17.8 release tarball)
is the Python lint/format authority -- [tool.ruff] in
pyproject.toml is its single config.  ty 1.5.0 (MIT, wheel
LICENSE verbatim, Copyright (c) 2025 Astral Software Inc.)
is the type-check winner proven whole here, but it does
not become a second repo gate in this batch: mypy stays
the tools-verify type probe until a QG/Hughes ruling
switches the gate, and no repo-wide ty gate is added over
the existing stock.  Both product single exits
(ruff_status / ty_status, entries ruff-check / ty-check)
stay status-only behind approval; this POC runs the
official binaries only on temp fixtures it creates.
Exit 0 only if both official tools really run as asserted.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.ruff_status import ruff_status  # noqa: E402
from src.common.ty_status import ty_status  # noqa: E402


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args], capture_output=True,
        text=True, timeout=120)


def run_ruff(tmp: Path) -> bool:
    # Product path: status-only exit, never lints for Hughes.
    status = ruff_status()
    assert status["provider"] == "ruff"
    assert status["licence"] == "MIT"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    ver = run("-m", "ruff", "--version")
    assert ver.returncode == 0, ver.stderr
    assert ver.stdout.strip() == "ruff 0.17.4", ver.stdout

    bad = tmp / "bad.py"
    bad.write_text("import os\nx=1\n", encoding="utf-8")
    good = tmp / "good.py"
    good.write_text(
        "def add(a: int, b: int) -> int:\n    return a + b\n",
        encoding="utf-8")

    # Whole official lint: JSON diagnostics + safe fix.
    out = run("-m", "ruff", "check", "--isolated",
              "--select", "F,E9", "--output-format", "json",
              str(bad))
    assert out.returncode == 1, out.stdout
    diags = json.loads(out.stdout)
    assert [d["code"] for d in diags] == ["F401"], diags
    assert diags[0]["name"] == "unused-import"
    fixed = run("-m", "ruff", "check", "--isolated",
                "--select", "F,E9", "--fix", str(bad))
    assert fixed.returncode == 0, fixed.stdout + fixed.stderr
    assert "import os" not in bad.read_text(encoding="utf-8")

    # Whole official format: diff then apply, then clean.
    diff = run("-m", "ruff", "format", "--isolated",
               "--diff", str(bad))
    assert diff.returncode == 1, diff.stdout
    assert "+x = 1" in diff.stdout, diff.stdout
    fmt = run("-m", "ruff", "format", "--isolated", str(bad))
    assert fmt.returncode == 0, fmt.stderr
    assert bad.read_text(encoding="utf-8") == "x = 1\n"
    clean = run("-m", "ruff", "check", "--isolated",
                "--select", "F,E9", str(good), str(bad))
    assert clean.returncode == 0, clean.stdout

    # Official rule documentation surface.
    rule = run("-m", "ruff", "rule", "F401")
    assert rule.returncode == 0, rule.stderr
    assert "unused-import (F401)" in rule.stdout
    print("ruff version=0.17.4 codes=[F401] fix=ok "
          "format=ok rule=F401")
    print("PASS ruff official check/fix/format/rule usage")
    return True


def run_ty(tmp: Path) -> bool:
    # Product path: status-only exit, never type-checks.
    status = ty_status()
    assert status["provider"] == "ty"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "1.5.0"
    assert status["bundled"] is False
    assert status["runs_ty"] is False
    assert status["approval_required"] is True

    ver = run("-m", "ty", "--version")
    assert ver.returncode == 0, ver.stderr
    assert ver.stdout.strip() == "ty 1.5.0", ver.stdout

    good = tmp / "typed_good.py"
    good.write_text(
        "def add(a: int, b: int) -> int:\n"
        "    return a + b\n\n\n"
        "total: int = add(1, 2)\n",
        encoding="utf-8")
    bad = tmp / "typed_bad.py"
    bad.write_text('x: int = "s"\n', encoding="utf-8")

    ok = run("-m", "ty", "check", "--project", str(tmp),
             str(good))
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "All checks passed" in ok.stdout, ok.stdout

    err = run("-m", "ty", "check", "--project", str(tmp),
              str(bad))
    assert err.returncode == 1, err.stdout
    assert "invalid-assignment" in err.stdout, err.stdout
    assert "Found 1 diagnostic" in err.stdout, err.stdout
    print("ty version=1.5.0 good=pass "
          "bad=invalid-assignment diagnostics=1")
    print("PASS ty official check usage (mypy stays the "
          "tools-verify probe, no second repo gate)")
    return True


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ok = run_ruff(tmp)
        ok = run_ty(tmp) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
