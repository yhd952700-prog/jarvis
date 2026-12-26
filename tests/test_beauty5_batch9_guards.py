"""Beauty5 batch9 guard: dual-entry / runtime-copy drift.

Batch6/7 built islands into ui2-clean/assets but the runtime copy
ui2-workbench/assets was never synced; nothing blocked the merge
(premerge only keyed on ui2-workbench/ changes, sync --check was
not in the batch routine). Batch8 repaired the drift by hand.
Batch9 pins the whole mirror surface so it cannot recur silently:

- index.html, assets/ tree, manifest.webmanifest, icons/ are
  byte-identical between ui2-clean (source) and ui2-workbench
  (runtime copy);
- sw.js precache revisions match every shell file hash, not only
  the index;
- sync-workbench.py honours --assets-src/--assets-dst (it used to
  write the repo runtime assets even for tmp fixtures) and its
  --check reports manifest/icons/sw drift and repairs on sync.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean"
WORK = ROOT / "ui2-workbench"
SYNC = CLEAN / "sync-workbench.py"


def _tree(root: pathlib.Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.md5(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file()
    }


def test_runtime_copy_mirror_surface_identical():
    assert (CLEAN / "index.html").read_bytes() == \
        (WORK / "index.html").read_bytes()
    assert _tree(CLEAN / "assets") == _tree(WORK / "assets"), \
        "assets 漂移：跑 python3 ui2-clean/sync-workbench.py"
    assert (CLEAN / "manifest.webmanifest").read_bytes() == \
        (WORK / "manifest.webmanifest").read_bytes()
    assert _tree(CLEAN / "icons") == _tree(WORK / "icons")


def test_sw_precache_revisions_match_all_shell_files():
    built = dict(re.findall(
        r'url:"([^"]+)",revision:"([0-9a-f]+)"',
        (WORK / "sw.js").read_text(encoding="utf-8")))
    shell = {
        "/ui2/": CLEAN / "index.html",
        "/ui2/index.html": CLEAN / "index.html",
        "/ui2/manifest.webmanifest": WORK / "manifest.webmanifest",
        "/ui2/icons/icon-192.png": WORK / "icons" / "icon-192.png",
        "/ui2/icons/icon-512.png": WORK / "icons" / "icon-512.png",
    }
    for url, path in shell.items():
        expect = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        assert built.get(url) == expect, \
            f"sw.js stale for {url}: run npm run build:sw in frontend/"


def test_sync_script_has_no_duplicate_asset_defaults():
    text = SYNC.read_text(encoding="utf-8")
    assert text.count("DEFAULT_ASSETS_SRC =") == 1
    assert text.count("DEFAULT_ASSETS_DST =") == 1
    # The check/sync paths must use the parsed args, never the
    # module defaults, or tmp fixtures write the repo runtime copy.
    body = text.split("args = parser.parse_args(argv)", 1)[1]
    assert "DEFAULT_ASSETS" not in body


def _fixture(tmp_path: pathlib.Path):
    src_dir = tmp_path / "clean"
    dst_dir = tmp_path / "work"
    (src_dir / "assets").mkdir(parents=True)
    (src_dir / "icons").mkdir()
    dst_dir.mkdir()
    shutil.copyfile(CLEAN / "index.html", src_dir / "index.html")
    shutil.copyfile(CLEAN / "index.html", dst_dir / "index.html")
    (src_dir / "assets" / "chunk.js").write_text("v2", encoding="utf-8")
    (src_dir / "manifest.webmanifest").write_text("{}", encoding="utf-8")
    (src_dir / "icons" / "icon-192.png").write_bytes(b"png192")
    base = [sys.executable, str(SYNC),
            "--src", str(src_dir / "index.html"),
            "--dst", str(dst_dir / "index.html"),
            "--foundation", str(CLEAN / "foundation.inline.js"),
            "--assets-src", str(src_dir / "assets"),
            "--assets-dst", str(dst_dir / "assets")]
    return src_dir, dst_dir, base


def test_sync_check_reports_and_repairs_shell_drift(tmp_path):
    src_dir, dst_dir, base = _fixture(tmp_path)
    # Runtime copy missing assets/manifest/icons: --check must fail
    # naming each surface, and must not write anything.
    out = subprocess.run(base + ["--check"], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode != 0
    for needle in ("assets", "manifest", "icons"):
        assert needle in out.stderr, out.stderr
    assert not (dst_dir / "assets").exists()
    # Sync repairs the tmp runtime copy only.
    out = subprocess.run(base, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    assert (dst_dir / "assets" / "chunk.js").read_text() == "v2"
    assert (dst_dir / "manifest.webmanifest").read_text() == "{}"
    assert (dst_dir / "icons" / "icon-192.png").read_bytes() == b"png192"
    out = subprocess.run(base + ["--check"], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr


def test_sync_check_reports_stale_sw_revision(tmp_path):
    src_dir, dst_dir, base = _fixture(tmp_path)
    out = subprocess.run(base, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
    (dst_dir / "sw.js").write_text(
        'x=[{url:"/ui2/",revision:"0000000000000000"}];',
        encoding="utf-8")
    out = subprocess.run(base + ["--check"], capture_output=True,
                         text=True, timeout=60)
    assert out.returncode != 0
    assert "build:sw" in out.stderr
