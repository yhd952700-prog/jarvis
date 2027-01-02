"""Batch 16 POC: esbuild + rolldown frontend bundler faces.

Division ruling (no second authority on either face): vite
(^5.4.10, every frontend build:* script) stays the frontend
build authority.  esbuild 0.28.2 (MIT, npm tarball
LICENSE.md verbatim, Copyright (c) 2020 Evan Wallace) is
the pinned devDependency minifier under vite -- the vite
configs set minify: "esbuild" -- proven whole here as
bundler/minifier/transform.  rolldown 1.6.0 (MIT, npm
tarball LICENSE verbatim, Copyright (c) 2024-present
VoidZero Inc. & Contributors, THIRD-PARTY-LICENSE noted)
is proven whole here, but it does not become a second
bundler authority in this batch: no rolldown devDependency,
config or build script is added until a QG/Hughes ruling
switches the vite bundler.  Both product single exits
(esbuild_status / rolldown_status, entries esbuild-check /
rolldown-check) stay status-only behind approval; this POC
installs the official npm packages into a temp prefix and
runs the official binaries only on temp fixtures it
creates, then executes the bundles with node.
Exit 0 only if both official tools really run as asserted.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.esbuild_status import esbuild_status  # noqa: E402
from src.common.rolldown_status import rolldown_status  # noqa: E402

PINS = ["esbuild@0.28.2", "rolldown@1.6.0"]


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=300, **kw)


def fixtures(work: Path) -> None:
    work.mkdir()
    (work / "lib.ts").write_text(
        "export const add = (a: number, b: number)"
        ": number => a + b;\n", encoding="utf-8")
    (work / "main.ts").write_text(
        'import { add } from "./lib.ts";\n'
        "console.log(add(2, 3));\n", encoding="utf-8")
    (work / "bad.ts").write_text(
        'import { nope } from "./missing.ts";\n'
        "console.log(nope);\n", encoding="utf-8")


def run_esbuild(binp: Path, tmp: Path) -> bool:
    status = esbuild_status()
    assert status["provider"] == "esbuild"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "0.28.2"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "0.28.2" in ver.stdout, ver.stdout

    work = tmp / "esbuild"
    fixtures(work)
    out = work / "out.js"
    ok = run([str(binp), str(work / "main.ts"), "--bundle",
              "--minify", "--format=esm",
              f"--outfile={out}"], cwd=work)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "console.log" in out.read_text(encoding="utf-8")
    ran = run(["node", str(out)])
    assert ran.returncode == 0 and ran.stdout.strip() == "5", \
        ran.stdout + ran.stderr

    tr = run([str(binp), "--loader=ts", "--minify"],
             input="const x: number = 1; console.log(x);\n",
             cwd=work)
    assert tr.returncode == 0, tr.stderr
    assert "number" not in tr.stdout, tr.stdout

    err = run([str(binp), str(work / "bad.ts"), "--bundle",
               f"--outfile={work / 'bad.js'}"], cwd=work)
    assert err.returncode != 0, err.stdout
    assert "Could not resolve" in err.stdout + err.stderr, \
        err.stdout + err.stderr
    print("esbuild version=0.28.2 bundle+minify=node:5 "
          "transform=ts-stripped bad=unresolved")
    print("PASS esbuild official bundle/minify/transform "
          "usage (vite minifier authority)")
    return True


def run_rolldown(binp: Path, tmp: Path) -> bool:
    status = rolldown_status()
    assert status["provider"] == "rolldown"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "1.6.0"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "1.6.0" in ver.stdout, ver.stdout

    work = tmp / "rolldown"
    fixtures(work)
    out = work / "out.js"
    ok = run([str(binp), str(work / "main.ts"),
              "--file", str(out), "--format", "esm",
              "--minify"], cwd=work)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "console.log" in out.read_text(encoding="utf-8")
    ran = run(["node", str(out)])
    assert ran.returncode == 0 and ran.stdout.strip() == "5", \
        ran.stdout + ran.stderr

    err = run([str(binp), str(work / "bad.ts"),
               "--file", str(work / "bad.js"),
               "--format", "esm"], cwd=work)
    assert err.returncode != 0, err.stdout
    assert "Could not resolve" in err.stdout + err.stderr, \
        err.stdout + err.stderr
    print("rolldown version=1.6.0 bundle+minify=node:5 "
          "bad=unresolved")
    print("PASS rolldown official bundle usage (proven "
          "whole, no second bundler authority)")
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
        ok = run_esbuild(bindir / "esbuild", tmp)
        ok = run_rolldown(bindir / "rolldown", tmp) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
