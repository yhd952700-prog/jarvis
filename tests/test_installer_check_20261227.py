"""installer-check 20261227 guard: signing/inject/payload-clean fail-closed."""
from __future__ import annotations

import base64
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, REPO / "packaging" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


inj = _load("inject_installer_version")
sign = _load("installer_signing")
ver = _load("verify_payload_clean")


def test_stamp_values_cannot_inject_ps1_or_nsi(tmp_path):
    ps1 = (REPO / "Install-Jarvis.ps1").read_text(encoding="utf-8-sig")
    with pytest.raises(SystemExit):
        inj.inject_ps1(ps1, rebuild_head='x"; Remove-Item C:\\; "',
                       packaging_head="bbbbbbb2", built_at="2031-01-02")
    with pytest.raises(SystemExit):
        inj.inject_ps1(ps1, rebuild_head="aaaaaaa1",
                       packaging_head="bbbbbbb2", built_at='2031-01-02"; evil')
    with pytest.raises(SystemExit):
        inj.inject_nsi('!define VERSION "0.0.0"\n', '1.0.0"\n!exec "calc')
    # duplicate / multiline APP_VERSION must not be trusted
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src/version.py").write_text(
        'APP_VERSION="1.0.0"\nAPP_VERSION="9.9.9"\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        inj.read_app_version(repo)
    (repo / "src/version.py").write_text(
        'APP_VERSION = "1.0.0\n!exec calc\n"\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        inj.read_app_version(repo)


def test_upgrade_trust_and_backup_root_shapes():
    good_key = base64.b64encode(b"k" * 32).decode()
    inj.validate_upgrade_trust(good_key, "https://example.com/m.json")
    for key, url in [
        ("AAAA", "https://example.com/m.json"),
        (good_key, "https://user:secretpass@example.com/m.json"),
        (good_key, "https:///m.json"),
        (good_key, "https://example.com/m.json#frag"),
        ("A" * 5000, "https://example.com/m.json"),
    ]:
        with pytest.raises(SystemExit):
            inj.validate_upgrade_trust(key, url)
    for root in [r"D:\..", r"C:\Windows\System32", r"D:\Jarvis%PATH%",
                 "D:\\Jarvis\n"]:
        with pytest.raises(SystemExit):
            inj.validate_upgrade_backup_root(root)
    inj.validate_upgrade_backup_root(r"D:\JarvisBackups")


def test_injector_refuses_overwriting_repo_sources(tmp_path):
    tree = tmp_path / "tree"
    (tree / "src").mkdir(parents=True)
    (tree / "installer").mkdir()
    (tree / "src/version.py").write_text('APP_VERSION = "9.9.9"\n')
    for src, dst in (
        (REPO / "installer/jarvis-setup.nsi", tree / "installer/jarvis-setup.nsi"),
        (REPO / "Install-Jarvis.ps1", tree / "Install-Jarvis.ps1"),
    ):
        dst.write_bytes(src.read_bytes())
    before = (tree / "Install-Jarvis.ps1").read_bytes()
    result = subprocess.run(
        [sys.executable, str(REPO / "packaging/inject_installer_version.py"),
         "--repo-root", str(tree), "--out-dir", str(tree),
         "--rebuild-head", "aaaaaaa1", "--packaging-head", "bbbbbbb2",
         "--built-at", "2031-01-02"],
        capture_output=True, text=True, timeout=60)
    assert result.returncode != 0
    assert (tree / "Install-Jarvis.ps1").read_bytes() == before


def _sign_workspace(tmp_path):
    exe = tmp_path / "a.exe"; exe.write_bytes(b"MZ")
    cert = tmp_path / "c.cer"; cert.write_text("cert")
    key = tmp_path / "k.key"; key.write_text("KEYDATA")
    return exe, cert, key


def test_signing_out_never_clobbers_key_or_preexisting(tmp_path, monkeypatch):
    exe, cert, key = _sign_workspace(tmp_path)
    monkeypatch.setattr(sign.shutil, "which", lambda n: "/usr/bin/osslsigncode")

    def ok(cmd, **kw):
        if cmd[1] == "sign":
            Path(cmd[-1]).write_bytes(b"signed")
        return subprocess.CompletedProcess(
            cmd, 0, stdout="Signature verification: ok\n", stderr="")

    with pytest.raises(sign.SigningError):
        sign.sign_installer(exe, out=key, cert=cert, key=key,
                            env={"JARVIS_SIGN_TSA": ""}, runner=ok)
    assert key.read_text() == "KEYDATA"
    # TSA credentials must not ride into the record / command
    with pytest.raises(sign.SigningError):
        sign.sign_installer(
            exe, cert=cert, key=key,
            env={"JARVIS_SIGN_TSA": "https://u:p@tsa.example/"}, runner=ok)
    # failure must not delete a pre-existing output file
    pre = tmp_path / "pre.exe"; pre.write_bytes(b"ORIGINAL")

    def fail(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 1, stdout="x" * 100000,
                                           stderr="")

    with pytest.raises(sign.SigningError) as exc:
        sign.sign_installer(exe, out=pre, cert=cert, key=key,
                            env={"JARVIS_SIGN_TSA": ""}, runner=fail)
    assert pre.read_bytes() == b"ORIGINAL"
    assert len(str(exc.value)) < 5000
    # garbage env shapes fail closed, no container repr crash
    with pytest.raises(sign.SigningError):
        sign.cert_path({"JARVIS_SIGN_CERT": ["sk-" + "a" * 30]})


def test_verify_requires_exact_ok_line(tmp_path, monkeypatch):
    exe, cert, _key = _sign_workspace(tmp_path)
    monkeypatch.setattr(sign.shutil, "which", lambda n: "/usr/bin/osslsigncode")
    with pytest.raises(sign.SigningError):
        sign.verify_installer(
            exe, cert=cert, env={},
            runner=lambda c, **k: subprocess.CompletedProcess(
                c, 0, stdout="Signature verification: ok-ish FAILED\n",
                stderr=""))


def test_payload_clean_windows_case_symlink_special_prune(tmp_path):
    app = tmp_path / "app"; app.mkdir()
    for rel in ver.REQUIRED_INSTALL_FILES:
        p = app / rel; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
    (app / "DATA").mkdir(); (app / "DATA/secret.txt").write_text("hi")
    (app / "Auth_Secrets.json").write_text("{}")
    (app / ".env.local").write_text("K=1")
    (app / "id_rsa").write_text("-----BEGIN " + "OPENSSH PRIVATE KEY-----")
    (app / "config").mkdir(exist_ok=True)
    (app / "config/DEVELOPMENT.YAML").write_text("x")
    if hasattr(os, "mkfifo"):
        os.mkfifo(app / "pipe")
    outside = tmp_path / "outside.key"; outside.write_text("key")
    (app / "innocent.txt").symlink_to(outside)
    (app / "prune-manifest.json").write_text(
        '{"enabled":"false","paths":"abc","modules":"x"}')
    problems = ver.check(app)
    rels = {rel for _cat, rel in problems}
    cats = {cat for cat, _rel in problems}
    assert "DATA/secret.txt" in rels
    assert "Auth_Secrets.json" in rels
    assert ".env.local" in rels
    assert "id_rsa" in rels
    assert "config/DEVELOPMENT.YAML" in rels
    assert "innocent.txt" in rels
    if hasattr(os, "mkfifo"):
        assert "pipe" in rels
    assert any("剪枝" in c for c in cats)
    # licenses gate must point at packaging/licenses, not repo-root/licenses
    assert any(rel.startswith("licenses/") for rel in rels)
