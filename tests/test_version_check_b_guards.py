"""version-check 续批 b 守卫：版本比较/声明残留面 fail-closed。

前批管产品版一致性/钉版与 dataversion 标记，registry-check-b 管
版本注册表，plugin/capability 管形状本体；本批管残留的版本判定：
垃圾版本绝不字符串回落放行、exact 声明真精确、版本目录名垃圾
不崩、技能版本 float/容器绝不强转、分享包格式版本 bool 不冒充。
"""
import io
import json
import zipfile

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.desktop.native_window import _latest_version_name
from src.gateway.skill_import import (
    parse_constraint, parse_strict_version, version_satisfies,
)
from src.gateway.skill_share import (
    MANIFEST_NAME, SkillShareError, build_share_package,
    signer_fingerprint, verify_share_package,
)
from src.kernels.plugin import (
    PluginInfo, PluginRegistry, _check_plugin_kernel_compat, _version_ge,
)

FILES = {"SKILL.md": b"---\nname: demo\ndescription: Demo.\n---\nDo it.\n"}


def _info(compat):
    return PluginInfo("p", "P", "1.0", "k", [], "L1", compat)


def test_version_ge_garbage_never_string_fallback():
    assert _version_ge("10.0", "9.0") is True
    assert _version_ge("2.0.2", "2.0") is True
    for a, b in [("zzz", "2.0.2"), ("2.0.2", "zzz"), ("zzz", "aaa"),
                 (1.2, "1.0"), ("1.2", ["1.0"]), (None, "1.0"), ("", "")]:
        assert _version_ge(a, b) is False, (a, b)


def test_kernel_compat_exact_env_and_bounds_fail_closed(monkeypatch):
    monkeypatch.setenv("JARVIS_KERNEL_VERSION", "zzz")
    assert _check_plugin_kernel_compat(
        _info({"min_kernel_version": "1.0"})) is not None
    monkeypatch.setenv("JARVIS_KERNEL_VERSION", "2.0.2")
    # exact 声明真精确：需要 1.0 的插件在 2.0.2 上不兼容
    assert _check_plugin_kernel_compat(
        _info({"kernel_version": "1.0"})) is not None
    assert _check_plugin_kernel_compat(
        _info({"kernel_version": "2.0.2"})) is None
    assert _check_plugin_kernel_compat(
        _info({"max_kernel_version": "zzz"})) is not None
    assert _check_plugin_kernel_compat(
        _info({"min_kernel_version": "zzz"})) is not None
    assert _check_plugin_kernel_compat(
        _info({"min_kernel_version": 1.0})) is not None
    assert _check_plugin_kernel_compat(
        _info({"min_kernel_version": "2.0"})) is None


def test_discover_garbage_version_bound_reads_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    registry = PluginRegistry(registry_path=str(tmp_path / "plugins"))
    registry.register_plugin(
        name="p1", version="1.0.0", kernel_type="plugin",
        capabilities=[], scope="L1", compatibility={},
        plugin_id="p1",
        module_path="src.plugins.builtin.example_capability_plugin",
    )
    assert registry.discover_plugins(min_version="zzz") == []
    assert registry.discover_plugins(max_version=["9.9"]) == []
    assert len(registry.discover_plugins(min_version="0.9")) == 1


def test_latest_version_name_garbage_never_crashes():
    assert _latest_version_name(["120.0", "99.0", "Setup"]) == "120.0"
    assert _latest_version_name(["².0", "1.0"]) == "1.0"
    assert _latest_version_name([123, None, ["1.0"], "1.0"]) == "1.0"
    assert _latest_version_name(["9" * 5000 + ".0", "1.0"]) == "1.0"
    assert _latest_version_name("120.0") is None
    assert _latest_version_name(None) is None
    assert _latest_version_name([]) is None


def test_skill_version_float_and_container_never_coerced():
    assert parse_strict_version("1.2.0") is not None
    for bad in (1.2, 2, True, ["1.2"], {"v": "1.2"}, None, ""):
        assert parse_strict_version(bad) is None, bad
    assert parse_constraint(">=1.0") is not None
    assert parse_constraint("") is not None
    for bad in ([">=1.0"], 1.2, True, {"c": ">=1.0"}):
        assert parse_constraint(bad) is None, bad
    assert version_satisfies("1.2", ">=1.0") is True
    assert version_satisfies(1.2, ">=1.0") is None
    assert version_satisfies("1.2", [">=1.0"]) is None


def _build(version="1.2.0", requires=""):
    signer = Ed25519PrivateKey.generate()
    blob = build_share_package(
        FILES, skill_id="demo-skill", name="demo", version=version,
        space_id="space-a", signer=signer,
        exported_at="2026-12-27T00:00:00+00:00", requires=requires,
    )
    return blob, signer


def test_share_package_version_shapes_fail_closed():
    blob, signer = _build()
    verified = verify_share_package(
        blob, expected_space_id="space-a",
        trusted_fingerprints={signer_fingerprint(signer.public_key())},
        max_total_bytes=32 * 1024 * 1024,
    )
    assert verified.manifest["version"] == "1.2.0"
    for bad in (1.2, 2, True, ["1.2"], {"token": "sekret"}):
        with pytest.raises(SkillShareError) as exc:
            _build(version=bad)
        assert "sekret" not in str(exc.value)
    with pytest.raises(SkillShareError):
        _build(requires=[">=1.0"])
    # 篡改 format_version 为 bool True 不冒充 1
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        entries = {n: archive.read(n) for n in archive.namelist()}
    manifest = json.loads(entries[MANIFEST_NAME])
    manifest["format_version"] = True
    entries[MANIFEST_NAME] = json.dumps(manifest).encode()
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    with pytest.raises(SkillShareError):
        verify_share_package(
            out.getvalue(), expected_space_id="space-a",
            trusted_fingerprints={signer_fingerprint(signer.public_key())},
            max_total_bytes=32 * 1024 * 1024,
        )
