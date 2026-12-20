"""fe-additions: pairing QR (uqr) + fuzzy @mention (fuse.js).

Contract: uqr is the sole QR encoder and fuse.js the sole fuzzy
matcher, both in the lazy assist chunk (never first-screen islands);
pairing QR payload is the existing one-time code text; mention
ranking goes through the chunk with substring fallback only until it
loads; licences declared in NOTICE + oss-registry with full texts.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def test_declared_licensed_dependencies():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert pkg["dependencies"]["uqr"] == "^0.1.3"
    assert pkg["dependencies"]["fuse.js"] == "^7.5.0"
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    assert lock["packages"]["node_modules/uqr"]["version"] == "0.1.3"
    assert lock["packages"]["node_modules/fuse.js"]["version"] == "7.5.0"
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "uqr (MIT License" in notice
    assert "Fuse.js (Apache License 2.0)" in notice
    reg = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "- name: uqr" in reg and "- name: fuse.js" in reg
    assert (ROOT / "docs/compliance/licenses/Uqr-MIT.txt").exists()
    assert (ROOT / "docs/compliance/licenses/FuseJs-Apache-2.0.txt").exists()


def test_assist_chunk_is_sole_authority_and_lazy():
    chunk = (WB / "assist-chunk.ts").read_text(encoding="utf-8")
    assert 'from "uqr"' in chunk and 'from "fuse.js"' in chunk
    assert "pairingQrDataUri" in chunk and "fuzzyRank" in chunk
    for path in WB.glob("*.tsx"):
        src = path.read_text(encoding="utf-8")
        assert 'from "uqr"' not in src, path.name
        assert 'from "fuse.js"' not in src, path.name
    loader = (WB / "assist-loader.ts").read_text(encoding="utf-8")
    assert "assets/assist.js" in loader
    for name in ("settings-island.tsx", "composer-island.tsx"):
        src = (WB / name).read_text(encoding="utf-8")
        assert 'from "./assist-loader"' in src, name
    cfg = (ROOT / "frontend/vite.assist.config.ts").read_text()
    assert "assist-chunk.ts" in cfg and "assist.js" in cfg
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert "vite.assist.config.ts" in pkg["scripts"]["build:islands"]
    for entry in ("ui2-clean", "ui2-workbench"):
        assert (ROOT / entry / "assets/assist.js").exists(), entry


def test_pairing_qr_and_mention_wiring():
    settings = (WB / "settings-island.tsx").read_text(encoding="utf-8")
    assert "PairQr" in settings and "pairingQrDataUri(code)" in settings
    assert "手机扫码读出配对码" in settings
    assert "二维码未加载，手动输入配对码即可" in settings
    composer = (WB / "composer-island.tsx").read_text(encoding="utf-8")
    assert "fuzzyRank(names, q, 8)" in composer
    # Hand substring filter survives only as pre-load fallback.
    assert composer.count("indexOf(q)") == 1
