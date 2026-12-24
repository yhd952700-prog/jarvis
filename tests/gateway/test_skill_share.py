"""V3 提前线 D 分片 C：技能分享市场差分测试。

钉住：导出→导入往返等价（文件集/内层包/确定性字节）、篡改包拒绝、
跨 Space 负测、未受信签名者/未声明算法 fail-closed、版本经
packaging 归一、手写 marketplace 面已删除、旧 import 入口不绕过验签
（源码钉住）、前端技能页真入口（源码钉住，不加一级入口）。
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.gateway.skill_share import (
    MANIFEST_NAME,
    SkillShareError,
    build_share_package,
    is_share_package,
    load_or_create_signer,
    signer_fingerprint,
    verify_share_package,
)

ROOT = Path(__file__).resolve().parents[2]
FILES = {
    "SKILL.md": b"---\nname: demo\ndescription: Demo skill.\nversion: 1.2.0\n---\nDo it.\n",
    "scripts/run.py": b"print('hi')\n",
}
MAX = 32 * 1024 * 1024


def _build(signer=None, space="space-a", version="1.2.0", files=None):
    signer = signer or Ed25519PrivateKey.generate()
    blob = build_share_package(
        files or FILES,
        skill_id="demo-skill",
        name="demo",
        version=version,
        space_id=space,
        signer=signer,
        exported_at="2026-12-19T00:00:00+00:00",
    )
    return blob, signer


def _verify(blob, signer, space="space-a", trusted=None):
    return verify_share_package(
        blob,
        expected_space_id=space,
        trusted_fingerprints=(
            trusted
            if trusted is not None
            else {signer_fingerprint(signer.public_key())}
        ),
        max_total_bytes=MAX,
    )


def _rezip(blob, mutate):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries = {n: archive.read(n) for n in archive.namelist()}
    mutate(entries)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return out.getvalue()


def test_round_trip_equivalent_and_deterministic():
    blob, signer = _build()
    again, _ = _build(signer=signer)
    assert again == blob  # Ed25519 确定性签名 + 确定性 zip
    verified = _verify(blob, signer)
    assert verified.files == FILES
    assert verified.manifest["version"] == "1.2.0"
    assert verified.manifest["space_id"] == "space-a"
    with zipfile.ZipFile(io.BytesIO(verified.inner_zip)) as archive:
        assert sorted(archive.namelist()) == [
            "demo-skill/SKILL.md",
            "demo-skill/scripts/run.py",
        ]
        assert archive.read("demo-skill/SKILL.md") == FILES["SKILL.md"]
    assert is_share_package(blob)
    assert not is_share_package(verified.inner_zip)


def test_version_normalized_by_packaging_and_invalid_refused():
    blob, signer = _build(version="v1.2")
    assert _verify(blob, signer).manifest["version"] == "1.2"
    with pytest.raises(SkillShareError):
        _build(version="not-a-version!!")
    with pytest.raises(SkillShareError):
        _build(space="")


def test_tampered_file_refused():
    blob, signer = _build()
    bad = _rezip(blob, lambda e: e.__setitem__(
        "demo-skill/scripts/run.py", b"print('evil')\n"))
    with pytest.raises(SkillShareError, match="篡改|不一致"):
        _verify(bad, signer)


def test_tampered_manifest_refused():
    blob, signer = _build()

    def mutate(entries):
        manifest = json.loads(entries[MANIFEST_NAME])
        manifest["name"] = "evil"
        entries[MANIFEST_NAME] = json.dumps(manifest).encode()

    with pytest.raises(SkillShareError, match="签名"):
        _verify(_rezip(blob, mutate), signer)


def test_extra_or_missing_file_refused():
    blob, signer = _build()
    extra = _rezip(blob, lambda e: e.__setitem__("demo-skill/extra.md", b"x"))
    with pytest.raises(SkillShareError):
        _verify(extra, signer)
    missing = _rezip(blob, lambda e: e.pop("demo-skill/scripts/run.py"))
    with pytest.raises(SkillShareError):
        _verify(missing, signer)


def test_cross_space_refused():
    blob, signer = _build(space="space-a")
    with pytest.raises(SkillShareError, match="Space"):
        _verify(blob, signer, space="space-b")
    with pytest.raises(SkillShareError):
        _verify(blob, signer, space="")


def test_untrusted_signer_and_no_trust_refused():
    blob, signer = _build()
    other = Ed25519PrivateKey.generate()
    with pytest.raises(SkillShareError, match="受信"):
        _verify(blob, signer, trusted={signer_fingerprint(other.public_key())})
    with pytest.raises(SkillShareError, match="受信"):
        _verify(blob, signer, trusted=set())
    # 攻击者自签：签名本身有效，但指纹不受信，仍拒绝。
    forged, _ = _build(signer=other)
    with pytest.raises(SkillShareError, match="受信"):
        _verify(forged, signer)


def test_undeclared_algorithm_refused():
    blob, signer = _build()

    def mutate(entries):
        manifest = json.loads(entries[MANIFEST_NAME])
        del manifest["signer"]["alg"]
        entries[MANIFEST_NAME] = json.dumps(manifest).encode()

    with pytest.raises(SkillShareError, match="算法"):
        _verify(_rezip(blob, mutate), signer)


def test_signer_key_persisted_0600_and_reloaded(tmp_path):
    path = str(tmp_path / "signer.pem")
    first = load_or_create_signer(path)
    second = load_or_create_signer(path)
    assert signer_fingerprint(first.public_key()) == signer_fingerprint(
        second.public_key())
    assert (tmp_path / "signer.pem").stat().st_mode & 0o777 == 0o600


def test_handwritten_marketplace_deleted_sole_authority():
    assert not (ROOT / "src/plugins/marketplace").exists()
    skills_py = (ROOT / "src/gateway/skills.py").read_text(encoding="utf-8")
    assert "export_zip" not in skills_py
    assert "/share/import" in skills_py
    # 旧 import/upgrade 不许绕过验签；分享导入装后未启用走既有路径。
    assert skills_py.count("_reject_share_package_via_plain_path(raw)") == 2
    assert "enabled=False" in skills_py
    install_py = (ROOT / "src/gateway/skill_install.py").read_text(
        encoding="utf-8")
    assert "def export_zip" not in install_py


def test_frontend_skill_page_share_entry_no_new_top_level():
    # ci-cj: 旧 CapabilityCenter 已随 console 整删；ui2 等价面
    # 是 adapter 分享包双通道（导入/导出），无新顶层入口。
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "importSkillSharePackage" in page
    assert "exportSkillSharePackage" in page
    assert "先选择分享包文件" in page
    assert "/v1/skills/share/import" in page
    assert '"/export"' in page and '"space_id"' in page
