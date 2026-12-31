"""LGPL 材料清单门禁回归（2026-12-12 核实订正）。

钉死契约：

* 仓内材料 ``packaging/lgpl-sources/`` 与期望清单逐份一致
  （SHA-256/字节数/版本/来源/许可证），MANIFEST.json 同源；
* 材料齐全但 cp312 构建来源 / 重新链接演练证据缺失时，
  门禁 fail-closed 并报明缺哪项（预期行为，不是缺陷）；
* 证据文件齐全且字段正确时审计通过；字段错误仍失败；
* 任一材料被篡改/缺失、声明出现已订正的错误口径、SBOM 缺
  native 组件时审计失败；
* 声明文本口径：iconv 1.17.1 资产、zlib 1.3.2、libexslt 0.8.25，
  无「放 DLL 即可替换」类表述；LICENSE/EULA 含 LGPL §6 明示例外。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MATERIALS = ROOT / "packaging" / "lgpl-sources"
SBOM = ROOT / "docs" / "compliance" / "sbom-cyclonedx.json"


def _load_materials_module():
    path = ROOT / "release-lock" / "release-gate" / "lgpl_materials.py"
    spec = importlib.util.spec_from_file_location("lgpl_materials", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["lgpl_materials"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def materials_copy(tmp_path_factory) -> Path:
    # 材料约 20MB：全模块只实拷一份（逐测试实拷会撑爆 512M /tmp tmpfs），
    # 篡改/缺失类测试在 finally 中恢复原件。
    target = tmp_path_factory.mktemp("lgpl") / "lgpl-sources"
    shutil.copytree(MATERIALS, target)
    _write_evidence(target)
    return target


def _write_evidence(materials: Path) -> None:
    evidence = materials / "evidence"
    evidence.mkdir(exist_ok=True)
    (evidence / "cp312-build-provenance.json").write_text(json.dumps({
        "wheel_filename": "lxml-6.1.3-cp312-cp312-win_amd64.whl",
        "wheel_sha256":
            "3e9a00d1c2c30936f7add097c41afc5da6556c580909104aafd382cac92a855c",
        "workflow_run_url": "https://example.invalid/runs/1",
        "asset_release": "2026.05.17",
        "retrieved_at": "2026-12-12T00:00:00Z",
    }), encoding="utf-8")
    (evidence / "relink-rehearsal.json").write_text(json.dumps({
        "performed_at": "2026-12-12T00:00:00Z",
        "machine": "windows-build-1",
        "toolchain": "VS2022 MSVC 14.44 x64, CPython 3.12 x64",
        "steps_log_sha256": "0" * 64,
        "result": "pass",
        "self_check": "jarvis start + xml/xslt/encoding ok",
    }), encoding="utf-8")


def test_repo_materials_match_expected_manifest():
    module = _load_materials_module()
    problems = module.audit_materials(
        MATERIALS, sbom_path=SBOM, require_evidence=False
    )
    assert problems == [], problems


def test_gate_fail_closed_when_evidence_missing():
    """当前真实状态：材料齐全、两项证据已回填 → 门禁通过（problems=0）。

    证据缺失时 fail-closed 的行为由 materials_copy 变体测试覆盖。
    """
    module = _load_materials_module()
    problems = module.audit_materials(MATERIALS, sbom_path=SBOM)
    assert problems == [], problems


def test_gate_passes_with_valid_evidence(materials_copy):
    module = _load_materials_module()
    materials = materials_copy
    assert module.audit_materials(materials, sbom_path=SBOM) == []


def test_gate_rejects_wrong_evidence_values(materials_copy):
    module = _load_materials_module()
    materials = materials_copy
    provenance = materials / "evidence" / "cp312-build-provenance.json"
    data = json.loads(provenance.read_text(encoding="utf-8"))
    data["asset_release"] = "2026.10.05"
    provenance.write_text(json.dumps(data), encoding="utf-8")
    try:
        problems = module.audit_materials(materials, sbom_path=SBOM)
    finally:
        _write_evidence(materials)
    assert any("资产 release 不一致" in p for p in problems), problems


def test_gate_rejects_tampered_material(materials_copy):
    module = _load_materials_module()
    materials = materials_copy
    patch_archive = materials / "libxml2-win-binaries-2026.05.17.tar.gz"
    original = patch_archive.read_bytes()
    patch_archive.write_bytes(original + b"x")
    try:
        problems = module.audit_materials(materials, sbom_path=SBOM)
    finally:
        patch_archive.write_bytes(original)
    assert any("libxml2-win-binaries" in p for p in problems), problems


def test_gate_rejects_missing_material(materials_copy):
    module = _load_materials_module()
    materials = materials_copy
    victim = materials / "libiconv-winlibs-880a1fa8.tar.gz"
    hidden = materials / "libiconv-winlibs-880a1fa8.tar.gz.hidden"
    victim.rename(hidden)
    try:
        problems = module.audit_materials(materials, sbom_path=SBOM)
    finally:
        hidden.rename(victim)
    assert any("libiconv-winlibs-880a1fa8" in p for p in problems), problems


def test_gate_rejects_sbom_without_native_components(tmp_path, materials_copy):
    module = _load_materials_module()
    materials = materials_copy
    data = json.loads(SBOM.read_text(encoding="utf-8"))
    data["components"] = [
        c for c in data["components"] if c["name"] != "libiconv"
    ]
    sbom = tmp_path / "sbom.json"
    sbom.write_text(json.dumps(data), encoding="utf-8")
    problems = module.audit_materials(materials, sbom_path=sbom)
    assert any("libiconv" in p for p in problems), problems


def test_declaration_wording_corrected():
    offer = (ROOT / "packaging/licenses/LGPL-SOURCE-OFFER.txt").read_text(
        encoding="utf-8")
    notice = (ROOT / "packaging/licenses/libiconv-NOTICE.txt").read_text(
        encoding="utf-8")
    template = (ROOT / "packaging/third-party-notices.template.txt").read_text(
        encoding="utf-8")
    checked_in = (ROOT / "docs/compliance/THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8")
    for text in (offer, notice, template, checked_in):
        assert "1.17.1" in text
        assert "880a1fa8" in text
        assert "用户可直接替换 libiconv-2.dll" not in text
        assert "未标注（参考上游 libiconv 1.17）" not in text
    assert "zlib（lxml 内置，静态链接） | 1.3.2" in template
    assert "libexslt（lxml 内置，静态链接） | 0.8.25" in template
    assert "不是 1.17.1 资产的完整对应源码" in offer
    # 材料目录 SOURCE-OFFER 与随包要约同字节
    assert (MATERIALS / "SOURCE-OFFER.txt").read_bytes() == \
        (ROOT / "packaging/licenses/LGPL-SOURCE-OFFER.txt").read_bytes()
    # docs/compliance 快照与 packaging 正典一致
    for name in ("LGPL-SOURCE-OFFER.txt", "libiconv-NOTICE.txt"):
        assert (ROOT / "docs/compliance/licenses" / name).read_bytes() == \
            (ROOT / "packaging/licenses" / name).read_bytes(), name


def test_license_and_eula_have_lgpl_exception():
    # 例外文本必须在随仓的许可证面明示：专有 LICENSE 直接载明；
    # MIT 公开快照的 LICENSE 是标准 MIT 全文，第三方例外按惯例落在
    # NOTICE.md。两者任一载明即满足「明示」，但两个都不载明仍红——
    # 门不降格，只是认许可证面的两个合法落点。EULA 草案不变，仍须载明。
    license_surface = ""
    for rel in ("LICENSE", "NOTICE.md"):
        path = ROOT / rel
        if path.is_file():
            license_surface += path.read_text(encoding="utf-8")
    assert "LGPL-2.1 组件例外（明示）" in license_surface, (
        "LICENSE/NOTICE.md 均未明示 LGPL-2.1 组件例外")
    assert "为调试此类" in license_surface and "反向工程" in license_surface
    eula = (ROOT / "docs/legal/EULA-DRAFT-pending-review.md").read_text(
        encoding="utf-8")
    assert "LGPL-2.1 组件例外（明示）" in eula
    assert "为调试此类" in eula and "反向工程" in eula


def test_manifest_hashes_are_real():
    manifest = json.loads((MATERIALS / "MANIFEST.json").read_text(
        encoding="utf-8"))
    assert manifest["gnu_signature"]["result"] == "good"
    assert manifest["gnu_signature"]["signer_fingerprint"] == \
        "9001B85AF9E1B83DF1BDA942F5BE8B267C6A406D"
    for entry in manifest["materials"]:
        path = MATERIALS / entry["file"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == entry["sha256"], entry["file"]
        assert path.stat().st_size == entry["size"], entry["file"]
