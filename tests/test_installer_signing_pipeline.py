"""E10 签名进流水线：签名+校验步骤与失败即停语义。

真 osslsigncode/真证书的端到端实跑在证据归档里（w6-e10-evidence）；
这里用注入 runner / PATH 桩锁定流水线逻辑：

* 签名成功后必须立即验签，验签输出必须含 ``Signature verification: ok``；
* 无签即停：证书/私钥/工具/待签文件缺失一律 SigningError，不降级；
* 签坏即停：验签非 ok（含签完验不过）一律失败，且不留半成品签名文件；
* 真签替换口：证书/私钥/TSA 全走环境变量，TSA 置空 = 不打时间戳；
* build_release：--sign-installer 与 --skip-nsis 同用直接停。
"""
from __future__ import annotations

import importlib.util
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load(name: str, relpath: str):
    spec = importlib.util.spec_from_file_location(name, REPO / relpath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def signing():
    return _load("e10_installer_signing", "packaging/installer_signing.py")


@pytest.fixture()
def workspace(tmp_path):
    exe = tmp_path / "Jarvis-0.0.0-Setup.exe"
    exe.write_bytes(b"MZ-fixture")
    cert = tmp_path / "cert.cer"
    cert.write_text("fixture-cert", encoding="utf-8")
    key = tmp_path / "key.key"
    key.write_text("fixture-key", encoding="utf-8")
    return exe, cert, key


def _ok_runner(calls):
    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[1] == "sign":
            out = Path(cmd[cmd.index("-out") + 1])
            out.write_bytes(b"MZ-signed")
            return subprocess.CompletedProcess(cmd, 0, stdout="Succeeded\n", stderr="")
        return subprocess.CompletedProcess(
            cmd, 0, stdout="Signature verification: ok\n", stderr=""
        )

    return run


def test_sign_then_verify_ok(signing, workspace, monkeypatch):
    exe, cert, key = workspace
    monkeypatch.setattr(signing.shutil, "which", lambda name: "/usr/bin/osslsigncode")
    calls = []
    record = signing.sign_installer(
        exe, cert=cert, key=key, env={}, runner=_ok_runner(calls)
    )
    assert record["verify"] == "Signature verification: ok"
    assert Path(record["output"]).name == "Jarvis-0.0.0-Setup-signed.exe"
    assert Path(record["output"]).is_file()
    # 原件不被覆盖；默认 TSA 进签名命令；验签带 -CAfile。
    assert exe.read_bytes() == b"MZ-fixture"
    sign_cmd, verify_cmd = calls
    assert "-t" in sign_cmd and signing.DEFAULT_TSA in sign_cmd
    assert verify_cmd[1] == "verify" and "-CAfile" in verify_cmd


def test_tsa_empty_means_no_timestamp(signing, workspace, monkeypatch):
    exe, cert, key = workspace
    monkeypatch.setattr(signing.shutil, "which", lambda name: "/usr/bin/osslsigncode")
    calls = []
    record = signing.sign_installer(
        exe, cert=cert, key=key, env={"JARVIS_SIGN_TSA": ""},
        runner=_ok_runner(calls),
    )
    assert record["tsa"] == "(none)"
    assert "-t" not in calls[0]


def test_missing_cert_or_key_stops(signing, workspace, tmp_path):
    exe, cert, key = workspace
    with pytest.raises(signing.SigningError, match="签名证书不存在"):
        signing.sign_installer(exe, cert=tmp_path / "nope.cer", key=key, env={})
    with pytest.raises(signing.SigningError, match="签名私钥不存在"):
        signing.sign_installer(exe, cert=cert, key=tmp_path / "nope.key", env={})
    # 无签即停：不产出签名文件。
    assert not (tmp_path / "Jarvis-0.0.0-Setup-signed.exe").exists()


def test_missing_tool_stops(signing, workspace, monkeypatch):
    exe, cert, key = workspace
    monkeypatch.setattr(signing.shutil, "which", lambda name: None)
    with pytest.raises(signing.SigningError, match="未安装"):
        signing.sign_installer(exe, cert=cert, key=key, env={})


def test_bad_signature_stops_and_leaves_no_artifact(signing, workspace, monkeypatch):
    exe, cert, key = workspace
    monkeypatch.setattr(signing.shutil, "which", lambda name: "/usr/bin/osslsigncode")

    def run(cmd, **kwargs):
        if cmd[1] == "sign":
            Path(cmd[cmd.index("-out") + 1]).write_bytes(b"MZ-signed")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        return subprocess.CompletedProcess(
            cmd, 1, stdout="", stderr="Signature verification: failed\n"
        )

    with pytest.raises(signing.SigningError, match="验签失败"):
        signing.sign_installer(exe, cert=cert, key=key, env={}, runner=run)
    assert not exe.with_name("Jarvis-0.0.0-Setup-signed.exe").exists()


def test_verify_unsigned_stops(signing, workspace, monkeypatch):
    exe, cert, _key = workspace
    monkeypatch.setattr(signing.shutil, "which", lambda name: "/usr/bin/osslsigncode")

    def run(cmd, **kwargs):
        return subprocess.CompletedProcess(
            cmd, 1, stdout="", stderr="No signature found.\n"
        )

    with pytest.raises(signing.SigningError, match="验签失败"):
        signing.verify_installer(exe, cert=cert, env={}, runner=run)


def test_env_replacement_port(signing, tmp_path):
    env = {
        "JARVIS_SIGN_CERT": str(tmp_path / "real.cer"),
        "JARVIS_SIGN_KEY": str(tmp_path / "real.key"),
        "JARVIS_SIGN_TSA": "http://tsa.example.invalid",
    }
    assert signing.cert_path(env) == tmp_path / "real.cer"
    assert signing.key_path(env) == tmp_path / "real.key"
    assert signing.tsa_url(env) == "http://tsa.example.invalid"
    assert signing.tsa_url({}) == signing.DEFAULT_TSA


def _write_stub(tmp_path: Path, mode: str) -> Path:
    stub_dir = tmp_path / "stub-bin"
    stub_dir.mkdir(exist_ok=True)
    stub = stub_dir / "osslsigncode"
    stub.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "sign" ]; then\n'
        '  out=""; prev=""\n'
        '  for a in "$@"; do if [ "$prev" = "-out" ]; then out="$a"; fi; prev="$a"; done\n'
        '  printf "MZ-signed" > "$out"\n'
        "  exit 0\n"
        "fi\n"
        f'if [ "{mode}" = "ok" ]; then echo "Signature verification: ok"; exit 0; fi\n'
        'echo "Signature verification: failed" >&2; exit 1\n',
        encoding="utf-8",
    )
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    return stub_dir


