"""版本号必须全链一致：2.0.0。

旧包 0.1.0 与本版内容完全不同却同号，升级判定会失效，两份同名包也无法区分。
这条测试把「版本号写在哪些地方」变成可执行断言，避免下次升版只改了一处。
"""

import json
import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

from src.version import APP_VERSION  # noqa: E402


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def test_app_version_is_a_release_number():
    # 0.1.2.1 是四段版本；三段（0.1.2）与四段都算合法发布号。
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:\.\d+)?", APP_VERSION), APP_VERSION
    assert APP_VERSION == "2.0.2"


def test_four_segment_version_compares_newer_than_three():
    """升级器按 packaging.version 比较，0.1.2.1 必须严格大于 0.1.2。"""
    from src.upgrade.versioning import is_newer

    assert is_newer("0.1.2.1", "0.1.2") is True
    assert is_newer("0.1.2", "0.1.2.1") is False


def test_pyproject_version_matches():
    with open(REPO / "pyproject.toml", "rb") as handle:
        assert tomllib.load(handle)["project"]["version"] == APP_VERSION


def test_frontend_package_versions_match():
    assert json.loads(_read(REPO / "console-src" / "package.json"))["version"] == APP_VERSION
    console_lock = json.loads(_read(REPO / "console-src" / "package-lock.json"))
    assert console_lock["version"] == APP_VERSION
    assert console_lock["packages"][""]["version"] == APP_VERSION
    assert json.loads(_read(REPO / "frontend" / "package.json"))["version"] == APP_VERSION
    lock = json.loads(_read(REPO / "frontend" / "package-lock.json"))
    assert lock["version"] == APP_VERSION
    assert lock["packages"][""]["version"] == APP_VERSION


def test_installer_default_version_matches():
    iss = _read(REPO / "installer" / "jarvis.iss")
    matches = re.findall(r'#define AppVersion "([^"]+)"', iss)
    assert matches == [APP_VERSION], matches
    assert f"OutputBaseFilename=Jarvis-Setup-{{#AppVersion}}" in iss


def test_build_script_reads_version_from_src_version():
    """构建脚本不再兜底版本号字面量，只从唯一真源 ``src/version.py`` 取值。"""
    script = _read(REPO / "packaging" / "build_windows_installer.ps1")
    assert 'src\\version.py' in script
    assert "APP_VERSION" in script
    # 任何 `return "x.y.z"` 兜底都会在升版时悄悄漂移，必须不存在。
    assert not re.search(r'return\s+"\d+\.\d+\.\d+"', script)
    # 不能再按固定版本字面量替换，否则 .iss 升版后静默不替换。
    assert "Replace('#define AppVersion \"" not in script
    assert "#define AppVersion \"[^\"]*\"" in script


def test_stage_payload_reads_version_from_src_version():
    """payload 组装同样只认真源，`--version` 缺省值不再写死版本号。"""
    stage = _read(REPO / "packaging" / "stage_payload.py")
    assert 'REPO_ROOT / "src" / "version.py"' in stage
    assert r"APP_VERSION\s*=" in stage
    assert 'add_argument("--version", default=""' in stage


def test_health_endpoints_report_app_version():
    gateway = _read(REPO / "src" / "gateway" / "health.py")
    assert "from ..version import APP_VERSION" in gateway
    assert '"version": APP_VERSION' in gateway
    assert '"version": "2.0.0"' not in gateway

    api = _read(REPO / "src" / "api" / "health_api.py")
    assert "from ..version import APP_VERSION" in api
    assert '"version": APP_VERSION' in api
    assert '"version": "2.0.0"' not in api


def test_launcher_log_records_version():
    launcher = _read(REPO / "scripts" / "launch_installed.py")
    assert "version: {_app_version()}" in launcher
    assert '"pyproject.toml"' in launcher


def test_upgrade_version_reader_prefers_src_version():
    """单一真源：升级检查优先读 src/version.py，而不是另一份投影。

    pyproject.toml / JARVIS_RELEASE.json 只是打包投影；仓库与安装包里
    src/version.py 都在，运行期版本判定必须收敛到这一处。
    """
    from src.upgrade.versioning import read_current_version

    version, source = read_current_version(REPO)
    assert version == APP_VERSION
    assert source == "src/version.py"



