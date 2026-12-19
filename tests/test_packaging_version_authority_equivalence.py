"""packaging.Version 唯一版本解析/比较权威等价/负测（全球扩展第八批分片B）。

五处手写版本解析/比较收敛到已声明的 packaging（pyproject packaging>=23.0、
锁 26.3、oss-registry used:yes）：skill_import / skill_library /
dual_engine.manifest / kernels.capability / plugins.registry。
各面契约保持：skill 数字点分严格门、不可解析返回 None 不猜；
manifest x.y.z 钉版门；capability 同 major、不可解析不兼容/最低；
plugin 不可解析沿旧 fail-open 文案。补零语义由 Version 承担
（1.2 == 1.2.0），修 plugins list 比较 [1,2] >= [1,2,0] 为 False 的旧缺陷。
"""

from __future__ import annotations

import inspect

import pytest

from src.dual_engine import manifest as dual_manifest
from src.gateway.skill_import import parse_version_parts, version_satisfies
from src.gateway.skill_library import compare_versions
from src.kernels.capability import CapabilityEntry, CapabilityRegistry, CapabilityScope
from src.plugins.registry import PluginRegistry


# ---------------------------------------------------------------- authority pin
def test_no_handwritten_version_parsing_remains():
    import src.gateway.skill_import as skill_import
    import src.gateway.skill_library as skill_library
    import src.kernels.capability as capability
    import src.plugins.registry as plugin_registry

    for module in (skill_import, dual_manifest, capability, plugin_registry):
        source = inspect.getsource(module)
        assert "from packaging.version import" in source, module.__name__
    # skill_library 经 skill_import 严格门委托同一权威，不另引第二解析面
    assert "parse_strict_version" in inspect.getsource(skill_library)
    assert "width = max(len(" not in inspect.getsource(skill_import)
    assert "width = max(len(" not in inspect.getsource(skill_library)
    assert "int(parts[0])" not in inspect.getsource(dual_manifest)
    assert "int(self.version.split" not in inspect.getsource(capability)
    assert "tuple(int(p) for p in parts)" not in inspect.getsource(capability)
    assert "[int(x) for x in" not in inspect.getsource(plugin_registry)


# ---------------------------------------------------------------- skill_import
@pytest.mark.parametrize(
    "value,expected",
    [
        ("1.2.0", (1, 2, 0)),
        ("1.2", (1, 2)),
        ("0.9.10", (0, 9, 10)),
        (" 2.0 ", (2, 0)),
        ("01.02", (1, 2)),
        ("1.2.3.4", (1, 2, 3, 4)),
        ("", None),
        ("   ", None),
        ("1.2a1", None),  # 严格门：预发布后缀不猜，仍拒绝
        ("v1.2", None),
        ("1..2", None),
        ("1.2.", None),
        (".1.2", None),
        ("-1.2", None),
        ("1.2+local", None),
        ("latest", None),
    ],
)
def test_parse_version_parts_contract(value, expected):
    assert parse_version_parts(value) == expected


@pytest.mark.parametrize(
    "installed,constraint,expected",
    [
        ("1.2.0", ">=1.0.0", True),
        ("0.9.0", ">=1.0.0", False),
        ("1.0", ">=1.0.0", True),  # 补零等价
        ("1.0.0", ">=1.0", True),
        ("2.0", ">=1.9.9", True),
        ("1.10.0", ">=1.9.0", True),  # 数值比较非字典序
        ("", ">=1.0.0", None),
        ("1.0.0", "", True),
        ("1.0.0", ">=banana", None),
        ("1.0a1", ">=1.0.0", None),  # 已装版本不可解析不装作满足
    ],
)
def test_version_satisfies_contract(installed, constraint, expected):
    assert version_satisfies(installed, constraint) is expected


@pytest.mark.parametrize(
    "installed,available,expected",
    [
        ("1.0.0", "1.0.0", 0),
        ("1.0", "1.0.0", 0),
        ("1.0.0", "1.1.0", -1),
        ("2.0.0", "1.9.9", 1),
        ("1.10.0", "1.9.0", 1),
        ("", "1.0.0", None),
        ("1.0.0", "", None),
        ("banana", "1.0.0", None),
    ],
)
def test_compare_versions_contract(installed, available, expected):
    assert compare_versions(installed, available) == expected


