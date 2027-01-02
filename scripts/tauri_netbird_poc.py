"""Batch 26 whole-official POC: tauri + netbird (Actions).

Tauri CLI 2.13.1 (Apache-2.0 OR MIT) scaffolds a minimal
app with the official `tauri init` and builds it with
`tauri build --no-bundle`; the produced binary must exist
and be non-trivial. pywebview stays sole shipped shell.
NetBird client v0.86.1 (BSD-3-Clause; management/signal/
relay/combined are AGPLv3 and excluded -- client binary
only) must report its pinned version and expose the
up/down/status command surface; no mesh is joined (that
needs Hughes's setup key, NOT_VERIFIED here).
"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path


def run(cmd, cwd=None, check=True):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True,
                       text=True, timeout=1500)
    print("+", " ".join(cmd), "rc=", p.returncode)
    print((p.stdout + p.stderr)[-2000:])
    if check and p.returncode != 0:
        raise SystemExit(f"command failed: {cmd}")
    return p


def write_png(path, size=512):
    raw = b"".join(b"\x00" + b"\x20\x60\xc0\xff" * size
                   for _ in range(size))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size,
                                        size, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def main():
    tauri = os.environ["TAURI_BIN"]
    netbird = os.environ["NETBIRD_BIN"]

    out = run([netbird, "version"]).stdout.strip()
    assert "0.86.1" in out, out
    help_out = run([netbird, "--help"]).stdout
    for word in ("up", "down", "status"):
        assert word in help_out, word
    # No daemon/mesh in CI: status must fail closed, never
    # claim a connected mesh.
    st = run([netbird, "status"], check=False)
    assert st.returncode != 0 or "Disconnected" in (
        st.stdout + st.stderr), st.stdout

    ver = run([tauri, "--version"]).stdout.strip()
    assert "2.13.1" in ver, ver
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "dist").mkdir()
        (root / "dist" / "index.html").write_text(
            "<!doctype html><title>poc</title>jarvis-poc")
        run([tauri, "init", "--ci", "--app-name", "poc",
             "--window-title", "poc",
             "--frontend-dist", "../dist",
             "--dev-url", "http://localhost:1420"], cwd=root)
        conf_p = root / "src-tauri" / "tauri.conf.json"
        conf = json.loads(conf_p.read_text())
        conf["identifier"] = "com.jarvis.poc"
        conf["productName"] = "poc"
        conf.setdefault("build", {})["frontendDist"] = "../dist"
        # Static dist is prebuilt; init defaults beforeBuild
        # to `npm run build` (run 53270019437 root cause).
        conf["build"]["beforeBuildCommand"] = ""
        conf["build"]["beforeDevCommand"] = ""
        conf_p.write_text(json.dumps(conf, indent=2))
        icons = root / "src-tauri" / "icons"
        icons.mkdir(exist_ok=True)
        write_png(icons / "icon.png")
        run([tauri, "build", "--no-bundle", "--ci"], cwd=root)
        bins = [p for p in (root / "src-tauri" / "target"
                            / "release").iterdir()
                if p.is_file() and os.access(p, os.X_OK)
                and p.suffix == ""]
        assert bins, "no built binary"
        size = max(p.stat().st_size for p in bins)
        assert size > 1_000_000, size
        lock = (root / "src-tauri" / "Cargo.lock").read_text()
        crate_ver = lock.split('name = "tauri"')[1].split(
            'version = "')[1].split('"')[0]
    print(f"TAURI_NETBIRD_POC tauri_cli=2.13.1 "
          f"tauri_crate={crate_ver} binary_bytes={size} "
          f"netbird=0.86.1 mesh=not-joined")


if __name__ == "__main__":
    sys.exit(main())
