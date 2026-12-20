"""四安装面一致性（第二十四批 C）：ISS 已闭的覆盖残留/卸载残留/目录护栏，
NSI 与 zip PS1 面必须同口径，否则换安装面升级即残留混跑、卸载留自启。

* 覆盖升级静态清根集：ISS [InstallDelete] = NSI 清根 = PS1 清根
  （console/assets 旧哈希、ui2-workbench 旧件、config 旧配置、
  双引擎三根）；只清双引擎三根时旧前端/config 残留与新版混跑。
* 覆盖残留清理脚本 purge_upgrade_residue：ISS [Run] 调用，PS1
  （zip 复制面 + NSI -SkipCopy 收尾面）必须同样调用，清 pruned 旧件。
* NSI 卸载：停服后关自启、移除自有测试证书、删 HKCU 升级环境值、
  删 ISS 开始菜单组已知快捷方式（同 ISS [UninstallRun]/[Registry]），
  否则卸载后自启指向已删 exe、环境值与组快捷方式成孤儿。
* PS1 目录护栏：显式 -InstallDir/-DataDir 不得绕过 NSI/ISS 护栏
  （盘根/系统树/数据目录树/目录根精确拒绝；数据与程序互为子目录拒绝）。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISS = (ROOT / "installer" / "jarvis.iss").read_text(encoding="utf-8")
NSI = (ROOT / "installer" / "jarvis-setup.nsi").read_text(encoding="utf-8")
PS1 = (ROOT / "Install-Jarvis.ps1").read_text(encoding="utf-8-sig")

# ISS [InstallDelete] 静态清根集（{group} 为 ISS 独有开始菜单组，NSI/PS1
# 无组概念，不在此集；其余程序目录内条目三面必须一致）。
CLEAR_DIRS = [
    "console\\assets",
    "ui2-workbench",
    "config\\production",
    "config\\external_anchor",
    "sidecar",
    "go-engine",
    "runtime-node",
]
CLEAR_FILES = [
    "config\\production.yaml",
    "config\\docker.env",
    "config\\*.lock",
]


def test_iss_installdelete_baseline() -> None:
    for rel in CLEAR_DIRS:
        assert f'Type: filesandordirs; Name: "{{app}}\\{rel}"' in ISS, rel
    for rel in CLEAR_FILES:
        assert f'Type: files; Name: "{{app}}\\{rel}"' in ISS, rel


def test_nsi_overlay_clears_same_set_before_extract() -> None:
    extract = NSI.index('File /r "../dist/Jarvis-${VERSION}/*.*"')
    stop = NSI.index('!insertmacro JarvisStopRunning', NSI.index('Section "Jarvis'))
    for rel in CLEAR_DIRS:
        needle = f'RMDir /r "$INSTDIR\\{rel}"'
        assert needle in NSI, f"NSI 覆盖升级未清 {rel}"
        assert stop < NSI.index(needle) < extract, f"NSI 清 {rel} 须在停服后、解压前"
    for rel in CLEAR_FILES:
        needle = f'Delete "$INSTDIR\\{rel}"'
        assert needle in NSI, f"NSI 覆盖升级未删 {rel}"
        assert stop < NSI.index(needle) < extract, f"NSI 删 {rel} 须在停服后、解压前"


def test_ps1_overlay_clears_same_set_before_copy() -> None:
    # 清根清单以字面数组登记（与 ISS/NSI 同集），复制循环前执行。
    for rel in CLEAR_DIRS + CLEAR_FILES:
        assert f'"{rel}"' in PS1, f"PS1 覆盖升级未清 {rel}"
    clear = PS1.index("OVERLAY-CLEAR-BEGIN")
    copy = PS1.index("Copy-Item -LiteralPath $item.FullName")
    stop = PS1.index("-m src.desktop stop")
    assert stop < clear < copy, "PS1 清根须在停服后、复制前"


def test_ps1_runs_purge_upgrade_residue() -> None:
    # ISS [Run] 同脚本；PS1 两面（zip / NSI -SkipCopy）共用收尾段调用，
    # 须在文件核对通过后、写 data-dir/启动前，失败显性警告不静默。
    assert "purge_upgrade_residue.py" in ISS
    assert "purge_upgrade_residue.py" in PS1, "PS1 未调用覆盖残留清理"
    purge = PS1.index("purge_upgrade_residue.py")
    assert PS1.index("文件核对通过") < purge < PS1.index("data-dir.txt"), (
        "purge 须在核对通过后、写 data-dir 前"
    )
    assert "覆盖残留清理未完全成功" in PS1


def test_nsi_uninstall_disables_autostart_and_removes_owned_cert() -> None:
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    stop = uninstall.index("JarvisStopRunning")
    autostart = uninstall.index("src.desktop autostart disable")
    cert = uninstall.index("trust-jarvis-signing.ps1")
    rmdir = uninstall.index('RMDir /r "$INSTDIR"')
    assert stop < autostart < rmdir, "NSI 卸载须停服→关自启→删树（同 ISS 顺序）"
    assert stop < cert < rmdir, "NSI 卸载须移除自有测试证书后才删树"
    assert "-Action Remove -Yes" in uninstall


def test_nsi_uninstall_removes_upgrade_env_and_group_shortcuts() -> None:
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    for name in (
        "JARVIS_UPGRADE_BACKUP_ROOT",
        "JARVIS_UPGRADE_PUBLIC_KEY",
        "JARVIS_UPGRADE_MANIFEST_URL",
    ):
        assert f'DeleteRegValue HKCU "Environment" "{name}"' in uninstall, name
    # ISS 开始菜单组已知快捷方式逐个删（不整组递归删用户自加件），
    # 组目录空了才 RMDir。
    for lnk in ("Jarvis.lnk", "使用说明.lnk", "卸载 Jarvis.lnk"):
        assert f'Delete "$SMPROGRAMS\\Jarvis\\{lnk}"' in uninstall, lnk
    assert 'RMDir "$SMPROGRAMS\\Jarvis"' in uninstall


def test_ps1_install_dir_guard_parity() -> None:
    # 与 NSI JarvisGuardInstDir 同集：数据目录树/系统树整树拒绝，
    # 程序文件目录根/用户目录根精确拒绝，盘根与非盘符路径拒绝。
    assert "function Assert-SafeInstallDir" in PS1
    for token in (
        '"D:\\JarvisData"',
        "$env:SystemRoot",
        "$env:ProgramFiles",
        "$env:USERPROFILE",
        "$env:LOCALAPPDATA",
        "$env:APPDATA",
        "$env:TEMP",
    ):
        assert token in PS1, f"PS1 护栏缺 {token}"
    # 护栏在停服/清根/复制之前执行（拒绝时零改动）。
    guard_call = PS1.index("Assert-SafeInstallDir $InstallDir")
    assert guard_call < PS1.index("-m src.desktop stop")


def test_ps1_data_and_install_dir_not_nested() -> None:
    # ISS PrepareToInstall：数据目录在程序目录内拒绝；反向（程序装进
    # 数据目录树）NSI 护栏拒绝。PS1 只查相等不够，互为子目录都拒绝。
    assert "function Test-SameOrChildDir" in PS1
    assert re.search(r"Test-SameOrChildDir \$DataDir \$InstallDir", PS1)
    assert re.search(r"Test-SameOrChildDir \$InstallDir \$DataDir", PS1)