# ---------------------------------------------------------------- manifest
def _manifest(**overrides):
    base = {
        "schema_version": 1,
        "python": {"version": "3.12.4"},
        "node": {
            "version": "24.24.0",
            "license": "MIT",
            "official_sha256": {"win-x64/node.exe": "a" * 64},
            "shasums_url": "https://nodejs.org/dist/v24.24.0/SHASUMS256.txt",
        },
        "sidecar": {"name": "sidecar", "version": "1.0.0", "entry": "main.js"},
        "upgrade": {
            "order": list(dual_manifest.UPGRADE_ORDER),
            "rollback": {
                "on_health_gate_failure": "restore_previous_manifest",
                "previous_manifest": "prev.json",
            },
            "health_gate": {"checks": ["ready"], "timeout_seconds": 30},
        },
        "authority": {},
        "sbom": {"registration": "compliance/x.json"},
    }
    from src.dual_engine.gate import AUTHORITY_DECLARATION

    base["authority"] = dict(AUTHORITY_DECLARATION)
    base.update(overrides)
    return base


def test_manifest_pinned_versions_contract():
    assert dual_manifest.validate_manifest(_manifest()) == []
    # 范围/浮动/预发布一律拒绝（钉版门不变）
    for bad in (">=3.12", "3.12", "3.12.4rc1", "v3.12.4", "latest", ""):
        errors = dual_manifest.validate_manifest(
            _manifest(python={"version": bad})
        )
        assert any("python.version must be pinned" in e for e in errors), bad
    errors = dual_manifest.validate_manifest(_manifest(python={"version": "3.13.0"}))
    assert any(">=3.12,<3.13" in e for e in errors)
    errors = dual_manifest.validate_manifest(
        _manifest(
            node={
                "version": "24.23.0",
                "license": "MIT",
                "official_sha256": {"win-x64/node.exe": "a" * 64},
            }
        )
    )
    assert any(">=24.24.0,<25" in e for e in errors)
    assert dual_manifest.compatibility_warnings(_manifest()) == []
    warnings = dual_manifest.compatibility_warnings(
        _manifest(node={"version": "24.22.1"})
    )
    assert warnings and "24.24" in warnings[0]


# ---------------------------------------------------------------- capability
def _entry(ver):
    return CapabilityEntry(
        id="c1",
        version=ver,
        namespace="core",
        name="c1",
        description="d",
        scope=CapabilityScope.L3,
        owner="o",
    )


def test_capability_compat_and_latest_contract():
    assert _entry("2.1.0").is_compatible_with(_entry("2.5.0")) is True
    assert _entry("2.1.0").is_compatible_with(_entry("3.0.0")) is False
    assert _entry("banana").is_compatible_with(_entry("1.0.0")) is False
    assert _entry("1.0.0").is_compatible_with(_entry("banana")) is False

    reg = CapabilityRegistry()
    for ver in ("1.9.0", "1.10.0", "1.2.0"):
        reg.register(_entry(ver))
    latest = reg.lookup("c1", "core")
    assert latest is not None and latest.version == "1.10.0"

    reg2 = CapabilityRegistry()
    reg2.register(_entry("banana"))
    reg2.register(_entry("0.1.0"))
    latest2 = reg2.lookup("c1", "core")
    assert latest2 is not None and latest2.version == "0.1.0"  # 不可解析最低


# ---------------------------------------------------------------- plugins
def _plugin_registry(tmp_path, info):
    reg = PluginRegistry(registry_path=str(tmp_path / "reg.json"))
    reg._registry["p1"] = info
    return reg


def test_plugin_compatibility_contract(tmp_path):
    reg = _plugin_registry(
        tmp_path,
        {"minimum_jarvis_version": "1.2.0", "maximum_jarvis_version": "2.0.0"},
    )
    assert reg.check_compatibility("p1", "1.5.0") == (True, "Compatible")
    # 补零等价：旧 list 比较 [1,2] >= [1,2,0] 为 False 的缺陷已修
    assert reg.check_compatibility("p1", "1.2") == (True, "Compatible")
    ok, reason = reg.check_compatibility("p1", "1.0.0")
    assert ok is False and "1.2.0 or newer" in reason
    ok, reason = reg.check_compatibility("p1", "3.0.0")
    assert ok is False and "2.0.0 or older" in reason  # 文案引 maximum 字段
    # 不可解析沿旧 fail-open 文案（不静默改产品语义）
    ok, reason = reg.check_compatibility("p1", "banana")
    assert ok is True and "assuming compatible" in reason
