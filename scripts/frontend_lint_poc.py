"""Batch 15 POC: biome + oxc frontend lint faces.

Division ruling (no second authority on either face):
@biomejs/biome 2.6.12 (MIT OR Apache-2.0, npm tarball
LICENSE-MIT verbatim, Copyright (c) 2023 Biome Developers
and Contributors) is the frontend lint/format authority --
pinned frontend devDependency, frontend/biome.json is its
single config, lint:biome is its script.  oxlint 1.100.0
(MIT, npm tarball LICENSE verbatim, Copyright (c)
2024-present VoidZero Inc. & Contributors and Copyright
(c) 2023 Boshen) is the oxc linter proven whole here, but
it does not become a second repo gate in this batch: no
oxlint devDependency or repo-wide oxlint gate is added over
the existing stock until a QG/Hughes ruling switches or
splits the gate.  Both product single exits (biome_status /
oxc_status, entries biome-check / oxc-check) stay
status-only behind approval; this POC installs the official
npm packages into a temp prefix and runs the official
binaries only on temp fixtures it creates.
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

from src.common.biome_status import biome_status  # noqa: E402
from src.common.oxc_status import oxc_status  # noqa: E402

PINS = ["@biomejs/biome@2.6.12", "oxlint@1.100.0"]


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=300, **kw)


def run_biome(binp: Path, tmp: Path) -> bool:
    status = biome_status()
    assert status["provider"] == "biome"
    assert status["licence"] == "MIT OR Apache-2.0"
    assert status["pinned_version"] == "2.6.12"
    assert status["bundled"] is False
    assert status["runs_biome"] is False
    assert status["approval_required"] is True

    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "2.6.12" in ver.stdout, ver.stdout

    work = tmp / "biome"
    work.mkdir()
    (work / "biome.json").write_text(json.dumps({
        "formatter": {"enabled": True},
        "linter": {"enabled": True,
                   "rules": {"recommended": True}},
    }), encoding="utf-8")
    good = work / "good.ts"
    good.write_text("export const add = (a: number, b: number)"
                    ": number => a + b;\n", encoding="utf-8")
    bad = work / "bad.ts"
    bad.write_text("var x = 1;\ndebugger;\nconsole.log(x);\n",
                   encoding="utf-8")

    ok = run([str(binp), "check", str(good)], cwd=work)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    err = run([str(binp), "check", str(bad)], cwd=work)
    assert err.returncode != 0, err.stdout
    assert "noVar" in err.stdout + err.stderr or \
        "noDebugger" in err.stdout + err.stderr, err.stdout

    fmt = run([str(binp), "format",
               "--stdin-file-path=snippet.ts"],
              input="const  x={a:1};\n", cwd=work)
    assert fmt.returncode == 0, fmt.stderr
    assert "const x = { a: 1 };" in fmt.stdout, fmt.stdout
    print("biome version=2.6.12 good=pass bad=lint-error "
          "format=stdin-ok")
    print("PASS biome official check/format usage "
          "(frontend lint/format authority)")
    return True


def run_oxlint(binp: Path, tmp: Path) -> bool:
    status = oxc_status()
    assert status["provider"] == "oxc"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "1.100.0"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "1.100.0" in ver.stdout, ver.stdout

    work = tmp / "oxc"
    work.mkdir()
    good = work / "good.ts"
    good.write_text("export const add = (a: number, b: number)"
                    ": number => a + b;\n", encoding="utf-8")
    bad = work / "bad.ts"
    bad.write_text("debugger;\nexport const x = 1;\n",
                   encoding="utf-8")

    ok = run([str(binp), str(good)], cwd=work)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    err = run([str(binp), "--deny-warnings", str(bad)],
              cwd=work)
    assert err.returncode != 0, err.stdout
    assert "no-debugger" in err.stdout + err.stderr, err.stdout
    print("oxlint version=1.100.0 good=pass "
          "bad=no-debugger")
    print("PASS oxlint official lint usage (proven whole, "
          "no second repo gate)")
    return True


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        inst = run(["npm", "install", "--prefix", str(tmp),
                    "--no-audit", "--no-fund", *PINS])
        print(inst.stdout[-1000:])
        if inst.returncode != 0:
            print("FAIL npm install", PINS, inst.stderr[-1000:])
            return 1
        bindir = tmp / "node_modules" / ".bin"
        ok = run_biome(bindir / "biome", tmp)
        ok = run_oxlint(bindir / "oxlint", tmp) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
