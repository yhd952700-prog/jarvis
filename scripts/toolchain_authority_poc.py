"""Batch 17 POC: vite + uv toolchain authority faces.

Division ruling (no second authority on either face): vite
5.4.21 (MIT, npm tarball LICENSE.md verbatim, Copyright
(c) 2019-present, VoidZero Inc. and Vite contributors) is
the frontend build authority -- every frontend build:*
script runs vite build, package.json declares ^5.4.10 and
package-lock pins 5.4.21; rolldown stays proven-not-switched
(batch 16).  uv 0.14.0 (MIT OR Apache-2.0, wheel
LICENSE-MIT verbatim Copyright (c) 2025-2026 Astral
Software Inc. / Copyright (c) 2026 OpenAI plus
LICENSE-APACHE; the old Apache-2.0-only registration is
corrected this batch) is the Python package/project
authority for the lock surface (uv.lock, hash-pinned
ci-tools-verify install); pip stays the CI installer of
hash-pinned requirement files, not a second resolver.
Both product single exits (vite_status / uv_status,
entries vite-check / uv-check) stay status-only behind
approval; this POC installs the official packages into a
temp prefix and runs the official binaries only on temp
fixtures it creates.  Exit 0 only if both really run.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.uv_status import uv_status  # noqa: E402
from src.common.vite_status import vite_status  # noqa: E402


def run(args, **kw):
    env = {**os.environ, "UV_PYTHON_DOWNLOADS": "never",
           "UV_PYTHON_PREFERENCE": "only-system",
           "UV_NO_PROGRESS": "1"}
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=600, env=env, **kw)


def run_vite(tmp: Path) -> bool:
    status = vite_status()
    assert status["provider"] == "vite"
    assert status["licence"] == "MIT"
    assert status["pinned_version"] == "5.4.21"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    inst = run(["npm", "install", "--prefix", str(tmp),
                "--no-audit", "--no-fund", "vite@5.4.21"])
    assert inst.returncode == 0, inst.stdout + inst.stderr
    binp = tmp / "node_modules" / ".bin" / "vite"
    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "5.4.21" in ver.stdout, ver.stdout

    work = tmp / "vite-app"
    (work / "src").mkdir(parents=True)
    (work / "index.html").write_text(
        '<script type="module" src="/src/main.ts"></script>\n',
        encoding="utf-8")
    (work / "src" / "lib.ts").write_text(
        "export const add = (a: number, b: number)"
        ": number => a + b;\n", encoding="utf-8")
    (work / "src" / "main.ts").write_text(
        'import { add } from "./lib.ts";\n'
        'console.log("jarvis-vite-poc", add(2, 3));\n',
        encoding="utf-8")
    ok = run([str(binp), "build"], cwd=work)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    dist = work / "dist"
    assert (dist / "index.html").is_file()
    bundles = list((dist / "assets").glob("*.js"))
    assert bundles, list(dist.rglob("*"))
    assert any("jarvis-vite-poc" in b.read_text(
        encoding="utf-8") for b in bundles)

    (work / "src" / "main.ts").write_text(
        'import { nope } from "./missing.ts";\n'
        "console.log(nope);\n", encoding="utf-8")
    err = run([str(binp), "build"], cwd=work)
    assert err.returncode != 0, err.stdout
    print("vite version=5.4.21 build=dist marker="
          "jarvis-vite-poc bad=unresolved")
    print("PASS vite official build usage (frontend "
          "build authority)")
    return True


def _uv_bin(tmp: Path) -> Path:
    import shutil
    found = shutil.which("uv")
    if found:
        ver = run([found, "--version"])
        if ver.returncode == 0 and "0.14.0" in ver.stdout:
            return Path(found)
    target = tmp / "uvpkg"
    inst = run([sys.executable, "-m", "pip", "install",
                "--target", str(target), "--no-deps",
                "uv==0.14.0"])
    assert inst.returncode == 0, inst.stdout + inst.stderr
    return target / "bin" / "uv"


def run_uv(tmp: Path) -> bool:
    status = uv_status()
    assert status["provider"] == "uv"
    assert status["licence"] == "MIT OR Apache-2.0"
    assert status["pinned_version"] == "0.14.0"
    assert status["bundled"] is False
    assert status["runs_code"] is False
    assert status["approval_required"] is True

    binp = _uv_bin(tmp)
    ver = run([str(binp), "--version"])
    assert ver.returncode == 0, ver.stderr
    assert "0.14.0" in ver.stdout, ver.stdout

    proj = tmp / "uv-app"
    init = run([str(binp), "init", "--bare", "--name",
                "uv-poc", str(proj)])
    assert init.returncode == 0, init.stdout + init.stderr
    (proj / "main.py").write_text(
        "print(2 + 3)\n", encoding="utf-8")
    lock = run([str(binp), "lock"], cwd=proj)
    assert lock.returncode == 0, lock.stdout + lock.stderr
    assert (proj / "uv.lock").is_file()
    sync = run([str(binp), "sync", "--python",
                sys.executable], cwd=proj)
    assert sync.returncode == 0, sync.stdout + sync.stderr
    ran = run([str(binp), "run", "--no-sync", "python",
               "main.py"], cwd=proj)
    assert ran.returncode == 0 and ran.stdout.strip() == "5", \
        ran.stdout + ran.stderr
    listed = run([str(binp), "pip", "list", "--python",
                  str(proj / ".venv" / "bin" / "python")],
                 cwd=proj)
    assert listed.returncode == 0, listed.stdout + listed.stderr

    req_in = tmp / "req.in"
    req_in.write_text("packaging==24.2\n", encoding="utf-8")
    comp = run([str(binp), "pip", "compile", str(req_in),
                "--no-header"], cwd=tmp)
    assert comp.returncode == 0, comp.stdout + comp.stderr
    assert "packaging==24.2" in comp.stdout, comp.stdout

    bad = run([str(binp), "pip", "install", "--dry-run",
               "--python",
               str(proj / ".venv" / "bin" / "python"),
               "jarvis-nonexistent-poc-pkg==0.0.0"], cwd=proj)
    assert bad.returncode != 0, bad.stdout
    print("uv version=0.14.0 init+lock+sync+run=5 "
          "pip-list=ok compile=packaging==24.2 bad=unresolved")
    print("PASS uv official project/resolver usage "
          "(Python package authority)")
    return True


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ok = run_vite(tmp)
        ok = run_uv(tmp) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