def test_cli_sign_and_verify_with_stub(signing, workspace, tmp_path, monkeypatch):
    exe, cert, key = workspace
    stub_dir = _write_stub(tmp_path, "ok")
    monkeypatch.setenv("PATH", f"{stub_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("JARVIS_SIGN_CERT", str(cert))
    monkeypatch.setenv("JARVIS_SIGN_KEY", str(key))
    monkeypatch.setenv("JARVIS_SIGN_TSA", "")
    assert signing.main(["sign", str(exe)]) == 0
    signed = exe.with_name("Jarvis-0.0.0-Setup-signed.exe")
    assert signed.is_file()
    assert signing.main(["verify", str(signed)]) == 0


def test_cli_bad_signature_exit_nonzero(signing, workspace, tmp_path, monkeypatch):
    exe, cert, _key = workspace
    stub_dir = _write_stub(tmp_path, "bad")
    monkeypatch.setenv("PATH", f"{stub_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("JARVIS_SIGN_CERT", str(cert))
    assert signing.main(["verify", str(exe)]) == 1


def test_build_release_sign_without_nsis_stops(monkeypatch):
    build_release = _load("e10_build_release", "packaging/build_release.py")
    monkeypatch.delenv("JARVIS_SIGN_INSTALLER", raising=False)
    with pytest.raises(SystemExit, match="无签即停"):
        build_release.main(["--sign-installer", "--skip-nsis"])
