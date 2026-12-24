"""技能签名与权限清单差分测试（V3-V10 前五项之五）。

钉住：jsonschema 清单校验 + permission_center 词表唯一权威、
文件/账号/网络结构化声明、SKILL.md 与 skill.json 同口径解析、
权限清单进 Ed25519 签名面（篡改破签）、高风险装前确认门、
前端真接（源码钉住）。
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.gateway.skill_import import SkillImportError, parse_upload
from src.gateway.skill_manifest import (
    SkillManifestError,
    approval_problems,
    normalize_permission_manifest,
)
from src.gateway.skill_share import (
    MANIFEST_NAME,
    SkillShareError,
    build_share_package,
    signer_fingerprint,
    verify_share_package,
)

ROOT = Path(__file__).resolve().parents[2]
MAX = 32 * 1024 * 1024


def test_structured_files_accounts_network_normalize():
    manifest = normalize_permission_manifest({
        "files": [{"access": "read", "paths": ["workspace/**"]}],
        "accounts": [{"provider": "github"}],
        "network": [{"host": "API.GitHub.com"}],
        "actions": ["filesystem.read"],
    })
    assert manifest["permissions"] == [
        "browser_network.scoped_network",
        "external_mcp.use_authorized_account",
        "filesystem.read",
    ]
    assert manifest["network"][0]["host"] == "api.github.com"
    assert manifest["requires_approval"] == [
        "external_mcp.use_authorized_account"]


def test_unknown_permission_rejected_not_dropped():
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest(["filesystem.read", "root.everything"])
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest({"files": [{"access": "read",
                                                   "paths": ["/etc/passwd"]}]})
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest({"network": [{"host": "https://x.com/a"}]})
    with pytest.raises(SkillManifestError):
        normalize_permission_manifest({"bogus": []})


def test_skill_md_and_json_same_manifest():
    md = parse_upload("SKILL.md", """---
name: demo
description: Demo.
permissions:
  files:
    - access: edit
      paths: ["workspace/out/**"]
  network:
    - host: example.com
---
Do it.
""")
    js = parse_upload("skill.json", json.dumps({
        "name": "demo", "description": "Demo.",
        "permissions": {
            "files": [{"access": "edit", "paths": ["workspace/out/**"]}],
            "network": [{"host": "example.com"}],
        },
    }))
    assert md.permission_manifest == js.permission_manifest
    assert md.permissions == ["browser_network.scoped_network", "filesystem.edit"]
    with pytest.raises(SkillImportError):
        parse_upload("skill.json", json.dumps(
            {"name": "x", "permissions": ["made.up"]}))


def test_high_risk_requires_confirmation():
    manifest = normalize_permission_manifest(
        ["filesystem.read", "computer_terminal.run_script"])
    assert approval_problems(manifest, confirmed=False)
    assert approval_problems(manifest, confirmed=True) == []
    low = normalize_permission_manifest(["filesystem.read"])
    assert approval_problems(low, confirmed=False) == []


def _share(manifest):
    signer = Ed25519PrivateKey.generate()
    blob = build_share_package(
        {"SKILL.md": b"---\nname: demo\nversion: 1.0.0\n---\nDo it.\n"},
        skill_id="demo-skill", name="demo", version="1.0.0",
        space_id="space-a", signer=signer,
        exported_at="2026-12-19T00:00:00+00:00",
        permission_manifest=manifest,
    )
    return blob, signer


def test_permission_manifest_inside_signature():
    manifest = normalize_permission_manifest(["filesystem.read"])
    blob, signer = _share(manifest)
    verified = verify_share_package(
        blob, expected_space_id="space-a",
        trusted_fingerprints={signer_fingerprint(signer.public_key())},
        max_total_bytes=MAX)
    assert verified.manifest["permission_manifest"]["permissions"] == [
        "filesystem.read"]
    # 篡改签名清单里的权限（加删文件权）必破签整包拒绝
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries = {n: archive.read(n) for n in archive.namelist()}
    doc = json.loads(entries[MANIFEST_NAME])
    doc["permission_manifest"]["permissions"].append("filesystem.delete")
    entries[MANIFEST_NAME] = json.dumps(doc).encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    with pytest.raises(SkillShareError):
        verify_share_package(
            out.getvalue(), expected_space_id="space-a",
            trusted_fingerprints={signer_fingerprint(signer.public_key())},
            max_total_bytes=MAX)


def test_frontend_and_install_gate_wired():
    skills = (ROOT / "src/gateway/skills.py").read_text()
    assert "confirm_permissions" in skills
    assert "permission_manifest" in skills
    packages = (ROOT / "src/gateway/skill_packages.py").read_text()
    assert "approval_problems" in packages
    # ci-cj: 旧 CapabilityCenter 已随 console 整删；ui2 等价面
    # 是 adapter 分享包导入通道（confirm_permissions 真发送）。
    # permission_manifest 前端展示在 ui2 无等价面，登记缺口；
    # 后端 manifest 本体仍由上方 skills.py 断言钉住。
    host = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "importSkillSharePackage" in host
    assert 'fd.append("confirm_permissions"' in host
    assert '"/v1/skills/share/import"' in host