def _non_comment_lines(text: str, marker: str) -> list[str]:
    return [
        line for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith(marker)
    ]


def test_nsi_single_version_define_matches():
    """NSI 只留顶端一个 !define VERSION 注入点，其值必须等于真源。"""
    nsi = _read(REPO / "installer" / "jarvis-setup.nsi")
    defines = re.findall(r'!define VERSION "([^"]+)"', nsi)
    assert defines == [APP_VERSION], defines
    statements = [line for line in nsi.splitlines()
                  if re.match(r"\s*!define VERSION \"", line)]
    assert len(statements) == 1, statements


def test_nsi_no_hardcoded_version_outside_define():
    """NSI 非注释行除注入点外不得有任何写死的版本号；路径一律用 ${VERSION} 派生。"""
    nsi = _read(REPO / "installer" / "jarvis-setup.nsi")
    for line in _non_comment_lines(nsi, ";"):
        if "!define VERSION" in line:
            continue
        assert not re.search(r"\d+\.\d+\.\d+", line), line
        assert "dist/Jarvis-" not in line or "dist/Jarvis-${VERSION}" in line, line
    assert 'VIProductVersion "${VERSION}.0"' in nsi
    assert 'OutFile "../dist/Jarvis-${VERSION}-Setup.exe"' in nsi
    assert 'File /r "../dist/Jarvis-${VERSION}/*.*"' in nsi


def test_build_script_replaces_nsi_version_define():
    """构建脚本对 build 目录的 NSI 副本做与 .iss 同款的版本号替换，未命中即失败。"""
    script = _read(REPO / "packaging" / "build_windows_installer.ps1")
    assert "jarvis-setup.nsi" in script
    assert "'!define VERSION \"[^\"]*\"'" in script
    assert "!define VERSION \"' + $Version + '\"'" in script
    assert "jarvis-setup.nsi 里没有 !define VERSION 声明" in script


def test_ps1_reads_version_from_src_version_at_install_time():
    """PS1 安装时读随包 src/version.py，不写死版本号（此前写死 0.8.0 已漂移）。"""
    ps1 = _read(REPO / "Install-Jarvis.ps1")
    assert 'src\\version.py' in ps1
    assert "APP_VERSION" in ps1
    assert not re.search(r'\$Version\s*=\s*"[^"]+"', ps1)
    for line in _non_comment_lines(ps1, "#"):
        assert not re.search(r"\d+\.\d+\.\d+", line), line
        assert "Jarvis-0." not in line and "Jarvis-9." not in line, line


def test_ps1_provenance_uses_placeholders_only():
    """PS1 的构建溯源三项只剩占位，由 injector 在 staging 副本上盖章。"""
    ps1 = _read(REPO / "Install-Jarvis.ps1")
    for holder in ("__REBUILD_HEAD__", "__PACKAGING_HEAD__", "__BUILT_AT__"):
        assert ps1.count(holder) == 1, holder
    assert "2ae9707a" not in ps1 and "02b068fb" not in ps1
    assert '"2026-12-04"' not in ps1


def test_injector_check_passes_on_repo():
    """injector 的 --check 口径与本文件断言一致：仓库源文件即应通过。"""
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, str(REPO / "packaging" / "inject_installer_version.py"), "--check"],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_build_release_help_has_no_stale_nsi_version():
    """Linux 交叉验证入口的帮助文案不得写死 NSI 默认版本（曾漂移为 0.6.0）。"""
    script = _read(REPO / "packaging" / "build_release.py")
    assert not re.search(r"NSI 默认 VERSION \d+\.\d+\.\d+", script)
    assert "NSI 默认 VERSION 与真源一致" in script


def test_openapi_snapshot_version_matches():
    """openapi.yaml 快照的 info.version 必须与真源一致（brand_guard 同口径）。"""
    text = _read(REPO / "openapi.yaml")
    matches = re.findall(r"^  version: (\S+)$", text, flags=re.MULTILINE)
    assert matches == [APP_VERSION], matches
