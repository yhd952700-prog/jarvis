"""证书处理政策回归（2026-12-15）：安装不静默导入信任，独立工具确认导入。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8-sig")


def test_installer_never_silently_imports_trust():
    iss = read("installer/jarvis.iss")
    assert "addstore" not in iss
    assert "delstore" not in iss
    assert "certutil" not in iss


def test_uninstall_only_removes_owned_via_tool():
    iss = read("installer/jarvis.iss")
    assert "trust-jarvis-signing.ps1" in iss
    assert "-Action Remove -Yes" in iss


def test_tool_shows_details_and_requires_confirmation():
    ps1 = read("signing/trust-jarvis-signing.ps1")
    for token in ("SHA-256", "NotBefore", "NotAfter", "EnhancedKeyUsages",
                  "Confirm-Action", "preExisting", "installedByTool",
                  "HasPrivateKey", "CurrentUser"):
        assert token in ps1, token
    assert "LocalMachine" not in ps1  # 只写当前用户存储


def test_no_private_key_in_signing_dir():
    names = [p.name.lower() for p in (ROOT / "signing").iterdir()]
    assert not any(n.endswith((".pfx", ".key", ".p12")) for n in names)


def test_signing_keeps_digicert_timestamp():
    assert "timestamp.digicert.com" in read("packaging/sign_installer.ps1")
    assert "timestamp.digicert.com" in read("installer/sign-setup.sh")


def test_acceptance_doc_exists():
    doc = read("docs/WINDOWS-SIGNING-ACCEPTANCE.md")
    for token in ("Get-AuthenticodeSignature", "signtool verify /pa /v",
                  "干净", "卸载", "时间戳"):
        assert token in doc, token
