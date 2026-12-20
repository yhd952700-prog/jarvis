"""oss-niche-fe: copy-to-clipboard 4.0.2 (MIT) is the sole clipboard
writer in the assist lazy chunk; hand-rolled clipboard branch and the
dead sizeLabel formatter are deleted."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSIST = (ROOT / "frontend/src/workbench/assist-chunk.ts").read_text(
    encoding="utf-8")
LOADER = (ROOT / "frontend/src/workbench/assist-loader.ts").read_text(
    encoding="utf-8")
SESSION = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(
    encoding="utf-8")
FILES = (ROOT / "frontend/src/workbench/files-island.tsx").read_text(
    encoding="utf-8")
PKG = json.loads((ROOT / "frontend/package.json").read_text(
    encoding="utf-8"))


def test_copy_to_clipboard_single_authority():
    assert PKG["dependencies"]["copy-to-clipboard"] == "^4.0.2"
    assert 'import copy from "copy-to-clipboard";' in ASSIST
    assert "export function copyText" in ASSIST
    assert "copyText(text: string): Promise<boolean>;" in LOADER
    assert "mod.copyText(text)" in SESSION
    # Hand-rolled clipboard branch deleted from the island.
    assert "navigator.clipboard" not in SESSION
    # Dead hand-rolled byte formatter deleted (JarvisFormat authority).
    assert "function sizeLabel" not in FILES


def test_assist_chunk_built_and_synced():
    a = (ROOT / "ui2-clean/assets/assist.js").read_bytes()
    b = (ROOT / "ui2-workbench/assets/assist.js").read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    assert b"execCommand" in a
    idx_a = (ROOT / "ui2-clean/index.html").read_bytes()
    idx_b = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert hashlib.md5(idx_a).hexdigest() == hashlib.md5(idx_b).hexdigest()


def test_registration():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "copy-to-clipboard" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: copy-to-clipboard" in registry
    assert (ROOT / "docs/compliance/licenses"
            / "CopyToClipboard-MIT.txt").exists()
