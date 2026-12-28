"""Signing residual guard (signing-check 2026-12-27).

Probe-proven: explicit sequence downgrade / duplicate-key sequence
reset, artifact traversal+absolute signing, secret fields riding into
the signed manifest, export --out overwriting the private key,
keygen force keeping 0644 + force="false" overwriting, bare-string
versions, local-cert days/SAN garbage, cert==key and key-symlink
overwrite, unconstrained self-signed cert extensions.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import stat
from pathlib import Path

import pytest
from cryptography import x509

from scripts import gen_local_cert as glc

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = REPO_ROOT / "scripts" / "ops" / "sign_release_manifest.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("jarvis_sign_tool_guard", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _manifest(tmp_path: Path, *, seq=None, artifact="app.zip", extra=None, raw=None):
    art = tmp_path / "app.zip"
    art.write_bytes(b"hello-artifact")
    data = {
        "schema": "jarvis.release-manifest/1",
        "channel": "stable",
        "releases": [{
            "version": "0.2.0", "artifact": artifact,
            "sha256": hashlib.sha256(b"hello-artifact").hexdigest(),
            "size": art.stat().st_size,
        }],
    }
    if seq is not None:
        data["sequence"] = seq
    if extra:
        data.update(extra)
    path = tmp_path / "JARVIS_RELEASE.json"
    path.write_text(raw if raw is not None else json.dumps(data), encoding="utf-8")
    return path


def _keys(tool, tmp_path):
    keys = tmp_path / "keys"
    tool.generate_keypair(keys)
    return keys, keys / tool.PRIVATE_FILE_NAME


def test_sequence_never_downgrades_and_dup_keys_rejected(tool, tmp_path):
    _, kp = _keys(tool, tmp_path)
    m = _manifest(tmp_path, seq=10)
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp, sequence=1)
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp, sequence=10)
    assert json.loads(m.read_text())["sequence"] == 10
    raw = json.dumps({
        "schema": "jarvis.release-manifest/1", "channel": "stable",
        "sequence": 99,
        "releases": [{
            "version": "0.2.0", "artifact": "app.zip",
            "sha256": hashlib.sha256(b"hello-artifact").hexdigest(), "size": 14,
        }],
    }).replace('"sequence": 99', '"sequence": 99, "sequence": 1')
    m2 = _manifest(tmp_path, raw=raw)
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m2, kp)
    # garbage existing sequence must not reset to 1
    m3 = _manifest(tmp_path, seq="99")
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m3, kp)


def test_artifact_must_stay_inside_release_dir(tool, tmp_path):
    _, kp = _keys(tool, tmp_path)
    outside = tmp_path / "outside.zip"
    outside.write_bytes(b"hello-artifact")
    rel = tmp_path / "rel"
    rel.mkdir()
    for artifact in ("../outside.zip", str(outside), "/etc/passwd"):
        m = _manifest(rel, artifact=artifact)
        with pytest.raises(tool.SigningError):
            tool.sign_manifest(m, kp)
    # symlink inside pointing outside
    (rel / "link.zip").symlink_to(outside)
    m = _manifest(rel, artifact="link.zip")
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp)


def test_secret_fields_and_garbage_generated_at_not_signed(tool, tmp_path):
    _, kp = _keys(tool, tmp_path)
    m = _manifest(tmp_path, extra={"api_key": "sk-" + "A" * 40})
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp)
    m = _manifest(tmp_path, extra={"generated_at": "banana"})
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp)
    m = _manifest(tmp_path)
    with pytest.raises(tool.SigningError):
        tool.sign_manifest(m, kp, versions="0.2.0")


def test_export_and_keygen_never_destroy_or_expose_private(tool, tmp_path):
    keys, kp = _keys(tool, tmp_path)
    with pytest.raises(tool.SigningError):
        tool.export_public_key(kp, fmt="banana")
    before = kp.read_bytes()
    assert tool.main(["export-public-key", "--key-file", str(kp),
                      "--out", str(kp)]) == 1
    assert kp.read_bytes() == before
    with pytest.raises(tool.SigningError):
        tool.generate_keypair(keys, force="false")
    # force over a world-readable placeholder must tighten to 0600
    keys2 = tmp_path / "keys2"
    keys2.mkdir()
    priv = keys2 / tool.PRIVATE_FILE_NAME
    priv.write_bytes(b"old")
    os.chmod(priv, 0o644)
    tool.generate_keypair(keys2, force=True)
    assert stat.S_IMODE(priv.stat().st_mode) == 0o600
    # key_dir that is a file: neutral SigningError, no traceback type
    f = tmp_path / "afile"
    f.write_text("x")
    with pytest.raises(tool.SigningError):
        tool.generate_keypair(f)


def test_local_cert_rejects_garbage_days_and_sans(tmp_path, monkeypatch):
    monkeypatch.setattr(glc, "lan_ipv4_addresses", lambda: [])
    monkeypatch.setattr(glc, "tailscale_ipv4_addresses", lambda: [])
    c, k = tmp_path / "c.pem", tmp_path / "c.key"
    for days in (0, -1, 100000, True, "365"):
        with pytest.raises(ValueError):
            glc.generate_certificate(c, k, [], days)
    for san in ("*", "*.example.com", "evil.example.com", "bad name",
                "a" * 300, "-bad-.local", "8.8.8.8", "", 123):
        with pytest.raises(ValueError):
            glc.generate_certificate(c, k, [san], 365)
    with pytest.raises(ValueError):
        glc.generate_certificate(c, k, "myhost.local", 365)


def test_local_cert_paths_and_extensions(tmp_path, monkeypatch):
    monkeypatch.setattr(glc, "lan_ipv4_addresses", lambda: [])
    monkeypatch.setattr(glc, "tailscale_ipv4_addresses", lambda: [])
    same = tmp_path / "same.pem"
    with pytest.raises(ValueError):
        glc.generate_certificate(same, same, [], 365)
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    link = tmp_path / "link.key"
    link.symlink_to(victim)
    with pytest.raises(ValueError):
        glc.generate_certificate(tmp_path / "c.pem", link, [], 365)
    assert victim.read_text() == "precious"
    c, k = tmp_path / "c.pem", tmp_path / "sub" / "c.key"
    result = glc.generate_certificate(c, k, ["myhost.local", "192.168.1.5"], 365)
    assert "myhost.local" in result["sans"]
    assert stat.S_IMODE(k.stat().st_mode) == 0o600
    loaded = x509.load_pem_x509_certificate(c.read_bytes())
    basic = loaded.extensions.get_extension_for_class(x509.BasicConstraints)
    assert basic.value.ca is False
    eku = loaded.extensions.get_extension_for_class(x509.ExtendedKeyUsage)
    assert x509.OID_SERVER_AUTH in list(eku.value)
