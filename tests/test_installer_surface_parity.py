"""四安装面一致性（第二十四批 C）：ISS 已闭的覆盖残留/卸载残留/目录护栏，
NSI 与 zip PS1 面必须同口径，否则换安装面升级即残留混跑、卸载留自启。

* 覆盖升级静态清根集：ISS [InstallDelete] = NSI 清根 = PS1 清根
  （console/assets 旧哈希、ui2-workbench 旧件、config 旧配置、
  双引擎三根）；只清双引擎三根时旧前端/config 残留与新版混跑。
* 覆盖残留清理脚本 purge_upgrade_residue：ISS ssPostInstall 调用，PS1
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
    # ISS ssPostInstall 同脚本；PS1 两面（zip / NSI -SkipCopy）共用收尾段调用，
    # 须在文件核对通过后、写 data-dir/启动前，失败显性警告不静默。
    assert "purge_upgrade_residue.py" in ISS
    assert "purge_upgrade_residue.py" in PS1, "PS1 未调用覆盖残留清理"
    purge = PS1.index("purge_upgrade_residue.py")
    assert PS1.index("文件核对通过") < purge < PS1.index("# 5. 写 data-dir.txt"), (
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
    # 组目录空了才 RMDir。70C 起删除集抽 JarvisDeleteKnownLinks
    # 宏、卸载段双 shell 上下文各执行一遍，断言宏体+双调用。
    macro = NSI.split("!macro JarvisDeleteKnownLinks", 1)[1].split(
        "!macroend", 1)[0]
    for lnk in ("Jarvis.lnk", "使用说明.lnk", "卸载 Jarvis.lnk"):
        assert f'Delete "$SMPROGRAMS\\Jarvis\\{lnk}"' in macro, lnk
    assert 'RMDir "$SMPROGRAMS\\Jarvis"' in macro
    assert uninstall.count("!insertmacro JarvisDeleteKnownLinks") == 2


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


# ---- 跨面第二份安装冲突（第二十五批 C）----
# 注册表登记集四面同源：ISS 卸载键 {GUID}_is1 InstallLocation（HKCU/HKLM）
# + LIUHAO GLOBAL\\Jarvis InstallDir（NSI 写 HKLM、zip PS1/ISS 写 HKCU）。
# 任一面发现登记目录存在且与目标不同（或互为子目录）→ 写盘/停服前拒绝
# 零改动；默认目录先沿用登记位置（同目录升级放行），显式异目录才冲突。

ISS_GUID = "8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90"


def test_iss_conflict_reads_cross_face_registration() -> None:
    assert "function CrossFaceInstallDir" in ISS
    cross = ISS[ISS.index("function CrossFaceInstallDir"):]
    cross = cross[: cross.index("\nend;")]
    assert "Software\\LIUHAO GLOBAL\\Jarvis" in cross
    assert "'InstallDir'" in cross
    assert "HKLM" in cross
    assert "HKCU" in cross
    # 沙箱验收用异 AppIdGuid 隔离：跨面读/写只对产品 GUID 生效，
    # 否则验收临时安装会被真实登记挡住、或污染真实登记。
    assert "function IsProductAppId" in ISS
    assert ISS_GUID in ISS
    conflict = ISS[ISS.index("function ConflictingInstallDir"):]
    conflict = conflict[: conflict.index("function PrepareToInstall")]
    assert r"Software\LIUHAO GLOBAL\Jarvis" in conflict, "ISS 冲突检测未读 NSI/zip 登记"
    # 目标与已有安装互为子目录同样冲突：判定是「存在且不同目录」，
    # 嵌套目录天然在内（清根/卸载会连带另一份），同目录才放行。
    assert "IsConflictingDir" in conflict
    assert "not SameDir(Dir, Target)" in ISS


def test_iss_previous_location_adopts_cross_face() -> None:
    prev = ISS[ISS.index("function PreviousInstallLocation"):]
    prev = prev[: prev.index("function CmdParamValue")]
    assert "CrossFaceInstallDir" in prev, (
        "ISS 默认目录未沿用 NSI/zip 登记位置：换面升级会默认装出第二份"
    )


def test_iss_registers_cross_face_and_uninstall_cleans_own() -> None:
    post = ISS[ISS.index("procedure CurStepChanged"):]
    assert "RegWriteStringValue(HKCU, 'Software\\LIUHAO GLOBAL\\Jarvis'" in post
    assert "'InstallDir'" in post
    uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    assert "RegDeleteValue(HKCU, 'Software\\LIUHAO GLOBAL\\Jarvis'" in uninstall
    assert "RegDeleteValue(HKLM, 'Software\\LIUHAO GLOBAL\\Jarvis'" in uninstall


def test_nsi_conflict_check_before_stop_and_extract() -> None:
    assert "!macro JarvisRejectSecondCopy" in NSI
    macro = NSI[NSI.index("!macro JarvisRejectSecondCopy"):]
    macro = macro[: macro.index("!macroend")]
    # 四登记源全读：ISS 卸载键双 hive + LIUHAO InstallDir 双 hive。
    assert f"Uninstall\\{{{ISS_GUID}}}_is1" in macro
    assert '"InstallLocation"' in macro
    assert 'Software\\LIUHAO GLOBAL\\Jarvis' in macro
    assert '"InstallDir"' in macro
    assert "HKCU" in macro
    assert "HKLM" in macro
    section = NSI[NSI.index('Section "Jarvis'):]
    check = section.index("JarvisRejectSecondCopy")
    assert check < section.index("JarvisStopRunning"), "冲突拒绝须在停服前零改动"
    assert check < section.index('File /r "../dist'), "冲突拒绝须在解压前零改动"
    # 目录页改选异目录时也要拦（.onVerifyInstDir），不只静默 /D= 面。
    verify = NSI[NSI.index("Function .onVerifyInstDir"):]
    verify = verify[: verify.index("FunctionEnd")]
    assert "JarvisRejectSecondCopy" in verify


def test_nsi_oninit_adopts_cross_face_before_drive_fallback() -> None:
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[: oninit.index("FunctionEnd")]
    # 无 D 盘回退不得绕过已有登记（旧版先 Return 装出第二份）。
    assert oninit.index("InstallLocation") < oninit.index("GetDriveType")
    assert f"Uninstall\\{{{ISS_GUID}}}_is1" in oninit
    assert 'Software\\LIUHAO GLOBAL\\Jarvis' in oninit


def test_nsi_writes_install_location_and_conditional_uninstall() -> None:
    assert (
        'WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion'
        '\\Uninstall\\Jarvis" "InstallLocation" "$INSTDIR"'
    ) in NSI
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    # 只删指向本目录的登记：登记指向别处（另一份/残留）时不删其入口。
    assert 'DeleteRegValue HKCU "Software\\LIUHAO GLOBAL\\Jarvis" "InstallDir"' in uninstall


def test_ps1_conflict_check_before_stop_clear_copy() -> None:
    assert "function Get-RegisteredInstallDirs" in PS1
    assert "function Assert-NoSecondCopy" in PS1
    getter = PS1[PS1.index("function Get-RegisteredInstallDirs"):]
    getter = getter[: getter.index("function Assert-NoSecondCopy")]
    assert f"Uninstall\\{{{ISS_GUID}}}_is1" in getter
    assert "InstallLocation" in getter
    assert "Software\\LIUHAO GLOBAL\\Jarvis" in getter
    assert "InstallDir" in getter
    assert "HKCU:" in getter
    assert "HKLM:" in getter
    call = PS1.index("Assert-NoSecondCopy $InstallDir")
    assert call < PS1.index("-m src.desktop stop"), "冲突拒绝须在停服前零改动"
    assert call < PS1.index("OVERLAY-CLEAR-BEGIN")
    assert call < PS1.index("Copy-Item -LiteralPath $item.FullName")


def test_ps1_default_adopts_registered_and_registers_itself() -> None:
    # 默认目录沿用登记位置（换面升级不装第二份）；装完写 HKCU 登记，
    # 否则 zip 面对其它三面不可见、第二份检测永远漏它。
    assert "Get-RegisteredInstallDirs" in PS1[PS1.index("# 1. 程序目录"):]
    assert "New-ItemProperty" in PS1 or "Set-ItemProperty" in PS1
    assert "HKCU:\\Software\\LIUHAO GLOBAL\\Jarvis" in PS1
    register = max(PS1.rfind("New-ItemProperty"), PS1.rfind("Set-ItemProperty"))
    assert PS1.index("文件核对通过") < register, "登记须在核对通过后写"


def test_ps1_adopts_existing_data_dir_marker_same_dir() -> None:
    # 同目录换面升级：未显式 -DataDir 时先沿用已有 data-dir.txt /
    # ISS 登记 DataDir，不得用默认 D:\\JarvisData 覆盖自定义数据目录。
    assert "data-dir.txt" in PS1[: PS1.index("Assert-SafeInstallDir $InstallDir")]
    assert "function Get-RegisteredDataDir" in PS1
    assert ".DataDir" in PS1


def test_cross_face_uninstall_removes_other_face_entry_same_dir() -> None:
    # 同目录换面升级后卸载：另一面的卸载登记指向已删目录即孤儿入口，
    # 指向本目录时随卸载清掉，指向别处绝不动。
    uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    assert "Uninstall\\Jarvis" in uninstall
    assert "RegDeleteKeyIncludingSubkeys" in uninstall
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert f"Uninstall\\{{{ISS_GUID}}}_is1" in nsi_uninstall
    assert "DeleteRegKey HKCU" in nsi_uninstall


def test_staging_gate_type_only_escape_builtin_is_not_runtime(
    tmp_path,
) -> None:
    # 暂存面（第二十五批 C 实测）：server.ts 以 import type 引
    # node:net 的 Socket 类型（第二十四批 B 未认证 socket 驱逐），
    # 类型导入运行时擦除、无逃逸面；组装门误拒致暂存探测全链中止。
    # 值导入 node:net 仍须拒绝（真网络逃逸面不放行）。
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "dual_engine_payload",
        ROOT / "packaging" / "dual_engine_payload.py",
    )
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    sidecar = tmp_path / "sidecar"
    (sidecar / "src").mkdir(parents=True)
    (sidecar / "src" / "server.ts").write_text(
        'import type { Socket } from "node:net";\n'
        "export type S = Socket;\n",
        encoding="utf-8",
    )
    assert gate.sidecar_import_problems(sidecar) == []
    (sidecar / "src" / "server.ts").write_text(
        'import net from "node:net";\n'
        "export const s = net.createServer;\n",
        encoding="utf-8",
    )
    problems = gate.sidecar_import_problems(sidecar)
    assert any("node:net" in p for p in problems), problems
    # 混合导入（值 + type）仍是运行时导入，拒绝。
    (sidecar / "src" / "server.ts").write_text(
        'import net, { type Socket } from "node:net";\n'
        "export type S = Socket;\n",
        encoding="utf-8",
    )
    problems = gate.sidecar_import_problems(sidecar)
    assert any("node:net" in p for p in problems), problems


# ---- 写盘前预检 / 升级环境下发 / 并发互斥（第二十六批 C）----
# ISS PrepareToInstall 在写盘前做全套预检（冲突/备份根/MAX_PATH/保留名/
# 可写/数据护栏/空间）后才停服，[Registry] 下发升级环境三值，
# InitializeSetup 持产品互斥。NSI/PS1 此前缺位：zip 源不完整/空间不足/
# 路径过长时先停服清根、复制中途才失败，旧版已被破坏；zip/NSI 装完
# 无 JARVIS_UPGRADE_* 环境，自动升级未配置、备份根未下发（NSI 卸载
# 却删这三值）；并发双装只有 ISS 互斥，NSI/PS1 可与 ISS/彼此竞态清根。

def test_ps1_source_integrity_preflight_before_stop_clear_copy() -> None:
    # 源必备文件+哈希在停服/清根/复制前核完：源缺件（解压不完整/杀毒
    # 隔离）时零改动拒绝，绝不先毁掉正在运行的旧版再报缺文件。
    preflight = PS1.index("源文件预检")
    assert preflight < PS1.index("-m src.desktop stop")
    assert preflight < PS1.index("OVERLAY-CLEAR-BEGIN")
    block = PS1[preflight:PS1.index("-m src.desktop stop")]
    assert "Test-RequiredFiles $SourceDir" in block
    assert "Test-RequiredFileHashes $SourceDir" in block


def test_ps1_preflight_space_length_writable_before_stop() -> None:
    for token in (
        "function Assert-FreeSpaceMB",
        "function Assert-DirWritablePreflight",
        "function Assert-DirNameUsable",
        "function Assert-SafeDataDir",
    ):
        assert token in PS1, token
    stop = PS1.index("-m src.desktop stop")
    # 空间口径与 ISS NEEDED_MB/NEEDED_DATA_MB 同值。
    assert "Assert-FreeSpaceMB $InstallDir 400" in PS1
    assert "Assert-FreeSpaceMB $DataDir 100" in PS1
    assert PS1.index("Assert-FreeSpaceMB $InstallDir 400") < stop
    # 数据目录长度口径与 ISS DATA_REL_MAX/MAX_PATH_LIMIT 同值。
    assert "$DataDir.Length + 1 + 30" in PS1
    assert "259" in PS1
    # 保留设备名与尾点/尾空格段（ISS DirNameIssue 同集）。
    for name in ('"CON"', '"PRN"', '"AUX"', '"NUL"', '"COM1"', '"LPT9"'):
        assert name in PS1, name
    assert PS1.index("Assert-DirNameUsable $InstallDir") < stop
    assert PS1.index("Assert-DirNameUsable $DataDir") < stop
    assert PS1.index("Assert-SafeDataDir $DataDir") < stop
    assert PS1.index("Assert-DirWritablePreflight $InstallDir") < stop
    assert PS1.index("Assert-DirWritablePreflight $DataDir") < stop
    # 数据目录不得落在 Program Files 树（ISS IsProtectedProgramDir）。
    safe_data = PS1[PS1.index("function Assert-SafeDataDir"):]
    safe_data = safe_data[:safe_data.index("\nfunction ", 10)]
    assert "$env:ProgramFiles" in safe_data
    assert "LOCALAPPDATA" in safe_data


def test_ps1_upgrade_env_written_like_iss() -> None:
    # 备份根始终下发（ISS [Registry] 同口径）：数据盘 JarvisBackups，
    # 无可用非系统盘时 LOCALAPPDATA\Jarvis\backups；备份默认落系统盘
    # 且有可用非系统盘时写盘前拒绝（ISS PrepareToInstall 同口径）。
    assert "function Get-UpgradeBackupRoot" in PS1
    assert "JarvisBackups" in PS1
    assert PS1.index("Get-UpgradeBackupRoot $DataDir") < PS1.index(
        "-m src.desktop stop"
    )
    for name in (
        "JARVIS_UPGRADE_BACKUP_ROOT",
        "JARVIS_UPGRADE_PUBLIC_KEY",
        "JARVIS_UPGRADE_MANIFEST_URL",
    ):
        assert name in PS1, name
    assert 'SetEnvironmentVariable' in PS1
    assert '"User"' in PS1
    # 公钥/清单地址只认打包盖章值，未盖章不写占位（ISS 无注入宏同口径）。
    assert "__UPGRADE_PUBLIC_KEY__" in PS1
    assert "__UPGRADE_MANIFEST_URL__" in PS1
    assert PS1.index("文件核对通过") < PS1.rindex("JARVIS_UPGRADE_BACKUP_ROOT")


def test_setup_mutex_cross_face() -> None:
    # 同一产品互斥名三面共用（ISS SETUP_MUTEX_GLOBAL/LOCAL 同名），
    # NSI 持锁调用 PS1 收尾时显式声明已持锁，不自撞。
    mutex = "JarvisSetup-{8F2B9C1E-4C0D-4A57-9D2E-6B1C3A5E7F90}"
    assert "JarvisSetup-{#AppIdGuid}" in ISS
    assert ISS_GUID in ISS
    assert mutex in NSI, "NSI 未持产品安装互斥"
    assert mutex in PS1, "PS1 未持产品安装互斥"
    assert "CreateMutex" in NSI
    assert "System.Threading.Mutex" in PS1
    assert "$SetupMutexHeld" in PS1
    assert "-SetupMutexHeld" in NSI
    # PS1 互斥在停服/清根/复制之前取得（并发第二份零改动拒绝）。
    assert PS1.index("Enter-SetupMutex") < PS1.index("-m src.desktop stop")
    # NSI 互斥在 .onInit 取得（目录页/解压之前；第二十八批 C 抽为
    # 安装/卸载共用宏，CreateMutex 在宏体内）。
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[:oninit.index("FunctionEnd")]
    assert "JarvisAcquireSetupMutex" in oninit
    macro = NSI[NSI.index("!macro JarvisAcquireSetupMutex"):]
    macro = macro[:macro.index("!macroend")]
    assert "CreateMutex" in macro


def test_nsi_preflight_space_length_dirname_before_stop_extract() -> None:
    section = NSI[NSI.index('Section "Jarvis'):]
    stop = section.index("JarvisStopRunning")
    extract = section.index('File /r "../dist')
    assert "DriveSpace" in section
    assert section.index("DriveSpace") < stop < extract
    assert "400" in section[:stop]
    # 路径长：INSTDIR + 1 + 160（ISS MaxPayloadPathLen 默认）<= 259。
    assert "JarvisCheckInstDirLength" in NSI
    assert section.index("JarvisCheckInstDirLength") < stop
    # 保留名/尾点尾空格段检查（ISS DirNameIssue 同集），目录页与
    # Section 双设防（静默 /D= 不走目录页）。
    assert "Function JarvisCheckDirName" in NSI
    for name in ('"CON"', '"PRN"', '"AUX"', '"NUL"', '"COM1"', '"LPT9"'):
        assert name in NSI, name
    verify = NSI[NSI.index("Function .onVerifyInstDir"):]
    verify = verify[:verify.index("FunctionEnd")]
    assert "JarvisCheckDirName" in verify
    assert section.index("JarvisCheckDirName") < stop


def test_inject_upgrade_trust_stamping_validated() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "inject_installer_version",
        ROOT / "packaging" / "inject_installer_version.py",
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    stamped = mod.inject_ps1(
        PS1, rebuild_head="abc1234", packaging_head="def5678",
        built_at="2026-12-20",
        upgrade_public_key="QUJDZA==",
        upgrade_manifest_url="https://example.invalid/manifest.json",
    )
    assert "QUJDZA==" in stamped
    assert "https://example.invalid/manifest.json" in stamped
    assert "__UPGRADE_PUBLIC_KEY__" not in stamped
    # 未盖章（默认）不留占位、不写假值。
    plain = mod.inject_ps1(
        PS1, rebuild_head="abc1234", packaging_head="def5678",
        built_at="2026-12-20",
    )
    assert "__UPGRADE_PUBLIC_KEY__" not in plain
    assert "__UPGRADE_MANIFEST_URL__" not in plain
    # 成对校验：只给一个、非 https、含空白/引号一律拒绝盖章。
    for kwargs in (
        {"upgrade_public_key": "QUJDZA=="},
        {"upgrade_manifest_url": "https://example.invalid/m.json"},
        {"upgrade_public_key": "QUJD ZA==",
         "upgrade_manifest_url": "https://example.invalid/m.json"},
        {"upgrade_public_key": "QUJDZA==",
         "upgrade_manifest_url": "http://example.invalid/m.json"},
    ):
        try:
            mod.inject_ps1(
                PS1, rebuild_head="a", packaging_head="b",
                built_at="2026-12-20", **kwargs,
            )
        except SystemExit:
            pass
        else:
            raise AssertionError(f"应拒绝盖章：{kwargs}")


# ---- NSI 数据目录预检 / 半装卸载入口 / 卸载痕迹（第二十七批 C）----
# 第二十六批剩余明记：NSI 数据目录预检仍由 PS1 收尾面承担（解压后），
# 数据盘空间 NSI 面未预检——数据目录不安全/数据盘满时 NSI 先停服清根
# 解压、收尾 PS1 才拒绝，旧版已毁且半装。且 PS1 数据盘 100MB 检查在
# -SkipCopy 守卫内，NSI 面连收尾都不查。另：NSI WriteUninstaller/登记
# 在收尾 PS1 之后，收尾失败半装无卸载入口；NSI 卸载不清自有数据目录
# 运行痕迹（ISS 清 run/instance.json 等），卸载后留能直接登录的残迹。

def test_ps1_preflight_only_mode_and_data_space_always() -> None:
    assert "[switch]$PreflightOnly" in PS1
    # 数据盘空间全程查（SkipCopy/NSI 面不豁免），程序盘 400 仍只在
    # 复制面查（NSI 面由 DriveSpace 预检）。
    assert PS1.index("Assert-FreeSpaceMB $DataDir 100") < PS1.index(
        "Assert-FreeSpaceMB $InstallDir 400"
    )
    guard = PS1.index("if (-not $SkipCopy) {", PS1.index("Assert-FreeSpaceMB"))
    assert PS1.index("Assert-FreeSpaceMB $DataDir 100") < guard, (
        "数据盘空间检查不得在 -SkipCopy 守卫内"
    )
    # PreflightOnly 在全部写盘前预检后、停服/清根/复制前退出零改动。
    preflight_exit = PS1.index("if ($PreflightOnly)")
    assert PS1.index("Assert-FreeSpaceMB $DataDir 100") < preflight_exit
    assert preflight_exit < PS1.index("-m src.desktop stop")
    assert preflight_exit < PS1.index("OVERLAY-CLEAR-BEGIN")


def test_nsi_data_preflight_via_ps1_before_stop_clear_extract() -> None:
    # NSI 不重实现数据目录解析（marker/注册表/默认三级与 PS1 单一
    # 权威）：把收尾 PS1 + 版本真源临时抽到 $PLUGINSDIR，以
    # -SkipCopy -PreflightOnly -InstallDir $INSTDIR 先跑全套预检，
    # 失败在停服/清根/解压前中止零改动。
    section = NSI[NSI.index('Section "Jarvis'):]
    assert "-PreflightOnly" in section
    assert "$PLUGINSDIR" in section
    assert 'File "../dist/Jarvis-${VERSION}/Install-Jarvis.ps1"' in section
    assert 'File "../dist/Jarvis-${VERSION}/src/version.py"' in section
    preflight = section.index("-PreflightOnly")
    assert preflight < section.index("JarvisStopRunning")
    assert preflight < section.index('RMDir /r "$INSTDIR\\sidecar"')
    assert preflight < section.index('File /r "../dist')
    assert "-SetupMutexHeld" in section[: section.index("JarvisStopRunning")]


def test_nsi_uninstaller_and_registration_before_finish_ps1() -> None:
    # 收尾 PS1 失败时半装必须留卸载入口与跨面登记，否则用户只能手动
    # 删树、其它安装面也检测不到这份半装副本。
    section = NSI[NSI.index('Section "Jarvis'):]
    finish = section.index('-SkipCopy -SetupMutexHeld')
    assert section.index('WriteUninstaller "$INSTDIR\\Uninstall-Jarvis.exe"') < finish
    assert section.index('"InstallDir" "$INSTDIR"') < finish
    assert section.index('"UninstallString"') < finish


def test_nsi_uninstall_cleans_owned_data_traces() -> None:
    # 同 ISS CurUninstallStepChanged：只清本副本自有数据目录（注册表
    # DataDir 且 InstallLocation 指向本目录，或程序目录 data-dir.txt
    # marker）的运行痕迹，数据本体保留；痕迹在删程序树前清。
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert "JarvisCleanDataTraces" in NSI
    for trace in (
        "run\\instance.json",
        "config\\current_url.txt",
        ".jarvis-startup-probe-*",
    ):
        assert trace in NSI, trace
    assert '"DataDir"' in NSI
    assert "data-dir.txt" in uninstall or "data-dir.txt" in NSI
    call = uninstall.index("JarvisCleanDataTraces")
    assert call < uninstall.index('RMDir /r "$INSTDIR"')
    # 停服后才清痕迹（进程在跑时会重写 instance.json）。
    assert uninstall.index("JarvisStopRunning") < call


# ---- 降级守卫 / 环境预检 / 卸载互斥（第二十八批 C）----
# 升级管理器降级须显式 --allow-same-or-downgrade 并做数据形态兼容降级
# （src/upgrade/compat.py），但四安装面覆盖安装不查版本：拿旧 Setup/zip
# 覆盖新版会静默把程序降回去、数据形态留在新版，旧代码读新形态可能
# 损坏或首启失败。NSI/zip 面无架构/OS 预检（ISS 有 x64compatible）：
# 32 位/Win8 机器装完才发现 x64 runtime 与 Node 24 跑不起来。卸载器
# 不持产品安装互斥：安装与卸载可同时竞态写/删同一棵树。

def test_ps1_downgrade_guard_before_stop_and_in_preflight() -> None:
    # 已装版本以程序目录 src/version.py APP_VERSION 为准（与
    # src/upgrade/versioning.py 同一真源）；树残缺读不到时回退登记
    # Version/DisplayVersion（须登记目录指向本目标才认）。已装更新
    # 即在停服/清根/复制前拒绝零改动；同版修复与升级放行。
    assert "function Assert-NotDowngrade" in PS1
    assert "function Compare-AppVersion" in PS1
    guard = PS1[PS1.index("function Assert-NotDowngrade"):]
    guard = guard[: guard.index("\nfunction ", 10)]
    assert "src\\version.py" in guard
    assert "APP_VERSION" in guard
    assert "DisplayVersion" in guard
    assert '"Version"' in guard
    assert "降级" in guard
    call = PS1.index("Assert-NotDowngrade $InstallDir")
    assert call < PS1.index("-m src.desktop stop")
    assert call < PS1.index("OVERLAY-CLEAR-BEGIN")
    # NSI 面经 -PreflightOnly 在解压前同享守卫：调用须在预检退出前。
    assert call < PS1.index("if ($PreflightOnly)")


def test_iss_downgrade_guard_in_prepare_to_install() -> None:
    assert "function InstalledAppVersion" in ISS
    assert "function CompareAppVersion" in ISS
    helper = ISS[ISS.index("function InstalledAppVersion"):]
    helper = helper[: helper.index("function PrepareToInstall")]
    assert "src\\version.py" in helper
    assert "APP_VERSION" in helper
    prepare = ISS[ISS.index("function PrepareToInstall"):]
    prepare = prepare[: prepare.index("procedure CurPageChanged")]
    assert "InstalledAppVersion(Dir)" in prepare
    assert "{#AppVersion}" in prepare
    assert "降级" in prepare
    # 拒绝须在停服 Exec 之前（零改动），静默安装同样走 PrepareToInstall。
    assert prepare.index("InstalledAppVersion(Dir)") < prepare.index(
        "-m src.desktop stop"
    )


def test_environment_guard_arch_and_os_floor() -> None:
    # payload 为 win-x64（ARM64 靠 x64 模拟，同 ISS x64compatible）；
    # Node 24 / Python 3.12 要求 Windows 10 / Server 2016（build
    # 10240）起。PS1 单一权威（zip 直跑 + NSI -PreflightOnly 解压前），
    # ISS 以 MinVersion + ArchitecturesAllowed 同口径。
    assert "function Assert-SupportedEnvironment" in PS1
    env = PS1[PS1.index("function Assert-SupportedEnvironment"):]
    env = env[: env.index("\nfunction ", 10)]
    assert "PROCESSOR_ARCHITEW6432" in env, "32 位 PowerShell 在 x64 上须认 WOW64"
    assert "AMD64" in env
    assert "ARM64" in env
    assert "10240" in env
    assert PS1.rindex("Assert-SupportedEnvironment") < PS1.index(
        "if ($PreflightOnly)"
    )
    assert PS1.rindex("Assert-SupportedEnvironment") < PS1.index(
        "-m src.desktop stop"
    )
    assert "MinVersion=10.0.10240" in ISS
    assert "ArchitecturesAllowed=x64compatible" in ISS


def test_uninstallers_hold_setup_mutex() -> None:
    # 安装/升级与卸载共用同一产品互斥：卸载删树时另一安装不得并发
    # 写同一棵树，反之亦然（第二十六批 C 只闭了安装侧）。
    init_un = ISS[ISS.index("function InitializeUninstall"):]
    init_un = init_un[: init_un.index("function DeleteStartupProbes")]
    assert "AcquireSetupMutex" in init_un, "ISS 卸载器未持产品互斥"
    # NSI 安装/卸载共用同一宏实现（单一实现，不复制两份逻辑）。
    assert "!macro JarvisAcquireSetupMutex" in NSI
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[: oninit.index("FunctionEnd")]
    assert "JarvisAcquireSetupMutex" in oninit
    assert "Function un.onInit" in NSI, "NSI 卸载器无 un.onInit 持互斥"
    uninit = NSI[NSI.index("Function un.onInit"):]
    uninit = uninit[: uninit.index("FunctionEnd")]
    assert "JarvisAcquireSetupMutex" in uninit


# ---- DataDir 跨面登记 / 自启孤儿 / 登记残留（第二十九批 C）----
# zip/NSI 面自定义数据目录此前只记在程序目录 data-dir.txt marker：
# marker 缺失或中文路径在 NSI 面按 ANSI 读乱码时，换面升级沿用不到
# 数据目录（默认目录冒充、用户以为数据丢了），卸载也清不到自有数据
# 目录运行痕迹。ISS 面另有卸载键 DataDir（Unicode），zip/NSI 面没有
# 等价登记。根修：LIUHAO GLOBAL\\Jarvis 登记集扩到 DataDir（PS1 收尾
# 与 ISS ssPostInstall 写，PS1/NSI/ISS 读时须 InstallDir 指向本目标
# 才认，防读到另一份副本的数据目录）。
# 自启孤儿：卸载关自启只走 runtime python 的 autostart disable；
# runtime 缺失/被杀毒隔离/禁用失败时 HKCU Run\\JarvisAIOS 仍指向已删
# 程序树，每次登录报错。根修：产品入口跑完后兜底清扫，只删命令确实
# 指向本安装目录的 Run 值（指向别处绝不动）。
# 登记残留：卸载此前只删 InstallDir，Version/DataDir 留在 LIUHAO 键
# 里成陈旧登记；指向本目录时随卸载一并删。

def test_ps1_registers_and_reads_cross_face_data_dir() -> None:
    # 写：收尾登记 InstallDir/Version 的同一处写 DataDir（核对通过后）。
    register = PS1.index('Set-ItemProperty -Path "HKCU:\\Software\\LIUHAO GLOBAL\\Jarvis" -Name "InstallDir"')
    assert PS1.index("文件核对通过") < register
    block = PS1[register:register + 600]
    assert '-Name "DataDir" -Value $DataDir' in block
    # 读：Get-RegisteredDataDir 在 ISS 卸载键之外也认 LIUHAO 登记，
    # 且 InstallDir 须指向本目标才认 DataDir。
    getter = PS1[PS1.index("function Get-RegisteredDataDir"):]
    getter = getter[:getter.index("\nfunction ", 10)]
    assert "Software\\LIUHAO GLOBAL\\Jarvis" in getter
    assert ".DataDir" in getter
    assert "Test-SameDir" in getter


def test_iss_registers_and_reads_cross_face_data_dir() -> None:
    assert "function CrossFaceDataDir" in ISS
    helper = ISS[ISS.index("function CrossFaceDataDir"):]
    helper = helper[:helper.index("\nend;")]
    assert "Software\\LIUHAO GLOBAL\\Jarvis" in helper
    assert "'DataDir'" in helper
    assert "'InstallDir'" in helper
    assert "RemoveBackslashUnlessRoot" in helper, (
        "读跨面 DataDir 须校验 InstallDir 指向本目标"
    )
    assert "IsProductAppId" in helper, "沙箱异 GUID 不读真实登记"
    # 写：ssPostInstall 跨面登记同处写 DataDir。
    post = ISS[ISS.index("procedure CurStepChanged"):]
    assert "RegWriteStringValue(HKCU, 'Software\\LIUHAO GLOBAL\\Jarvis'" in post
    assert "'DataDir', ResolvedDataDir" in post
    # 读：升级沿用（InitializeSetup）与卸载归属（InitializeUninstall）
    # 都在既有来源之后回落跨面登记。
    init_setup = ISS[ISS.index("function InitializeSetup"):]
    init_setup = init_setup[:init_setup.index("function GetDataDir")]
    assert "CrossFaceDataDir(PrevInstallDir)" in init_setup
    init_un = ISS[ISS.index("function InitializeUninstall"):]
    init_un = init_un[:init_un.index("function DeleteStartupProbes")]
    assert "CrossFaceDataDir(ExpandConstant('{app}'))" in init_un


def test_nsi_uninstall_trace_clean_reads_cross_face_data_dir() -> None:
    # NSI 卸载清痕迹：marker 之前先认 LIUHAO 登记 DataDir（Unicode
    # 原生，中文数据路径不乱码），InstallDir 指向本目录才认。
    clean = NSI[NSI.index("Function un.JarvisCleanDataTraces"):]
    clean = clean[:clean.index("FunctionEnd")]
    assert 'Software\\LIUHAO GLOBAL\\Jarvis' in clean
    assert '"DataDir"' in clean
    assert clean.index('"DataDir"') < clean.index('data-dir.txt'), (
        "跨面登记 DataDir 须在 marker 回落之前读"
    )


def test_uninstall_autostart_orphan_sweep() -> None:
    # NSI：autostart disable 尝试之后、删树之前兜底清扫 Run 值，
    # 只删命令指向 $INSTDIR 的 JarvisAIOS。
    assert "Function un.JarvisCleanAutostartOrphan" in NSI
    sweep = NSI[NSI.index("Function un.JarvisCleanAutostartOrphan"):]
    sweep = sweep[:sweep.index("FunctionEnd")]
    assert r"Software\Microsoft\Windows\CurrentVersion\Run" in sweep
    assert '"JarvisAIOS"' in sweep
    assert 'DeleteRegValue HKCU' in sweep
    assert "$INSTDIR" in sweep
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    call = uninstall.index("JarvisCleanAutostartOrphan")
    assert uninstall.index("autostart disable") < call
    assert call < uninstall.index('RMDir /r "$INSTDIR"')
    # ISS：usPostUninstall 清扫（产品 UninstallRun 已跑完），静默
    # 卸载同样清（清扫须在静默 Exit 之前），只删指向 {app} 的值。
    cur = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    post = cur[cur.index("usPostUninstall"):]
    assert "'JarvisAIOS'" in post
    assert "CurrentVersion\\Run" in post
    assert "RegDeleteValue(HKCU" in post
    assert post.index("'JarvisAIOS'") < post.index("if UninstallSilent then")


def test_uninstall_removes_version_and_data_dir_registration() -> None:
    # ISS：InstallDir 指向本目录时，Version/DataDir 随 InstallDir
    # 一并删（双 hive），不留陈旧登记。
    uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    for value in ("'InstallDir'", "'Version'", "'DataDir'"):
        assert "RegDeleteValue(HKCU, 'Software\\LIUHAO GLOBAL\\Jarvis'," in uninstall
        assert value in uninstall, value
    assert uninstall.count("RegDeleteValue(HKCU, 'Software\\LIUHAO GLOBAL\\Jarvis'") >= 3
    assert uninstall.count("RegDeleteValue(HKLM, 'Software\\LIUHAO GLOBAL\\Jarvis'") >= 3
    # NSI：HKCU 登记指向本目录时三值一并删（HKLM 整键删已覆盖）。
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    for value in ('"InstallDir"', '"Version"', '"DataDir"'):
        assert (
            f'DeleteRegValue HKCU "Software\\LIUHAO GLOBAL\\Jarvis" {value}'
            in nsi_uninstall
        ), value


def test_ps1_start_menu_group_shortcuts_like_iss() -> None:
    """Thirtieth C: ISS [Icons] builds the start-menu Jarvis group
    (help / offline compliance / diagnostics / cert tools /
    uninstall) and NSI uninstall deletes that exact set, but the
    PS1 face (zip install + NSI finish) created only the desktop
    and Programs top-level links -- offline entries missing on
    those faces. PS1 must build the same group, guarding missing
    targets (no signing/ in a zip source tree, uninstall link
    only when an uninstaller actually exists)."""
    group = [
        "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
    ]
    for name in group:
        assert name in PS1, name
        # NSI uninstall already deletes the same group set.
        assert f'$SMPROGRAMS\\Jarvis\\{name}' in NSI, name
    assert 'Join-Path ([Environment]::GetFolderPath("Programs")) "Jarvis"' in PS1
    assert "START-HERE.txt" in PS1
    assert "collect_diagnostics.bat" in PS1
    assert "信任签名证书.cmd" in PS1
    assert "移除测试证书.cmd" in PS1
    assert "Uninstall-Jarvis.exe" in PS1
    assert "unins000.exe" in PS1
    # Missing targets never become broken links.
    assert "if (-not (Test-Path -LiteralPath $entry.Target))" in PS1


def test_ps1_clears_stale_start_menu_group_links_before_rebuild() -> None:
    """Thirty-first C: ISS [InstallDelete] clears the whole
    start-menu group before [Icons] rebuilds it, but the PS1
    face only overwrote the links it creates -- a stale group
    link whose target the new version no longer ships (e.g.
    cert tools absent from a zip source tree, so PS1 skips
    creating them) survived as a broken orphan. PS1 must delete
    the known group link set (same set NSI uninstall deletes)
    before rebuilding, without recursing into user files."""
    group = [
        "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
    ]
    assert "$staleGroupLinks" in PS1
    clear = PS1.index("$staleGroupLinks")
    rebuild = PS1.index("foreach ($entry in $groupLinks)")
    assert clear < rebuild
    for name in group:
        assert PS1.count(name) >= 2, name
    assert "Remove-Item -LiteralPath $staleLink -Force" in PS1


def test_iss_writes_install_info_like_ps1() -> None:
    """Thirty-second C: the PS1 face (zip install + NSI finish)
    writes install-info.json (version / install_dir / data_dir /
    backup_root receipt), but the ISS face never wrote it -- an
    ISS upgrade over a PS1 install left the old receipt standing
    with stale version and directories, and a fresh ISS install
    had no receipt at all. ISS must write the same shape in
    ssPostInstall (JSON-escaped paths) and uninstall must delete
    it like data-dir.txt."""
    assert "install-info.json" in PS1
    assert "install-info.json" in ISS
    assert "JsonEscape" in ISS
    for field in ('"version"', '"install_dir"', '"data_dir"',
                  '"backup_root"'):
        assert field in ISS, field
    assert 'Type: files; Name: "{app}\\install-info.json"' in ISS


def test_iss_uninstall_removes_ps1_top_level_shortcuts() -> None:
    """Thirty-third C: the PS1 face creates top-level Desktop and
    Programs Jarvis.lnk links, and NSI uninstall deletes both,
    but ISS uninstall only removed its own [Icons] entries (the
    Jarvis group, plus the desktop link only when the desktopicon
    task created it). A PS1 install upgraded by ISS then
    uninstalled left the top-level Programs link (and, with the
    desktop task unchecked, the desktop link) as orphans pointing
    at the deleted tree. ISS [UninstallDelete] must delete the
    same top-level pair NSI deletes."""
    assert 'Delete "$DESKTOP\\Jarvis.lnk"' in NSI
    assert 'Delete "$SMPROGRAMS\\Jarvis.lnk"' in NSI
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    assert 'Type: files; Name: "{autodesktop}\\Jarvis.lnk"' in (
        uninstall_delete)
    assert 'Type: files; Name: "{userprograms}\\Jarvis.lnk"' in (
        uninstall_delete)


def test_iss_uninstall_removes_known_group_shortcuts() -> None:
    """Thirty-fourth C: the PS1 face creates the known start-menu
    group link set (Jarvis group, seven links) and NSI uninstall
    deletes that exact set plus the empty group dir, but ISS
    uninstall only removed group links its own [Icons] manifest
    created. An ISS install with no start-menu group over a PS1
    install (or a group name the manifest does not own) left the
    known group links as orphans pointing at the deleted tree.
    ISS [UninstallDelete] must delete the same known set NSI
    deletes, then the group dir only if empty (user-added links
    are preserved)."""
    known = (
        "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
    )
    for name in known:
        assert f'Delete "$SMPROGRAMS\\Jarvis\\{name}"' in NSI, name
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    for name in known:
        assert (
            f'Type: files; Name: "{{userprograms}}\\Jarvis\\{name}"'
            in uninstall_delete
        ), name
    assert 'Type: dirifempty; Name: "{userprograms}\\Jarvis"' in (
        uninstall_delete)



def test_nsi_uninstall_cleans_legacy_default_traces() -> None:
    """Thirty-fifth C: ISS uninstall cleans the legacy-default
    traces (``%LOCALAPPDATA%\\Jarvis\\logs\\bootstrap.log`` +
    ``desktop.json``) when the instance data dir IS the legacy
    default ``%LOCALAPPDATA%\\Jarvis\\data``, but NSI
    un.JarvisCleanDataTraces only deleted instance.json /
    current_url.txt / probes inside the data dir. An NSI install
    on the legacy default left bootstrap.log (stack traces/paths)
    and desktop.json (last data dir) behind after uninstall.
    NSI must delete the same pair under the same condition --
    only when the resolved data dir is the legacy default, never
    another copy's traces."""
    assert "bootstrap.log" in ISS and "desktop.json" in ISS
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    assert 'Delete "$LOCALAPPDATA\\Jarvis\\logs\\bootstrap.log"' in clean
    assert 'Delete "$LOCALAPPDATA\\Jarvis\\desktop.json"' in clean
    assert '"$LOCALAPPDATA\\Jarvis\\data"' in clean



def test_ps1_writes_hklm_datadir_for_nsi_registration() -> None:
    """Thirty-sixth C: NSI writes HKLM LIUHAO InstallDir/Version
    before the PS1 finisher, and NSI uninstall reads HKLM
    LIUHAO DataDir to clean this copy's data traces -- but nobody
    ever wrote HKLM DataDir (PS1/ISS write HKCU only), so that
    branch was dead and a cross-user uninstall (admin HKCU is a
    different hive) left instance.json/current_url.txt/probes
    behind. PS1 must write HKLM DataDir when the HKLM
    registration already points at this install dir (never
    hijack another copy's registration), failure warned not
    blocking like the HKCU registration."""
    assert 'WriteRegStr HKLM "Software\\LIUHAO GLOBAL\\Jarvis" "InstallDir"' in NSI
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    assert 'ReadRegStr $JarvisDataDir HKLM "Software\\LIUHAO GLOBAL\\Jarvis" "DataDir"' in clean
    assert 'Set-ItemProperty -Path "HKLM:\\Software\\LIUHAO GLOBAL\\Jarvis" -Name "DataDir" -Value $DataDir' in PS1
    hklm = PS1.split('Set-ItemProperty -Path "HKLM:', 1)[0].rsplit("try {", 1)[1]
    assert "InstallDir" in hklm and "$InstallDir" in hklm


def test_iss_hklm_datadir_only_for_this_copy() -> None:
    """Thirty-seventh C: ISS wrote HKLM uninstall-key DataDir
    whenever an HKLM InstallLocation merely existed, without
    checking it points at this {app} -- installing a second copy
    hijacked the first copy's registered data dir (its upgrade /
    uninstall then resolved to the wrong data). PS1 got the
    same-dir guard in 36C; ISS must match. Mirror gap: when the
    HKLM LIUHAO registration (NSI surface) points at this {app},
    ISS must also refresh HKLM LIUHAO DataDir, else a later NSI
    cross-user uninstall cleans stale traces."""
    write = ISS.split("RegWriteStringValue(HKCU, UninstallKeyPath, 'DataDir'", 1)[1]
    hklm_uninstall = write.split("IsProductAppId", 1)[0]
    assert "SameDir(HklmDir" in hklm_uninstall
    product = write.split("ProgramFallback", 1)[0]
    marker = "RegWriteStringValue(HKLM, 'Software" + chr(92) + "LIUHAO"
    assert marker in product
    assert "SameDir(HklmDir" in product.split(marker, 1)[0]



def test_iss_registered_datadir_only_for_this_copy() -> None:
    """Thirty-eighth C: ISS RegisteredDataDir read HKCU/HKLM
    uninstall-key DataDir with no InstallLocation same-dir check
    -- another copy's registered data dir could be adopted on
    upgrade or mistaken for this copy's on uninstall. PS1
    Get-RegisteredDataDir has required InstallLocation to point
    at the target since 29C; ISS must match, per hive."""
    body = ISS.split("function RegisteredDataDir", 1)[1].split(
        "\nend;", 1)[0]
    assert "InstallLocation" in body
    assert body.count("InstallLocation") >= 2  # HKCU and HKLM
    assert "RemoveBackslashUnlessRoot" in body
    # Callers pass the copy they mean: previous install dir on
    # upgrade, {app} on uninstall.
    assert "RegisteredDataDir(PrevInstallDir)" in ISS
    assert "RegisteredDataDir(ExpandConstant('{app}'))" in ISS


def test_nsi_hklm_liuhao_uninstall_only_for_this_copy() -> None:
    """Thirty-ninth C: NSI uninstall deleted the whole HKLM
    LIUHAO registration key when InstallDir was empty -- an
    empty InstallDir beside a residual DataDir/Version (another
    copy's partial registration) was wiped whole. ISS deletes
    the three values only when InstallDir points at {app}, per
    hive, and NSI HKCU already matches; NSI HKLM must match:
    same-dir only, values not the whole key."""
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    hklm = uninstall.split(
        'ReadRegStr $R0 HKLM "Software\\LIUHAO GLOBAL\\Jarvis" '
        '"InstallDir"', 1)[1]
    assert 'DeleteRegKey HKLM "Software\\LIUHAO GLOBAL\\Jarvis"' not in hklm
    # Scope to the native LIUHAO block: the 77C legacy 32-bit-view
    # cleanup after it legitimately empty-checks the separate
    # Uninstall\\Jarvis key (40C shape), not this LIUHAO key.
    assert '$R0 == ""' not in hklm.split("SetRegView 32", 1)[0]
    for value in ("InstallDir", "Version", "DataDir"):
        assert (
            f'DeleteRegValue HKLM "Software\\LIUHAO GLOBAL\\Jarvis" '
            f'"{value}"' in hklm
        ), value


def test_nsi_hklm_uninstall_key_only_for_this_copy() -> None:
    """Fortieth C: NSI uninstall deleted the whole HKLM
    Uninstall\\Jarvis key when InstallLocation was empty -- an
    empty InstallLocation beside a residual UninstallString
    pointing at another copy was wiped whole (39C fixed the
    same shape for HKLM LIUHAO; ISS deletes this key only when
    InstallLocation points at {app}). Old registrations without
    InstallLocation are still cleaned when their
    UninstallString points at this copy's uninstaller; empty
    InstallLocation alone is not evidence of ownership."""
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    segment = uninstall.split(
        'ReadRegStr $R0 HKLM "Software\\Microsoft\\Windows'
        '\\CurrentVersion\\Uninstall\\Jarvis" '
        '"InstallLocation"', 1)[1].split(
        'ReadRegStr $R0 HKCU "Software\\Microsoft', 1)[0]
    assert '${OrIf} $R0 == ""' not in segment
    assert '"UninstallString"' in segment
    assert "$INSTDIR\\Uninstall-Jarvis.exe" in segment
    assert (
        'DeleteRegKey HKLM "Software\\Microsoft\\Windows'
        '\\CurrentVersion\\Uninstall\\Jarvis"' in segment
    )


def test_iss_hklm_uninstall_key_empty_location_uninstall_string() -> None:
    """Forty-first C: ISS cross-surface cleanup deletes the HKLM
    Uninstall\\Jarvis key only when InstallLocation points at
    {app}; an old registration with empty/missing InstallLocation
    whose UninstallString points at this copy's uninstaller was
    left as an orphan entry after uninstall (40C fixed the NSI
    side of this exact shape). Empty InstallLocation alone is
    still not ownership evidence: delete only when the
    UninstallString points at {app}\\Uninstall-Jarvis.exe."""
    segment = ISS.split(
        "CrossRegDir := '';\n"
        "      if RegQueryStringValue(HKLM,\n"
        "           'Software\\Microsoft\\Windows\\CurrentVersion"
        "\\Uninstall\\Jarvis',", 1)[1].split(
        "HadCompliance :=", 1)[0]
    assert "'UninstallString'" in segment
    assert "Uninstall-Jarvis.exe" in segment
    assert "RegDeleteKeyIncludingSubkeys(HKLM," in segment


def test_nsi_iss_uninstall_keys_empty_location_uninstall_string() -> None:
    """Forty-second C: NSI uninstall cleans the ISS _is1 keys
    (HKCU + HKLM) only when InstallLocation points at $INSTDIR;
    an old registration with empty/missing InstallLocation whose
    UninstallString points at this copy's ISS uninstaller
    (unins000.exe) was left as an orphan entry after uninstall
    (40C/41C fixed this exact shape for Uninstall\\Jarvis on both
    surfaces). Empty InstallLocation alone is still not ownership
    evidence: delete only when the UninstallString points at
    $INSTDIR\\unins000.exe."""
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    segment = uninstall.split(
        'ReadRegStr $R0 HKCU "Software\\Microsoft\\Windows'
        '\\CurrentVersion\\Uninstall\\{8F2B9C1E', 1)[1].split(
        'ReadRegStr $R0 HKLM "Software\\LIUHAO GLOBAL', 1)[0]
    assert segment.count('"UninstallString"') == 2
    assert segment.count("$INSTDIR\\unins000.exe") >= 2
    assert segment.count("DeleteRegKey HKCU") == 2
    assert segment.count("DeleteRegKey HKLM") == 2


def test_second_copy_guard_covers_nsi_uninstall_key_all_faces() -> None:
    """Forty-third C: the second-copy guard on all three faces
    (NSI JarvisRejectSecondCopy, ISS ConflictingInstallDir, PS1
    Get-RegisteredInstallDirs) checked the ISS _is1
    InstallLocation (HKCU/HKLM) and LIUHAO InstallDir (HKLM/HKCU)
    but never the NSIS face's own HKLM Uninstall\\Jarvis
    InstallLocation. With the LIUHAO registration gone (partial
    uninstall / manual cleanup) and Uninstall\\Jarvis still
    pointing at an existing other copy, a second install was
    allowed and overwrote that copy's uninstall entry, orphaning
    it. All three guards must include that registration."""
    nsi_guard = NSI.split("!macro JarvisRejectSecondCopy", 1)[1].split(
        "!macroend", 1)[0]
    assert (
        'JarvisCheckRegistered HKLM "Software\\Microsoft\\Windows'
        '\\CurrentVersion\\Uninstall\\Jarvis" "InstallLocation"'
        in nsi_guard)
    iss_guard = ISS.split(
        "function ConflictingInstallDir", 1)[1].split(
        "{ 降级守卫", 1)[0]
    assert (
        "'Software\\Microsoft\\Windows\\CurrentVersion"
        "\\Uninstall\\Jarvis',\n         'InstallLocation'"
        in iss_guard)
    ps1_guard = PS1.split(
        "function Get-RegisteredInstallDirs", 1)[1].split(
        "function Get-RegisteredDataDir", 1)[0]
    assert (
        '@("HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion'
        '\\Uninstall\\Jarvis", "InstallLocation")'
        in ps1_guard)


def test_adopt_registered_dir_covers_nsi_uninstall_key() -> None:
    """Forty-fourth C: the second-copy guard covers the NSIS
    HKLM Uninstall\\Jarvis InstallLocation on all faces (43C), and
    PS1's registered-dir list (guard + adoption) includes it, but
    the NSI .onInit adoption (JarvisAdoptIfValid set) and the ISS
    PreviousInstallLocation/CrossFaceInstallDir never read it.
    With the LIUHAO and _is1 registrations gone and
    Uninstall\\Jarvis still pointing at an existing copy, the
    default target did not adopt that copy and the 43C guard then
    rejected every other directory -- the upgrade was stuck.
    Both adoption surfaces must include that registration."""
    nsi_init = NSI.split("Function .onInit", 1)[1].split(
        "FunctionEnd", 1)[0]
    assert (
        'JarvisAdoptIfValid HKLM "Software\\Microsoft\\Windows'
        '\\CurrentVersion\\Uninstall\\Jarvis" "InstallLocation"'
        in nsi_init)
    iss_prev = ISS.split(
        "function PreviousInstallLocation", 1)[1].split(
        "{ 读命令行", 1)[0]
    iss_cross = ISS.split(
        "function CrossFaceInstallDir", 1)[1].split(
        "{ 跨面登记的数据目录", 1)[0]
    assert (
        "'Software\\Microsoft\\Windows\\CurrentVersion"
        "\\Uninstall\\Jarvis'" in iss_prev + iss_cross)


def test_iss_uninstall_cleans_is1_both_hives_same_dir() -> None:
    """Forty-fifth C: the NSI uninstall cleans the ISS _is1 key in
    both hives when it points at this directory (42C empty-
    InstallLocation UninstallString guard included), but the ISS
    uninstall cross-face cleanup only cleared the LIUHAO dual-hive
    registration and the NSI Uninstall\\Jarvis key, relying on
    Inno to delete its own hive's _is1. With _is1 registered in
    both hives pointing at this copy (per-user + all-users
    installs of the same directory), uninstalling left the other
    hive's entry orphaned at the deleted directory. The ISS
    usPostUninstall cleanup must clear both _is1 hives under the
    same same-dir / UninstallString guard, never a key pointing
    elsewhere."""
    post = ISS.split("if CurUninstallStep = usPostUninstall", 1)[1]
    assert "CleanIs1UninstallKey(HKCU)" in post
    assert "CleanIs1UninstallKey(HKLM)" in post
    helper = ISS.split("procedure CleanIs1UninstallKey", 1)[1].split(
        "procedure CurUninstallStepChanged", 1)[0]
    assert "UninstallKeyPath" in helper
    assert "unins000.exe" in helper
    assert "RegDeleteKeyIncludingSubkeys" in helper
    assert "SameDir" in helper


def test_ps1_compare_app_version_strict_like_iss() -> None:
    """Forty-sixth C: PS1 Compare-AppVersion parsed a numeric
    prefix ('2.0.3rc1' -> 2.0.3, '2.0.2.4.5' -> first four
    segments, leading space allowed), while ISS
    CompareAppVersion is strict (trailing junk -> -2, never
    blocks a repair reinstall). The same installed tree could
    be refused as a downgrade by the zip/NSI face and allowed
    by the ISS face. PS1 must full-match like ISS: 1-4 numeric
    segments and nothing else."""
    guard = PS1[PS1.index("function Compare-AppVersion"):]
    guard = guard[: guard.index("function Assert-NotDowngrade")]
    assert r"'^(\d+(?:\.\d+){0,3})\z'" in guard
    assert r"^\s*(\d+" not in guard


def test_version_compare_empty_trailing_dot_overflow_strict() -> None:
    """Forty-seventh C: ISS CompareAppVersion parsed '' as
    0.0.0.0 and '2.0.' as 2.0.0 (VersionSegmentAt treated a
    missing segment as zero and consumed the trailing dot),
    and a segment over 2^31 wrapped the 32-bit Integer
    negative -- while PS1 Compare-AppVersion rejects ''/'2.0.'
    (strict full match, 46C) but throws on a huge segment
    ([int] conversion). The same installed tree could be
    refused as a downgrade on one face, allowed on another, or
    crash the zip face. All faces: empty / trailing dot /
    over-range segment is unparseable (-2 / $null, never blocks
    a repair reinstall), never a wrapped or thrown verdict."""
    iss_guard = ISS[ISS.index("function VersionSegmentAt"):]
    iss_guard = iss_guard[: iss_guard.index("function RegisteredVersionFor")]
    assert "Length(Left) = 0" in iss_guard
    assert "214748364" in iss_guard  # segment overflow cap
    ps1_guard = PS1[PS1.index("function Compare-AppVersion"):]
    ps1_guard = ps1_guard[: ps1_guard.index("function Assert-NotDowngrade")]
    assert "2147483647" in ps1_guard
    assert "[int]$_" not in ps1_guard



def test_ps1_compare_app_version_trailing_newline_strict() -> None:
    """Forty-eighth C: PS1 Compare-AppVersion anchored with $
    which in .NET also matches before a trailing newline, so
    '2.0\\n' parsed on the zip/NSI face (downgrade refused)
    while ISS CompareAppVersion strictly returns -2 (allowed).
    PS1 must anchor the true end of string (\\z) like ISS."""
    guard = PS1[PS1.index("function Compare-AppVersion"):]
    guard = guard[: guard.index("function Assert-NotDowngrade")]
    assert r"'^(\d+(?:\.\d+){0,3})\z'" in guard


def test_app_version_read_line_anchored_both_quotes() -> None:
    """Forty-ninth C: ISS InstalledAppVersion used a bare
    Pos('APP_VERSION') -- a comment/docstring mentioning
    APP_VERSION before the assignment made the downgrade guard
    read the wrong version, while PS1/Python versioning anchor
    at line start. PS1/ISS also only accepted double quotes
    while src/upgrade/versioning.py accepts single or double.
    All installer faces must line-anchor and accept both."""
    helper = ISS[ISS.index("function InstalledAppVersion"):]
    helper = helper[: helper.index("function PrepareToInstall")]
    # Chr(10) spelling: the merged installer compile fix
    # replaced the #10 literal (same line-anchor semantics).
    assert "Chr(10) + 'APP_VERSION'" in helper
    assert "Pos('APP_VERSION', Raw)" not in helper
    assert PS1.count('\'^APP_VERSION\\s*=\\s*["\'\']([^"\'\']+)["\'\']\'') == 2


def test_app_version_readers_both_quotes_line_anchored_all_faces(tmp_path) -> None:
    """Fiftieth C: 49C widened the runtime faces (PS1/ISS) to
    line-anchored single-or-double quotes like versioning.py,
    but the build/self-upgrade/acceptance readers stayed
    double-quote-only -- inject_installer_version VERSION_RE,
    build_windows_installer Resolve-Version,
    src/selfupgrade/install.py installed_version,
    install_lifecycle_e2e, release-pipeline -- and brand_guard
    app_version / package-frozen were not even line-anchored
    (a comment mentioning APP_VERSION = "x" first wins).
    A single-quoted src/version.py (valid Python, accepted by
    every runtime face) broke ISS/NSI version injection and
    self-upgrade version verification. Every APP_VERSION
    reader must line-anchor and accept both quotes."""
    both = r"""^APP_VERSION\s*=\s*[\"']([^\"']+)[\"']"""
    faces = [
        "packaging/inject_installer_version.py",
        "packaging/build_windows_installer.ps1",
        "packaging/brand_guard.py",
        "src/selfupgrade/install.py",
        "scripts/acceptance/install_lifecycle_e2e.ps1",
        "scripts/release/package-frozen.ps1",
        "scripts/release/release-pipeline.ps1",
    ]
    for rel in faces:
        text = (ROOT / rel).read_text(encoding="utf-8-sig").replace("\\", "").replace("''", "'")
        assert both.replace("\\", "") in text, rel
        assert 'APP_VERSIONs*=s*"' not in text, rel
    # Functional: single-quoted assignment after a comment that
    # mentions a double-quoted APP_VERSION must read the real one.
    import importlib.util
    import sys

    fixture = '# APP_VERSION = "9.9.9" (old)\nAPP_VERSION = \'2.0.2\'\n'
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "version.py").write_text(fixture, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        "inject_installer_version", ROOT / "packaging" / "inject_installer_version.py")
    inject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inject)
    assert inject.read_app_version(tmp_path) == "2.0.2"
    sys.path.insert(0, str(ROOT))
    try:
        from src.selfupgrade.install import installed_version
    finally:
        sys.path.pop(0)
    assert installed_version(tmp_path) == "2.0.2"


def test_backup_root_priority_all_faces(tmp_path) -> None:
    """Fifty-first C: ISS GetBackupRoot priority is explicit
    /BACKUPS= > build-stamped -UpgradeBackupRoot macro >
    derived <data-drive>\\JarvisBackups, and the stamped value
    is written to HKCU JARVIS_UPGRADE_BACKUP_ROOT. The zip/NSI
    PS1 face had neither an explicit parameter nor a stamped
    placeholder: a cross-face upgrade over an ISS install with
    a custom backup root silently re-derived the default and
    overwrote the env value, orphaning existing backups.
    PS1 must honour -BackupRoot > stamped
    __UPGRADE_BACKUP_ROOT__ > derived, in preflight (NSI
    -PreflightOnly shares it), and the staging injector must
    stamp/validate the placeholder like the trust anchors."""
    assert "{param:BACKUPS|}" in ISS
    assert "#ifdef UpgradeBackupRoot" in ISS
    assert "[string]$BackupRoot" in PS1
    assert PS1.count("__UPGRADE_BACKUP_ROOT__") == 1
    helper = PS1[PS1.index("function Get-UpgradeBackupRoot"):]
    helper = helper[: helper.index("function Enter-SetupMutex")]
    # Explicit parameter wins over the stamped build value,
    # which wins over derivation; both are validated as an
    # absolute drive path before any write (preflight).
    assert helper.index("$script:BackupRootOverride") < helper.index(
        "$script:StampedBackupRoot")
    assert helper.index("$script:StampedBackupRoot") < helper.index(
        "JarvisBackups")
    assert r"'^[A-Za-z]:\\'" in helper
    # Functional: the staging injector stamps a custom root
    # into the PS1 copy and rejects a relative one.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "inject_installer_version",
        ROOT / "packaging" / "inject_installer_version.py")
    inject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inject)
    stamped = inject.inject_ps1(
        PS1, rebuild_head="aaaaaaa1", packaging_head="bbbbbbb2",
        built_at="2031-01-02", upgrade_backup_root=r"E:\JarvisBackups")
    assert r'"E:\JarvisBackups"' in stamped
    assert "__UPGRADE_BACKUP_ROOT__" not in stamped
    try:
        inject.inject_ps1(
            PS1, rebuild_head="aaaaaaa1", packaging_head="bbbbbbb2",
            built_at="2031-01-02", upgrade_backup_root=r"relative\backups")
    except SystemExit:
        pass
    else:
        raise AssertionError("relative backup root must be rejected")


def test_cert_trust_copy_consistent_across_surfaces() -> None:
    """Certificate copy must match the 2026-12-15 policy on every
    user-facing install surface: install never auto-imports trust;
    only the standalone tool, after showing the SHA-256 fingerprint
    and explicit confirmation, imports into the current-user store.
    ISS welcome (both branches), NSI welcome and the zip PS1
    completion message must all say so; no surface may promise
    automatic import or that prompts stop after install."""
    before = (ROOT / "installer/assets/BEFORE-INSTALL.txt").read_text(
        encoding="utf-8")
    stage = (ROOT / "packaging/stage_payload.py").read_text(encoding="utf-8")
    build = (ROOT / "packaging/build_windows_installer.ps1").read_text(
        encoding="utf-8-sig")
    guide = (ROOT / "docs/END-USER-GUIDE.md").read_text(encoding="utf-8")
    surfaces = {"ISS": ISS, "NSI": NSI, "PS1": PS1, "BEFORE": before,
                "stage": stage, "build": build, "guide": guide}
    for name, text in surfaces.items():
        for bad in ("会自动把签名证书导入", "无需单独装证书",
                    "升级不再弹此提示", "自签名与自动信任"):
            assert bad not in text, f"{name} still promises {bad}"
    # ISS welcome: both data-dir branches carry the policy sentence.
    assert ISS.count("安装不会自动导入签名证书") >= 2
    assert ISS.count("测试证书工具（安装信任）") >= 3  # welcome x2 + icon
    # NSI welcome and zip PS1 completion: same guidance, not silence.
    welcome = NSI[NSI.index("MUI_WELCOMEPAGE_TEXT"):]
    welcome = welcome[:welcome.index("\n")]
    assert "不会自动导入" in welcome, welcome
    assert "指纹" in welcome, welcome
    done = PS1[PS1.index('Write-Host "安装完成。"'):]
    assert "不会自动导入" in done
    assert "测试证书工具（安装信任）" in done
    assert "指纹" in done
    assert "确认" in done
    # Guide must name the real signer, not the retired subject.
    assert "CN=LIUHAO GLOBAL" in guide
    assert "CN=贾维斯, O=Jarvis" not in guide


def test_nsi_data_backups_cli_and_silent_nolaunch() -> None:
    """Explicit data/backup dirs and silent launch must match ISS/zip.

    ISS accepts /DATA= and /BACKUPS= (CmdParamValue) and its launch
    entry is skipifsilent; zip PS1 accepts -DataDir/-BackupRoot and
    -NoLaunch.  NSI previously parsed neither /DATA= nor /BACKUPS=
    (silent NSI installs could not choose a data dir at all, and a
    stamped backup root could not be overridden per install) and
    always ran the finish PS1 without -NoLaunch, so /S silent
    installs still popped the tray/wizard GUI.  NSI must parse both
    options and forward them to BOTH the preflight and finish PS1
    calls (preflight-only forwarding would validate one dir and
    install into another), and silent mode must add -NoLaunch.
    """
    assert "CmdParamValue('/DATA')" in ISS
    assert "{param:BACKUPS|}" in ISS
    assert "[string]$DataDir" in PS1
    assert "[string]$BackupRoot" in PS1
    assert "skipifsilent" in ISS
    # NSI parses both options from its command line.
    assert '${GetOptions} $CMDLINE "/DATA="' in NSI
    assert '${GetOptions} $CMDLINE "/BACKUPS="' in NSI
    # Forwarded to preflight AND finish PS1 invocations alike: the
    # arg-builder variables appear in both nsExec command lines.
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line and "Install-Jarvis.ps1" in line]
    assert len(calls) == 2, calls
    for line in calls:
        assert "$JarvisDataArg" in line, line
        assert "$JarvisBackupArg" in line, line
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1 and "$JarvisLaunchArg" in finish[0], finish
    assert '-DataDir "$JarvisDataDirOpt"' in NSI
    assert '-BackupRoot "$JarvisBackupRootOpt"' in NSI
    # Silent install must not launch the GUI (ISS skipifsilent twin).
    assert "${Silent}" in NSI
    assert "-NoLaunch" in NSI


def test_ps1_explicit_datadir_adopts_recorded_user_data() -> None:
    """Explicit -DataDir//DATA= pointing at an empty/new dir must not
    orphan recorded user data (ISS CmdData rule): when the explicit
    dir has no user-data markers but the data dir recorded for THIS
    install dir (data-dir.txt marker / registry DataDir) does, PS1
    adopts the recorded dir.  Marker set must equal ISS
    DataDirHasUserData exactly, or faces disagree on what counts as
    user data worth protecting."""
    markers = [
        "config\\human_identities.json",
        "config\\auth_secrets.json",
        "workspace\\jarvis_employees.json",
        "memory_store.db",
        "conversation_store.db",
        "audit_store.db",
    ]
    for marker in markers:
        assert marker in ISS, marker
        assert marker in PS1, marker
    assert "function Test-DataDirHasUserData" in PS1
    # Adoption only guards the explicit path; recorded lookup stays
    # scoped to this install dir (marker file + Get-RegisteredDataDir).
    explicit = PS1[PS1.index("if ($DataDir) {"):]
    explicit = explicit[:explicit.index("\nif (-not $DataDir) {")]
    assert "Test-DataDirHasUserData $DataDir" in explicit
    assert "Get-RegisteredDataDir $InstallDir" in explicit
    assert "data-dir.txt" in explicit


def test_explicit_install_dir_wins_all_faces() -> None:
    """Explicit install dir must win over adoption/fallback on all faces.

    zip PS1: -InstallDir is only adopted-over when empty
    (``if (-not $InstallDir)``), and Assert-NoSecondCopy then rejects
    a different registered copy zero-change.  NSI: .onInit adoption
    (JarvisAdoptIfValid, Return on hit) and the no-D-drive fallback
    both assign $INSTDIR unconditionally, clobbering the native
    silent ``/D=`` explicit dir -- a scripted ``/S /D=E:\\Jarvis``
    silently installed into the registered/default dir instead, and
    the second-copy guard never saw the requested dir.  ISS:
    ResolvedAppDir put the previous registration ahead of /DIR=, so
    welcome/ready/receipt text named the old dir while Inno's native
    /DIR= (and the SideBySide data rule) targeted the explicit one.
    Explicit must resolve first on every face; guards still reject
    dangerous or second-copy dirs afterwards.
    """
    # PS1 reference face: adoption only fills an empty explicit value.
    assert "[string]$InstallDir" in PS1
    adopt = PS1.index("foreach ($registered in (Get-RegisteredInstallDirs))")
    assert PS1.rindex("if (-not $InstallDir) {", 0, adopt) < adopt
    assert "Assert-NoSecondCopy $InstallDir" in PS1
    # ISS: /DIR= resolves ahead of the previous registration.
    init = ISS[ISS.index("CmdDir := CmdParamValue('/DIR');"):]
    init = init[:init.index("CmdData := CmdParamValue('/DATA');")]
    assert init.index("if CmdDir <> '' then") < init.index(
        "else if HasPrevInstall then"), init
    assert "ResolvedAppDir := CmdDir" in init
    # NSI: /D= (last argument, value may contain spaces) is parsed in
    # .onInit and wins over adoption and the D-drive fallback.
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[:oninit.index("FunctionEnd")]
    assert '"/D="' in oninit or '" /D="' in oninit, oninit
    assert "StrCpy $INSTDIR $JarvisInstDirOpt" in oninit
    explicit = oninit.index("StrCpy $INSTDIR $JarvisInstDirOpt")
    assert explicit < oninit.index("JarvisAdoptIfValid"), oninit
    assert explicit < oninit.index("GetDriveType"), oninit
    # Guards still run on the explicit dir in the Section (silent /D=
    # skips the directory page): dangerous-dir + second-copy checks.
    section = NSI[NSI.index('Section "Jarvis'):]
    assert "JarvisGuardInstDir" in section
    assert "JarvisRejectSecondCopy" in section


def test_desktop_and_launch_optout_all_faces() -> None:
    """Desktop-shortcut / launch opt-out must exist on every face.

    ISS offers both as checkedonce tasks (desktopicon / launchnow,
    scriptable via /TASKS=!desktopicon,!launchnow): a user who
    unchecked them, or a silent deployment that passes !desktopicon,
    gets no desktop link and no GUI launch.  zip PS1 only had
    -NoLaunch -- the desktop Jarvis.lnk was created unconditionally,
    recreating a link the user had removed on every upgrade.  NSI
    had neither switch: /S already suppresses launch (53C), but a
    scripted GUI install could not suppress launch, and no NSI mode
    could suppress the desktop link the finish PS1 creates.
    Opt-out must also remove a stale owned desktop link (same known-
    link set every uninstaller deletes), while the Programs top-level
    and group links stay unconditional on all faces.
    """
    # ISS reference face: both tasks gate their entry points.
    assert 'Name: "desktopicon"' in ISS
    assert 'Name: "launchnow"' in ISS
    assert "Tasks: desktopicon" in ISS
    assert "Tasks: launchnow" in ISS
    # zip PS1: explicit switch, desktop link conditional, stale owned
    # desktop link removed on opt-out, Programs link unconditional.
    assert "[switch]$NoDesktopShortcut" in PS1
    assert "[switch]$NoLaunch" in PS1
    assert "if (-not $NoLaunch)" in PS1
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    shortcuts = shortcuts[:shortcuts.index("# 开始菜单 Jarvis 组")]
    assert "$NoDesktopShortcut" in shortcuts
    assert 'GetFolderPath("Desktop")' in shortcuts
    assert 'GetFolderPath("Programs")' in shortcuts
    assert "Remove-Item" in shortcuts
    # NSI: /NODESKTOP and /NOLAUNCH parsed in .onInit (exact flag:
    # GetOptions value must be empty, so /NODESKTOPFOO does not
    # match) and forwarded to the finish PS1 call; silent still
    # implies -NoLaunch.
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[:oninit.index("FunctionEnd")]
    assert '${GetOptions} $CMDLINE "/NODESKTOP"' in oninit
    assert '${GetOptions} $CMDLINE "/NOLAUNCH"' in oninit
    assert '" -NoDesktopShortcut"' in oninit
    assert "${Silent}" in oninit
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish
    assert "$JarvisDesktopArg" in finish[0], finish
    assert "$JarvisLaunchArg" in finish[0], finish


def test_start_menu_optout_all_faces() -> None:
    """Start-menu opt-out must exist on every face.

    ISS ships AllowNoIcons=yes, so /NOICONS (or the no-icons choice)
    installs without the Start Menu group.  zip PS1 had no switch:
    the Programs top-level Jarvis.lnk and the whole Jarvis group
    were rebuilt unconditionally, recreating entries a user had
    opted out of on every cross-face upgrade.  NSI had no switch
    either -- its finish PS1 forced both, and the finish page even
    asserted the Start Menu shortcut exists.  Opt-out must also
    remove the stale owned top-level/group links (same known-link
    set every uninstaller deletes) and drop the group folder only
    when empty, while the desktop link stays governed solely by
    the desktop opt-out (55C).
    """
    # ISS reference face: no-icons install is allowed.
    assert "AllowNoIcons=yes" in ISS
    # zip PS1: explicit switch; top-level link conditional with
    # stale owned link removed on opt-out; group rebuild gated,
    # stale known group links still cleared, empty group removed.
    assert "[switch]$NoStartMenuShortcut" in PS1
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    assert "$NoStartMenuShortcut" in shortcuts
    assert "$NoDesktopShortcut" in shortcuts
    group = shortcuts[shortcuts.index("# 开始菜单 Jarvis 组"):]
    assert "$NoStartMenuShortcut" in group
    assert "Remove-Item" in group
    # Cert-tool copy must not point at a Start Menu entry the
    # opt-out just removed.
    assert "signing" in shortcuts[shortcuts.index("证书："):]
    # NSI: /NOSTARTMENU parsed in .onInit (exact flag, like
    # /NODESKTOP) and forwarded to the finish PS1 call; finish
    # page copy no longer asserts the Start Menu link exists.
    oninit = NSI[NSI.index("Function .onInit"):]
    oninit = oninit[:oninit.index("FunctionEnd")]
    assert '${GetOptions} $CMDLINE "/NOSTARTMENU"' in oninit
    assert '" -NoStartMenuShortcut"' in oninit
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish
    assert "$JarvisStartMenuArg" in finish[0], finish
    assert "开始菜单里有 Jarvis 快捷方式" not in NSI


def test_unstamped_upgrade_clears_stale_trust_anchor_all_faces() -> None:
    """Unstamped overwrite must not keep the old upgrade trust anchor.

    ISS [Registry] writes JARVIS_UPGRADE_PUBLIC_KEY /
    JARVIS_UPGRADE_MANIFEST_URL only when the build injected them,
    and zip PS1 writes them only when the packaging stamps are a
    complete pair.  Neither face deleted pre-existing values, so
    overwriting a trust-stamped install with an unstamped (or
    half-stamped) build left the old public key + manifest URL in
    HKCU\\Environment: auto-upgrade stayed configured against the
    previous channel, contradicting the documented
    "no injection -> source_configured=false" intent.  The values
    are installer-owned (ISS uninsdeletevalue / NSI uninstall
    delete both), so an unstamped install must clear both, on
    every face; NSI delegates environment delivery to its finish
    PS1 call and must not grow a second registry writer.
    """
    # zip PS1: the not-both-stamped path deletes both User values
    # (SetEnvironmentVariable with $null deletes + broadcasts,
    # same channel as the write) and clears the process copies so
    # the tray shell launched below cannot inherit the stale pair.
    env_block = PS1[PS1.index("# 升级环境下发"):]
    env_block = env_block[:env_block.index("# 5. 写 data-dir.txt")]
    for name in ("JARVIS_UPGRADE_PUBLIC_KEY",
                 "JARVIS_UPGRADE_MANIFEST_URL"):
        assert f'SetEnvironmentVariable("{name}", $null, "User")' \
            in env_block, name
        assert f"Remove-Item Env:{name}" in env_block, name
    # Deletion sits in the else of the both-stamped write, i.e.
    # after the stamped write and before the success message.
    assert env_block.index("$keyStamped -and $urlStamped") < \
        env_block.index('SetEnvironmentVariable('
                        '"JARVIS_UPGRADE_PUBLIC_KEY", $null')
    # ISS: without the injection macros, ssPostInstall deletes
    # both HKCU\\Environment values (ChangesEnvironment=yes
    # broadcasts); with macros, [Registry] writes them as before.
    assert "ChangesEnvironment=yes" in ISS
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    assert "#ifndef UpgradePublicKey" in post
    assert "#ifndef UpgradeManifestUrl" in post
    for name in ("JARVIS_UPGRADE_PUBLIC_KEY",
                 "JARVIS_UPGRADE_MANIFEST_URL"):
        assert f"RegDeleteValue(HKCU, 'Environment', '{name}')" \
            in post, name
    # NSI: no direct Environment registry write/delete at install
    # time (single authority = finish PS1); the finish call stays
    # the one non-preflight PS1 invocation.  Uninstall deletion
    # of all three values is unchanged (covered above).
    install_part = NSI[:NSI.index('Section "Uninstall"')] \
        if 'Section "Uninstall"' in NSI else NSI
    assert 'WriteRegStr HKCU "Environment"' not in install_part
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish


def test_iss_optout_removes_stale_owned_links_like_ps1_nsi() -> None:
    """ISS opt-out must remove stale owned links, like PS1/NSI.

    55C/56C made zip PS1 -NoDesktopShortcut/-NoStartMenuShortcut
    (and NSI /NODESKTOP//NOSTARTMENU via the finish PS1) delete
    the stale known links on opt-out: only not creating new ones
    leaves the previous install's links in place, so cancelling
    the choice cancels nothing.  ISS was the reference face for
    the switches themselves but never got the stale-link half:
    unchecking desktopicon (or /TASKS=!desktopicon) left the old
    {autodesktop}\\Jarvis.lnk, and /NOICONS left the PS1-created
    top-level {userprograms}\\Jarvis.lnk (the group itself is
    already cleared by [InstallDelete] {group}).  Same known-link
    set every uninstaller deletes; the resolved {group} handling
    stays untouched so /GROUP= acceptance installs keep their
    isolation from the real user's group.
    """
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    # Desktop opt-out deletes the stale owned desktop link (same
    # {autodesktop} constant the [Icons] entry creates it under).
    assert "WizardIsTaskSelected('desktopicon')" in post
    assert "TrackStaleLinkDelete(ExpandConstant('{autodesktop}\\Jarvis.lnk'))" \
        in post
    # No-icons deletes the stale PS1 top-level Programs link; the
    # group is InstallDelete's job, not a second recursive delete.
    assert "WizardNoIcons" in post
    assert "TrackStaleLinkDelete(ExpandConstant('{userprograms}\\Jarvis.lnk'))" \
        in post
    assert "Type: filesandordirs; Name: \"{group}\"" in ISS
    # PS1/NSI faces keep the 55C/56C behaviour this aligns ISS to:
    # opt-out removes the stale desktop / top-level links, NSI
    # forwards both switches to the one finish PS1 call.
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    assert "$NoDesktopShortcut" in shortcuts
    assert "$NoStartMenuShortcut" in shortcuts
    assert shortcuts.count("Remove-Item") >= 2
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish
    assert "$JarvisDesktopArg" in finish[0], finish
    assert "$JarvisStartMenuArg" in finish[0], finish


def test_known_link_set_includes_iss_appname_variants_all_faces() -> None:
    """59C: ISS own link name is AppName, missing from known set.

    ISS [Icons] creates desktop/group ``Jarvis · 贾维斯.lnk`` and
    group ``卸载 Jarvis · 贾维斯.lnk``, but the known-link deletion
    set shared by opt-out and uninstall on all three faces only
    held the PS1 names ``Jarvis.lnk`` / ``卸载 Jarvis.lnk``.  So
    ISS desktopicon opt-out left its own previous desktop link,
    PS1 -NoDesktopShortcut/-NoStartMenuShortcut after an ISS
    install left the AppName desktop/group links, and NSI (and
    ISS [UninstallDelete] desktop) uninstall left AppName orphans
    pointing at the deleted tree.  The known set must expand on
    every face -- desktop two names, group two AppName names --
    with opt-out and uninstall deleting the same set, the group
    folder dropped only when empty, never recursively (user
    files in the group survive).
    """
    desktop = ("Jarvis.lnk", "Jarvis · 贾维斯.lnk")
    group_appname = ("Jarvis · 贾维斯.lnk", "卸载 Jarvis · 贾维斯.lnk")
    # Source of the variants: ISS AppName and its [Icons] entries.
    assert '#define AppName "Jarvis · 贾维斯"' in ISS
    assert 'Name: "{autodesktop}\\{#AppName}"' in ISS
    assert 'Name: "{group}\\{#AppName}"' in ISS
    assert 'Name: "{group}\\卸载 {#AppName}"' in ISS
    # ISS opt-out: desktopicon off deletes both desktop names
    # (same {autodesktop} constant [Icons] creates under).
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    assert "WizardIsTaskSelected('desktopicon')" in post
    for name in desktop:
        assert f"TrackStaleLinkDelete(ExpandConstant('{{autodesktop}}\\{name}'))" \
            in post, name
    # ISS uninstall: [UninstallDelete] same desktop pair plus the
    # group AppName pair, group dir only if empty, no recursion.
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    for name in desktop:
        assert f'Type: files; Name: "{{autodesktop}}\\{name}"' \
            in uninstall_delete, name
    for name in group_appname:
        assert (f'Type: files; Name: '
                f'"{{userprograms}}\\Jarvis\\{name}"') \
            in uninstall_delete, name
    assert 'Type: dirifempty; Name: "{userprograms}\\Jarvis"' \
        in uninstall_delete
    assert 'Type: filesandordirs; Name: "{userprograms}\\Jarvis"' \
        not in uninstall_delete
    # PS1 opt-out: -NoDesktopShortcut deletes both desktop names;
    # the stale group set (cleared on -NoStartMenuShortcut and
    # before rebuild) holds both group AppName names; the group
    # folder is removed only when empty.
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    nodesktop = shortcuts[shortcuts.index("if ($NoDesktopShortcut)"):]
    nodesktop = nodesktop[:nodesktop.index("$topLinks += $desktopLink")]
    for name in desktop:
        assert name in nodesktop, name
    assert "Remove-Item" in nodesktop
    stale = PS1[PS1.index("$staleGroupLinks"):]
    stale = stale[:stale.index("foreach ($staleName in $staleGroupLinks)")]
    for name in group_appname:
        assert name in stale, name
    assert "-not (Get-ChildItem -LiteralPath $groupDir -Force)" in PS1
    # NSI uninstall: same desktop pair + group AppName pair, then
    # RMDir (empty only), never RMDir /r on the group.  NSI
    # opt-out delegates to the finish PS1 switches above.
    # 70C: deletion set lives in the JarvisDeleteKnownLinks macro,
    # run under both shell contexts from the uninstall section.
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    macro = NSI.split("!macro JarvisDeleteKnownLinks", 1)[1].split(
        "!macroend", 1)[0]
    for name in desktop:
        assert f'Delete "$DESKTOP\\{name}"' in macro, name
    for name in group_appname:
        assert f'Delete "$SMPROGRAMS\\Jarvis\\{name}"' \
            in macro, name
    assert 'RMDir "$SMPROGRAMS\\Jarvis"' in macro
    assert 'RMDir /r "$SMPROGRAMS\\Jarvis"' not in macro
    assert nsi_uninstall.count(
        "!insertmacro JarvisDeleteKnownLinks") == 2
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish
    assert "$JarvisDesktopArg" in finish[0], finish
    assert "$JarvisStartMenuArg" in finish[0], finish


def test_cross_face_uninstaller_exe_removed_on_uninstall_all_faces() -> None:
    """Cross-face overlay must not leave the other face's uninstaller
    exe orphaned in the program dir after uninstall.

    NSI install writes Uninstall-Jarvis.exe; an ISS overlay into the
    same dir then ISS uninstall deletes the NSI registry entry
    (same-dir guard in CurUninstallStepChanged) but the exe itself
    is in neither the ISS file manifest nor [UninstallDelete], so
    it stayed behind pointing at a deleted tree (its own guard
    then aborts: marker files gone).  NSI uninstall removes the
    whole tree (RMDir /r), taking ISS unins000.exe/.dat with it;
    the zip PS1 face creates no uninstaller of its own and its
    documented uninstall is deleting the program dir whole.
    """
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    assert 'Type: files; Name: "{app}\\Uninstall-Jarvis.exe"' \
        in uninstall_delete
    # NSI side: whole-tree delete covers the ISS uninstaller pair.
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert 'RMDir /r "$INSTDIR"' in nsi_uninstall
    assert "unins000.exe" in nsi_uninstall
    # Zip PS1 face: no uninstaller of its own to orphan (the
    # group uninstall link is only built when a cross-face
    # uninstaller already exists in the dir); manual whole-dir
    # delete is the documented uninstall.
    assert 'foreach ($uninstaller in @("Uninstall-Jarvis.exe", ' \
        '"unins000.exe"))' in PS1
    assert "直接删除程序目录" in PS1


def test_install_location_note_refreshed_every_install_all_faces() -> None:
    """安装位置说明.txt must describe the current install on every face.

    ISS wrote it only on ProgramFallback/DataFallback: a fallback
    install followed by a normal overlay (D: back) left the stale
    note claiming the program/data live at the fallback locations,
    and the zip PS1 / NSI (via PS1 finish) faces never wrote it at
    all, so a cross-face overlay kept the ISS-era note verbatim
    even after dirs changed.  install-info.json was made same-shape
    in 32C; the human-readable note must refresh the same way.
    Uninstall already covers it: ISS [UninstallDelete], NSI
    RMDir /r whole tree, zip documented whole-dir delete.
    """
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "{ 卸载时删应用", 1)[0]
    assert "安装位置说明.txt" in post
    assert "if ProgramFallback or DataFallback then" not in post, (
        "ISS 说明仍被回退门挡住，非回退覆盖留陈旧说明"
    )
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    assert 'Type: files; Name: "{app}\\安装位置说明.txt"' \
        in uninstall_delete
    # PS1 (zip + NSI finish share it) writes the same-shape note
    # with the current dirs, after the install-info receipt.
    assert '"安装位置说明.txt"' in PS1, "PS1 面从不写安装位置说明"
    note = PS1.index('"安装位置说明.txt"')
    assert PS1.index('"install-info.json"') < note
    note_block = PS1[max(0, note - 600):note + 200]
    assert "$InstallDir" in note_block
    assert "$DataDir" in note_block
    # NSI inherits via its non-preflight PS1 finish call and its
    # whole-tree uninstall delete.
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert 'RMDir /r "$INSTDIR"' in nsi_uninstall


def test_data_dir_skeleton_created_all_faces() -> None:
    """Data dir + config/workspace/data/logs skeleton on every face.

    ISS [Dirs] creates the data dir itself, its four subdirs and the
    backup root (all uninsneveruninstall: uninstall keeps data).
    The zip PS1 (shared as the NSI finish step) created only the
    backup root -- the data dir and subdirs were never created, so
    data-dir.txt / install-info.json / the location note pointed at
    a directory that does not exist until first launch, unlike an
    ISS install.  Creation must sit after the -PreflightOnly exit
    (preflight stays zero-mutation) and before data-dir.txt is
    written claiming the location.
    """
    dirs = ISS.split("[Dirs]", 1)[1].split("[Registry]", 1)[0]
    assert 'Name: "{code:GetDataDir}"; Flags: uninsneveruninstall' in dirs
    for sub in ("config", "workspace", "data", "logs"):
        assert (
            f'Name: "{{code:GetDataDir}}\\{sub}"; '
            "Flags: uninsneveruninstall"
        ) in dirs, sub
    assert 'Name: "{code:GetBackupRoot}"' in dirs
    # PS1 creates the same skeleton (NSI inherits via finish PS1).
    assert '"config", "workspace", "data", "logs"' in PS1, (
        "PS1 面不建数据目录四子目录骨架"
    )
    skeleton = PS1.index('"config", "workspace", "data", "logs"')
    block = PS1[skeleton:skeleton + 400]
    assert "Join-Path $DataDir" in block
    assert "New-Item -ItemType Directory" in block
    # After the zero-mutation preflight exit, before data-dir.txt.
    assert PS1.index("if ($PreflightOnly)") < skeleton
    assert skeleton < PS1.index('"data-dir.txt"), $DataDir'), (
        "数据骨架须在写 data-dir.txt 之前建好"
    )
    # NSI inherits via its non-preflight PS1 finish call.
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish


def test_cross_face_overlay_refreshes_stale_version_registration() -> None:
    """Sixty-third C: cross-face overlay left HKLM version stale.

    NSI writes HKLM LIUHAO Version and HKLM Uninstall\\Jarvis
    DisplayName/DisplayVersion.  An ISS or zip overlay of the same
    dir refreshed only HKCU LIUHAO Version (plus HKLM DataDir,
    36C/37C), so Apps & Features kept showing the NSI-era version
    and, when src/version.py is missing, the downgrade guard's
    registry fallback reads the stale HKLM Uninstall\\Jarvis
    DisplayVersion before the fresh HKCU LIUHAO Version -- a
    downgrade to an intermediate version slips through.  The ISS
    _is1 DisplayVersion in both hives is the same shape after a
    zip overlay.  Every face must refresh every same-dir version
    registration it does not own: PS1 (zip + NSI finish) and ISS
    sync HKLM LIUHAO Version, HKLM Uninstall\\Jarvis
    DisplayName/DisplayVersion and both _is1 DisplayVersion
    values, each only when that registration already points at
    this install dir (never hijack another copy, never create a
    registration this face does not own).  NSI already writes its
    HKLM pair fresh and inherits the _is1 refresh via the PS1
    finisher.
    """
    bs = chr(92)
    # NSI baseline: writes its HKLM version pair fresh.
    assert (
        f'WriteRegStr HKLM "Software{bs}LIUHAO GLOBAL{bs}Jarvis" '
        '"Version"' in NSI
    )
    assert (
        f'WriteRegStr HKLM "Software{bs}Microsoft{bs}Windows'
        f'{bs}CurrentVersion{bs}Uninstall{bs}Jarvis" '
        '"DisplayVersion"' in NSI
    )
    # PS1 syncs HKLM LIUHAO Version beside the 36C DataDir sync,
    # under the same same-dir guard.
    assert (
        f'Set-ItemProperty -Path "HKLM:{bs}Software{bs}LIUHAO GLOBAL'
        f'{bs}Jarvis" -Name "Version" -Value $Version' in PS1
    ), "PS1 覆盖后 HKLM LIUHAO Version 陈旧"
    hklm = PS1.split(f'Set-ItemProperty -Path "HKLM:{bs}Software{bs}LIUHAO', 1)[0]
    assert "InstallDir" in hklm.rsplit("try {", 1)[1]
    # PS1 syncs the NSI uninstall entry + both _is1 entries,
    # same-dir guarded, DisplayName in the unified AppVerName
    # format (81C).
    assert (
        f'Uninstall{bs}Jarvis" -Name "DisplayVersion" -Value $Version'
        in PS1
    ), "PS1 覆盖后 HKLM Uninstall Jarvis DisplayVersion 陈旧"
    assert (
        f'Uninstall{bs}Jarvis" -Name "DisplayName" '
        '-Value "Jarvis · 贾维斯 $Version"' in PS1
    ), "PS1 覆盖后 HKLM Uninstall Jarvis DisplayName 陈旧"
    is1_sync = PS1.split("foreach ($is1Path in @(", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert f"HKCU:{bs}Software" in is1_sync
    assert "_is1" in is1_sync
    assert f"HKLM:{bs}Software" in is1_sync
    assert "InstallLocation" in is1_sync
    assert "$InstallDir" in is1_sync
    assert '-Name "DisplayVersion" -Value $Version' in is1_sync, (
        "PS1 须同步两蜂巢 _is1 DisplayVersion"
    )
    # ISS syncs the same set in ssPostInstall, product AppId only,
    # each same-dir guarded.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert (
        f"RegWriteStringValue(HKLM, 'Software{bs}LIUHAO GLOBAL"
        f"{bs}Jarvis',\n             'Version', '{{#AppVersion}}')"
        in post
    ), "ISS 覆盖后 HKLM LIUHAO Version 陈旧"
    assert (
        f"{bs}Uninstall{bs}Jarvis',\n          'DisplayVersion', "
        "'{#AppVersion}')" in post
    ), "ISS 覆盖后 HKLM Uninstall Jarvis DisplayVersion 陈旧"
    assert "'DisplayName', 'Jarvis · 贾维斯 {#AppVersion}')" in post, (
        "ISS 覆盖后 HKLM Uninstall Jarvis DisplayName 陈旧"
    )
    assert post.count("'DisplayVersion', '{#AppVersion}')") >= 3, (
        "ISS 须同步 Uninstall Jarvis + 两蜂巢 _is1 DisplayVersion"
    )
    assert "IsProductAppId" in post
    assert post.count("SameDir(HklmDir") >= 3
    # NSI inherits the _is1 refresh via its PS1 finisher call.
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish


def test_nsi_uninstall_broadcasts_environment_change() -> None:
    """Sixty-fourth C: NSI uninstall deleted env values silently.

    The HKCU Environment upgrade values (backup root, trust-anchor
    public key, manifest URL) are removed on uninstall by every
    face, and every other face broadcasts WM_SETTINGCHANGE so
    Explorer and already-running processes drop them from their
    environment blocks: ISS via ChangesEnvironment=yes (setup and
    uninstall), PS1 via SetEnvironmentVariable User target (which
    broadcasts on write and on $null delete, 57C).  NSI uninstall
    used bare DeleteRegValue with no broadcast, so after an NSI
    uninstall the running session kept JARVIS_UPGRADE_* -- stale
    backup root and a stale trust anchor -- in every process
    spawned from Explorer until logoff, contradicting the
    "uninstalled, trust anchor gone" contract.  NSI must send
    WM_SETTINGCHANGE ("Environment") to HWND_BROADCAST after the
    three deletes, with a timeout so a hung top-level window
    cannot hang the uninstaller.
    """
    # Baselines: ISS broadcasts, PS1 writes/deletes via the
    # broadcasting User-target API.
    assert "ChangesEnvironment=yes" in ISS
    assert ISS.count("uninsdeletevalue") >= 3
    assert (
        '[System.Environment]::SetEnvironmentVariable('
        '"JARVIS_UPGRADE_PUBLIC_KEY", $null, "User")' in PS1
    )
    # NSI deletes the same three values in its Uninstall section.
    uninstall = NSI.split('Section "Uninstall"', 1)[1]
    for name in (
        "JARVIS_UPGRADE_BACKUP_ROOT",
        "JARVIS_UPGRADE_PUBLIC_KEY",
        "JARVIS_UPGRADE_MANIFEST_URL",
    ):
        assert f'DeleteRegValue HKCU "Environment" "{name}"' in uninstall, name
    # ...and broadcasts the change afterwards (red before 64C).
    assert '!include "WinMessages.nsh"' in NSI, (
        "NSI 卸载删环境值须广播 WM_SETTINGCHANGE（WinMessages 未引入）"
    )
    broadcast = (
        'SendMessage ${HWND_BROADCAST} ${WM_SETTINGCHANGE} 0 '
        '"STR:Environment" /TIMEOUT=5000'
    )
    assert broadcast in uninstall, (
        "NSI 卸载删 JARVIS_UPGRADE_* 后未广播环境变更，"
        "运行中会话仍留陈旧备份根/信任锚"
    )
    last_delete = uninstall.rindex(
        'DeleteRegValue HKCU "Environment" "JARVIS_UPGRADE_MANIFEST_URL"'
    )
    assert uninstall.index(broadcast) > last_delete, (
        "环境变更广播须在三个值删完之后"
    )


def test_iss_postinstall_hash_verify_and_nonzero_exit() -> None:
    """ISS post-install verification must fail like NSI/zip (65C).

    NSI aborts on a missing required file and the finish PS1 throws
    on a SHA256 mismatch against install-manifest.json (zip face
    throws the same way).  ISS CheckRequiredFiles only checked
    existence and showed a MsgBox, then setup still exited 0 and
    the postinstall launch could start the broken tree -- a silent
    ISS deployment reported success on a corrupt/half-quarantined
    install.  ISS must verify the same manifest (schema/algorithm/
    per-required-file SHA256 via native GetSHA256OfFile), record
    the failure, return a nonzero custom exit code, and not launch.
    """
    # Baselines: NSI aborts, PS1 throws on hash mismatch/manifest.
    assert "Abort" in NSI
    assert "安装后文件哈希不符" in PS1
    assert "安装哈希清单缺失" in PS1
    # ISS verifies the shipped manifest, not existence only.
    check = ISS.split("procedure CheckRequiredFiles;", 1)[1]
    check = check.split("\nprocedure CurStepChanged", 1)[0] \
        if "\nprocedure CurStepChanged" in check else check[:6000]
    assert "install-manifest.json" in check, (
        "ISS 装后核对未读 install-manifest.json，只验存在查不出"
        "损坏/错版/被旧文件顶替（NSI/zip 面已验哈希）"
    )
    assert "jarvis.install-manifest/1" in check
    assert "GetSHA256OfFile" in check
    # Failure is recorded and surfaced as a nonzero exit code, so
    # silent deployments cannot report success on a broken tree.
    assert "InstallVerifyFailed" in ISS
    assert "function GetCustomSetupExitCode" in ISS, (
        "ISS 核对失败未设自定义非零退出码，静默安装仍报成功"
    )
    # A failed verification must not launch the broken tree.
    launch = [line for line in ISS.splitlines()
              if "launchnow" in line and "Filename:" in line]
    assert len(launch) == 1, launch
    assert "Check: InstallVerifyPassed" in launch[0], (
        "ISS 核对失败后仍会拉起损坏的程序树"
    )


def test_nsi_required_file_check_does_not_abort_when_present() -> None:
    """NSI 装后核对存在时必须继续收尾，不得中止（第六十六批 C）。

    此前 17 处核对写成 ``IfFileExists X +2 0`` 后跟 MessageBox +
    Abort。NSIS 相对跳转 +2 是「跳过一条、落第二条」：文件存在时
    跳过弹窗正好落到 Abort，文件缺失时弹窗后同样 Abort——NSI 面
    解压后必中止，WriteUninstaller/跨面登记/收尾 PS1（哈希比对、
    数据目录、快捷方式、启动）永不执行，与 ISS/zip 面「核对通过
    继续收尾、缺失才显性失败」全不一致。文本解析测此前只查清单
    齐全、从未验跳转落点。改 LogicLib 结构化判定，不再数跳转。
    """
    # 相对跳转式核对一律不许回来（落点靠数指令，插一条即错位）。
    assert not re.search(r'IfFileExists\s+"\$INSTDIR\\[^"]+"\s+\+\d', NSI), (
        "NSI 必备文件核对仍用相对跳转，存在时可能落到 Abort"
    )
    begin = NSI.index("; REQUIRED-FILES-CHECK-BEGIN")
    end = NSI.index("; REQUIRED-FILES-CHECK-END", begin)
    block = NSI[begin:end]
    checks = re.findall(
        r'\$\{IfNot\} \$\{FileExists\} "\$INSTDIR\\([^"]+)"', block
    )
    assert len(checks) == 25, f"NSI 必备文件结构化核对须 25 项，实测 {checks}"
    # 每项缺失才弹窗+中止，且 EndIf 收尾（存在时整段跳过继续收尾）。
    assert block.count("${EndIf}") == 25
    assert block.count("Abort") == 25
    # 哈希清单在位核对同口径，且在写卸载入口/收尾 PS1 之前。
    manifest = '${IfNot} ${FileExists} "$INSTDIR\\install-manifest.json"'
    assert manifest in NSI, "NSI install-manifest.json 核对未结构化"
    assert NSI.index(manifest) < NSI.index('WriteUninstaller "$INSTDIR')
    assert NSI.index(manifest) < NSI.index("-SkipCopy -SetupMutexHeld")


def test_ps1_same_dir_rerun_skips_self_copy() -> None:
    """同目录重跑修复不得把文件拷给自己（第六十七批 C）。

    NSI 收尾失败的提示让用户在程序目录里手动双击 Install-Jarvis.bat
    重试，zip 直接解压进程序目录再运行同理：此时来源目录就是程序
    目录且没带 -SkipCopy。清根段已有同目录守卫跳过，但复制循环无
    守卫，Copy-Item 把每项拷到自己身上会报「Cannot overwrite the
    item with itself」，$ErrorActionPreference=Stop 下安装当场中止
    （停服已执行、收尾永不完成）。ISS/NSI 同目录重跑修复都正常，
    唯独 zip/NSI 收尾面坏。来源与程序同目录时须跳过复制（文件已
    在位，装后必备+哈希核对照常），停服与收尾照常执行。
    """
    copy = PS1.index("Copy-Item -LiteralPath $item.FullName")
    guard = PS1.rfind("Test-SameDir $SourceDir $InstallDir", 0, copy)
    assert guard != -1, "PS1 复制循环前无来源=程序同目录守卫，重跑会自拷中止"
    # 守卫须在停服之后（同目录修复仍先停服再收尾）、复制之前。
    stop = PS1.index("-m src.desktop stop")
    assert stop < guard < copy, "同目录守卫须在停服后、复制前"
    # 跳过复制后装后核对仍在（同目录不等于免核对）。
    assert PS1.index("正在核对安装文件") > copy
    # 装后哈希不符的重拷同理：同目录时源文件即目标文件，重拷是
    # 自拷报错，会盖掉本该显性抛出的哈希不符结论，须同守卫跳过。
    assert (
        "if ($mismatchedFiles.Count -gt 0 -and -not $SkipCopy"
        " -and -not (Test-SameDir $SourceDir $InstallDir))" in PS1
    ), "同目录哈希不符重拷未守卫，会自拷报错盖掉哈希结论"


def test_uninstall_removes_bootstrap_log_rotation_family() -> None:
    """Sixty-eighth C: the app-root bootstrap.log is written by
    RotatingTextWriter(backupCount=2) (launch_installed fallback),
    so rotation leaves bootstrap.log.1/.2, the write lock leaves
    bootstrap.log.lock, and a kill mid-rotation leaves
    bootstrap.log.rolltmp-*. ISS [UninstallDelete] deleted only
    bootstrap.log itself, leaving stack-trace/path-bearing
    rotation files (and a non-empty app dir) after uninstall.
    NSI RMDir /r and the zip delete-the-folder guidance already
    remove the whole tree. The legacy-default
    %LOCALAPPDATA%\\Jarvis\\logs\\bootstrap.log family has the
    same hole on both ISS and NSI uninstall, under the same
    legacy-default ownership condition."""
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    for suffix in (".1", ".2", ".lock", ".rolltmp-*"):
        assert (
            f'Type: files; Name: "{{app}}\\bootstrap.log{suffix}"'
            in uninstall_delete
        ), suffix
    # Legacy-default family: ISS code + NSI trace cleaner, same set.
    assert "bootstrap.log.1" in ISS
    assert "bootstrap.log.2" in ISS
    assert "bootstrap.log.lock" in ISS
    assert "bootstrap.log.rolltmp-*" in ISS
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    for suffix in (".1", ".2", ".lock", ".rolltmp-*"):
        assert (
            f'Delete "$LOCALAPPDATA\\Jarvis\\logs\\bootstrap.log{suffix}"'
            in clean
        ), suffix


def test_iss_allusers_install_no_hkcu_is1_datadir_stub() -> None:
    """Sixty-ninth C: ISS ssPostInstall wrote DataDir into the HKCU
    _is1 uninstall key unconditionally. In all-users mode
    (PrivilegesRequiredOverridesAllowed=commandline, /ALLUSERS) Inno
    registers the uninstall entry under HKLM, so the HKCU write
    creates a stub key holding only DataDir: RegisteredDataDir
    requires a same-dir InstallLocation in that hive (absent), and
    uninstall CleanIs1UninstallKey requires InstallLocation or
    UninstallString pointing at this copy (both absent), so the
    stub is dead, unreadable registry residue no face ever cleans.
    NSI/zip never create an _is1 key. The HKCU DataDir write must
    be guarded to per-user install mode; the HKLM same-dir DataDir
    write (37C) stays as the all-users record."""
    post = ISS.split("if CurStep = ssPostInstall then", 1)[1].split(
        "procedure TryDeleteOwnedFile", 1)[0]
    hkcu_write = (
        "RegWriteStringValue(HKCU, UninstallKeyPath, 'DataDir',\n"
        "           ResolvedDataDir)"
    )
    assert hkcu_write in post
    guard = post.index("if not IsAdminInstallMode then")
    assert guard < post.index(hkcu_write), (
        "HKCU _is1 DataDir write must be guarded by "
        "not IsAdminInstallMode (all-users mode registers under HKLM)"
    )
    # HKLM same-dir DataDir record remains for all-users installs.
    assert (
        "RegWriteStringValue(HKLM, UninstallKeyPath, 'DataDir',\n"
        "           ResolvedDataDir)" in post
    )
    # Legacy stubs from pre-fix all-users installs are cleaned on
    # uninstall: a DataDir-only _is1 key (no InstallLocation, no
    # UninstallString) is unreadable by every face, so deleting
    # just that value cannot orphan another copy's entry.
    clean = ISS.split("procedure CleanIs1UninstallKey", 1)[1].split(
        "procedure CurUninstallStepChanged", 1)[0]
    assert "RegDeleteValue(RootKey, UninstallKeyPath, 'DataDir')" in clean
    # Other faces never fabricate an _is1 DataDir stub.
    assert 'WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{8F2B9C1E' not in NSI
    assert '_is1" -Name "DataDir"' not in PS1


def test_known_link_deletion_covers_user_and_common_locations() -> None:
    """Seventieth C: known-link deletion only covered one shell
    location per face, but links live in two. ISS [Icons] uses
    {group}/{autodesktop}, which resolve to the common Programs /
    Public desktop in all-users mode and to the per-user folders
    otherwise; PS1/NSI-finish links are always per-user. So an
    all-users ISS install uninstalled by NSI (default current-user
    shell context) left the common desktop/group links orphaned,
    a per-user overlay over an all-users install (or the reverse)
    left the other location's links on ISS uninstall, and PS1/ISS
    opt-out after an all-users install left the common links in
    place despite the opt-out. Known-link deletion must cover
    both user and common locations on every face: same known
    names, group folder only when empty, never recursive."""
    desktop = ("Jarvis.lnk", "Jarvis · 贾维斯.lnk")
    group = (
        "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
        "Jarvis · 贾维斯.lnk", "卸载 Jarvis · 贾维斯.lnk",
    )
    # ISS uninstall: both desktops, common top link + common
    # group known set, common group dir only if empty.
    uninstall_delete = ISS.split("\n[UninstallDelete]\n", 1)[1].split(
        "\n[UninstallRun]\n", 1)[0]
    for const in ("{userdesktop}", "{commondesktop}"):
        for name in desktop:
            assert f'Type: files; Name: "{const}\\{name}"' \
                in uninstall_delete, (const, name)
    assert 'Type: files; Name: "{commonprograms}\\Jarvis.lnk"' \
        in uninstall_delete
    for name in group:
        assert (f'Type: files; Name: '
                f'"{{commonprograms}}\\Jarvis\\{name}"') \
            in uninstall_delete, name
    assert 'Type: dirifempty; Name: "{commonprograms}\\Jarvis"' \
        in uninstall_delete
    assert 'Type: filesandordirs; Name: "{commonprograms}\\Jarvis"' \
        not in uninstall_delete
    # ISS opt-out: desktopicon off deletes both desktops;
    # /NOICONS deletes the common top link and common group set.
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    for const in ("{userdesktop}", "{commondesktop}"):
        for name in desktop:
            assert f"TrackStaleLinkDelete(ExpandConstant('{const}\\{name}'))" \
                in post, (const, name)
    assert "TrackStaleLinkDelete(ExpandConstant('{commonprograms}\\Jarvis.lnk'))" \
        in post
    for name in group:
        assert (f"TrackStaleLinkDelete(ExpandConstant("
                f"'{{commonprograms}}\\Jarvis\\{name}'))") in post, name
    # NSI uninstall: same deletion set under both shell contexts,
    # context restored to current afterwards (data-trace cleanup
    # and registry work assume the current-user context).
    nsi_uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert nsi_uninstall.count(
        "!insertmacro JarvisDeleteKnownLinks") == 2
    first = nsi_uninstall.index("!insertmacro JarvisDeleteKnownLinks")
    all_ctx = nsi_uninstall.index("SetShellVarContext all")
    second = nsi_uninstall.index(
        "!insertmacro JarvisDeleteKnownLinks", first + 1)
    current_ctx = nsi_uninstall.index("SetShellVarContext current")
    assert first < all_ctx < second < current_ctx
    # PS1 opt-out: desktop opt-out also clears the common desktop
    # pair; start-menu opt-out also clears the common top link,
    # common group known set and the empty common group folder.
    # Common locations may need elevation: failures there must
    # not abort the install (SilentlyContinue on those removals).
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    nodesktop = shortcuts[shortcuts.index("if ($NoDesktopShortcut)"):]
    nodesktop = nodesktop[:nodesktop.index("$topLinks += $desktopLink")]
    assert 'GetFolderPath("CommonDesktopDirectory")' in nodesktop
    assert "SilentlyContinue" in nodesktop
    assert 'GetFolderPath("CommonPrograms")' in shortcuts
    common_group = shortcuts[
        shortcuts.index('GetFolderPath("CommonPrograms")'):]
    assert "$staleGroupLinks" in common_group
    assert "SilentlyContinue" in common_group


def test_uninstall_removes_auto_login_credential_family() -> None:
    """Seventy-first C: the desktop shell's passwordless login
    (src/desktop/auto_login.py) stores a DPAPI-encrypted password
    at <DATA_DIR>/desktop/auto-login.bin plus the consent record
    auto-login-consent.json; on startup bootstrap() logs in with
    no password when consent is granted and the credential exists.
    Uninstall's unconditional login-trace cleanup (instance.json,
    current_url.txt, startup probes, desktop.json) never touched
    this pair, so keeping the data directory (the default, and
    the silent-uninstall default) and reinstalling silently
    restored passwordless login -- contradicting the ISS prompt's
    promise that reinstalling still requires logging in again.
    Crash-mid-write .tmp siblings (auto-login.tmp holds the same
    DPAPI ciphertext, auto-login-consent.tmp the consent) belong
    to the same family. ISS/NSI must delete the family in the
    owned data directory unconditionally (silent included, not
    gated on the delete-data prompt); the zip face has no
    uninstaller, so its manual-uninstall guidance must name the
    same files. The rest of the data directory stays preserved.
    """
    auto_login = (ROOT / "src" / "desktop" / "auto_login.py").read_text(
        encoding="utf-8")
    assert 'CREDENTIAL_FILE = "auto-login.bin"' in auto_login
    assert 'CONSENT_FILE = "auto-login-consent.json"' in auto_login
    family = (
        "auto-login.bin",
        "auto-login.tmp",
        "auto-login-consent.json",
        "auto-login-consent.tmp",
    )
    # ISS: inside the owned-data trace block, before the
    # usPostUninstall silent-exit / delete-data prompt, so silent
    # uninstall and keep-data uninstall both clear it.
    iss_uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    owned = iss_uninstall.index("if UninstallDataDirOwned")
    post = iss_uninstall.index("if CurUninstallStep = usPostUninstall")
    for name in family:
        needle = f"TryDeleteOwnedFile(UninstallDataDir + '\\desktop\\{name}');"
        assert needle in iss_uninstall, name
        assert owned < iss_uninstall.index(needle) < post, name
    # NSI: same family in the owned-data trace cleaner.
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    for name in family:
        assert f'Delete "$JarvisDataDir\\desktop\\{name}"' in clean, name
    # Zip PS1: no uninstaller, manual guidance names the pair.
    header = PS1[:PS1.index("[CmdletBinding()]")]
    assert "desktop\\auto-login.bin" in header
    assert "desktop\\auto-login-consent.json" in header
    # Files only: never recursively delete the desktop subdir or
    # the data directory itself on any face.
    assert "DelTree(UninstallDataDir + '\\desktop'" not in ISS
    assert 'RMDir /r "$JarvisDataDir\\desktop"' not in NSI


def test_zip_manual_uninstall_guidance_matches_uninstaller_sequence() -> None:
    """Seventy-second C: ISS [UninstallRun] and the NSI uninstall
    section both stop the service, disable autostart and remove
    the owned test certificate *before* deleting the program
    tree, then delete the known shortcuts and the LIUHAO
    registration. The zip face has no uninstaller, and its
    manual guidance only said "delete the program directory"
    plus the upgrade env values and the auto-login family
    (71C). Following it literally leaves the HKCU Run
    JarvisAIOS value pointing at the deleted pythonw.exe
    (login error every sign-in), leaves the owned test
    certificate trusted forever -- the removal tool and its
    ownership record live inside the deleted tree, so it can
    no longer be removed cleanly afterwards -- and leaves
    orphan desktop/start-menu shortcuts plus a stale LIUHAO
    registration pointing at the deleted tree. The guidance
    must name the same sequence, with autostart-disable and
    cert-remove explicitly before deleting the program tree.
    """
    # ISS/NSI baseline: both run autostart disable and cert
    # remove before the tree goes away.
    assert "src.desktop autostart disable" in ISS
    assert "trust-jarvis-signing.ps1" in ISS
    assert "-Action Remove -Yes" in ISS
    uninstall = NSI[NSI.index('Section "Uninstall"'):]
    assert uninstall.index("src.desktop autostart disable") < uninstall.index(
        'RMDir /r "$INSTDIR"')
    assert uninstall.index("trust-jarvis-signing.ps1") < uninstall.index(
        'RMDir /r "$INSTDIR"')
    # Zip PS1 manual guidance: same steps, tree deletion last.
    header = PS1[:PS1.index("[CmdletBinding()]")]
    for needle in (
        "src.desktop autostart disable",
        "JarvisAIOS",
        "signing\\移除测试证书.cmd",
        "桌面",
        "开始菜单",
        "HKCU\\Software\\LIUHAO GLOBAL\\Jarvis",
    ):
        assert needle in header, needle
    delete_tree = header.index("再直接删除程序目录")
    assert header.index("src.desktop autostart disable") < delete_tree
    assert header.index("signing\\移除测试证书.cmd") < delete_tree


def test_nsi_uninstall_entry_has_quiet_uninstall_string() -> None:
    """Seventy-third C: the NSI Apps & Features entry cannot be
    uninstalled silently by management tooling.  Inno writes
    QuietUninstallString automatically for the ISS _is1 entry
    (unins000.exe /SILENT), and the NSIS uninstaller itself
    supports /S, but the NSI face hand-writes its HKLM
    Uninstall\\Jarvis entry with UninstallString only -- winget /
    Intune / scripts reading QuietUninstallString find no silent
    command and fall back to the interactive uninstaller, so an
    unattended uninstall hangs on the confirm page.  NSI must
    register the quiet string beside UninstallString, and the
    63C cross-face same-dir sync in PS1 (zip + NSI finish) and
    ISS must backfill it on a pre-existing NSI entry (an ISS/zip
    overlay of an old NSI install otherwise keeps the entry
    without a quiet string forever), only when that entry
    already points at this dir and the NSI uninstaller is still
    present -- never create another face's entry, never point
    at a missing exe.  The zip face owns no uninstaller and
    creates no entry; its overlay path is the PS1 backfill.
    """
    bs = chr(92)
    # NSI registers the quiet string with the rest of its entry,
    # before the PS1 finisher (half-installed still removable).
    quiet = (
        f'WriteRegStr HKLM "Software{bs}Microsoft{bs}Windows'
        f'{bs}CurrentVersion{bs}Uninstall{bs}Jarvis" '
        f'"QuietUninstallString" '
        f'\'"$INSTDIR{bs}Uninstall-Jarvis.exe" /S\''
    )
    assert quiet in NSI, "NSI 卸载登记缺 QuietUninstallString"
    finish = NSI.index("-SkipCopy -SetupMutexHeld$JarvisDataArg")
    assert NSI.index(quiet) < finish
    # PS1 backfills it inside the same-dir NSI-entry sync,
    # guarded on the uninstaller exe still being present.
    sync = PS1.split("$nsiUninstall = Get-ItemProperty", 1)[1].split(
        "foreach ($is1Path in @(", 1)[0]
    assert "InstallLocation" in sync
    assert "$InstallDir" in sync
    assert '-Name "QuietUninstallString"' in sync, (
        "PS1 覆盖旧 NSI 登记未回填 QuietUninstallString")
    assert 'Uninstall-Jarvis.exe`" /S' in sync
    assert "Test-Path" in sync
    assert "Uninstall-Jarvis.exe" in sync
    # ISS backfills it inside its same-dir NSI-entry sync,
    # likewise guarded on the exe being present.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    nsi_sync = post.split(
        f"{bs}Uninstall{bs}Jarvis',", 1)[1].split(
        "UninstallKeyPath", 1)[0]
    assert "'QuietUninstallString'" in nsi_sync, (
        "ISS 覆盖旧 NSI 登记未回填 QuietUninstallString")
    assert f"{bs}Uninstall-Jarvis.exe\" /S" in nsi_sync
    assert "FileExists" in nsi_sync
    assert "Uninstall-Jarvis.exe" in nsi_sync


def test_publisher_identity_consistent_all_faces() -> None:
    """Seventy-fourth C: Apps & Features shows a different publisher
    depending on which face installed last.  The NSI face registers
    Publisher "LIUHAO GLOBAL" (matching the signing certificate
    CN=LIUHAO GLOBAL and its CompanyName version resource), but the
    ISS face defines AppPublisher "Jarvis", so Inno writes
    Publisher/VersionInfoCompany/Copyright as plain "Jarvis" --
    management tooling (winget/Intune) matching on publisher sees
    two different vendors for the same product, and a zip/NSI
    overlay of an old ISS install never repairs the _is1 entry
    because the 63C cross-face sync refreshes only DisplayVersion.
    ISS must define the same publisher, and the PS1 (zip + NSI
    finish) and ISS same-dir syncs must backfill Publisher on
    pre-existing same-dir entries of both faces -- never create
    another face's entry.  The zip face owns no entry; its overlay
    path is the PS1 backfill.
    """
    bs = chr(92)
    # ISS defines the one publisher; [Setup] and the version
    # resource both derive from it, so they cannot drift apart.
    assert '#define AppPublisher "LIUHAO GLOBAL"' in ISS, (
        "ISS AppPublisher 不是 LIUHAO GLOBAL，与 NSI/签名证书不一致")
    assert "AppPublisher={#AppPublisher}" in ISS
    assert "VersionInfoCompany={#AppPublisher}" in ISS
    # NSI already registers the same publisher and company.
    assert (
        f'WriteRegStr HKLM "Software{bs}Microsoft{bs}Windows'
        f'{bs}CurrentVersion{bs}Uninstall{bs}Jarvis" '
        f'"Publisher" "LIUHAO GLOBAL"'
    ) in NSI
    assert 'VIAddVersionKey "CompanyName" "LIUHAO GLOBAL"' in NSI
    # PS1 backfills Publisher inside the same-dir sync for both
    # the NSI entry and the ISS _is1 entries.
    sync = PS1.split("$nsiUninstall = Get-ItemProperty", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "Publisher" -Value "LIUHAO GLOBAL"') == 2, (
        "PS1 覆盖旧登记未回填 Publisher（NSI 项与 _is1 项）")
    # ISS backfills Publisher in its same-dir sync: the NSI entry
    # plus both _is1 hives (the hive Inno did not just write can
    # still carry the old "Jarvis" publisher).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'Publisher', 'LIUHAO GLOBAL'") == 3, (
        "ISS 覆盖旧登记未回填 Publisher（NSI 项与两蜂巢 _is1 项）")


def test_uninstall_entry_size_and_date_all_faces() -> None:
    """Seventy-fifth C: the NSI face hand-writes its uninstall entry
    but never writes EstimatedSize/InstallDate, which Inno writes
    automatically for the ISS _is1 entry -- Apps & Features and
    winget/Intune inventory show size and install date for an ISS
    install and blanks for the same product installed via NSI.
    The 63C cross-face sync refreshes only version/name/publisher/
    quiet-string, so a zip/ISS overlay of an NSI install (or a
    PS1 overlay of an ISS install, whose size/date then go stale)
    never repairs it.  NSI must register both fields itself, and
    the PS1 and ISS same-dir syncs must backfill/refresh both on
    pre-existing same-dir entries of both faces -- never create
    another face's entry.  The zip face owns no entry; its overlay
    path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # NSI registers InstallDate (install day, yyyyMMdd) and
    # EstimatedSize (DWORD, KB) on its own entry.
    assert f'WriteRegStr HKLM "{uninstall_key}" "InstallDate"' in NSI, (
        "NSI 卸载登记未写 InstallDate，应用和功能无安装日期")
    assert (
        f'WriteRegDWORD HKLM "{uninstall_key}" "EstimatedSize"'
    ) in NSI, "NSI 卸载登记未写 EstimatedSize，应用和功能无大小"
    assert "${GetTime}" in NSI, "NSI InstallDate 须取安装日，不写死"
    assert "${GetSize}" in NSI, "NSI EstimatedSize 须实测目录大小"
    # PS1 backfills both inside the same-dir sync for the NSI
    # entry and the ISS _is1 entries.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "InstallDate"') == 2, (
        "PS1 覆盖旧登记未回填 InstallDate（NSI 项与 _is1 项）")
    assert sync.count('-Name "EstimatedSize"') == 2, (
        "PS1 覆盖旧登记未回填 EstimatedSize（NSI 项与 _is1 项）")
    assert "Get-Date -Format" in sync
    assert "yyyyMMdd" in sync
    # ISS backfills both in its same-dir sync: the NSI entry plus
    # both _is1 hives (the hive Inno did not just write keeps the
    # stale date/size otherwise).  Size is copied from the entry
    # Inno itself just wrote, not recomputed by walking the tree.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'InstallDate'") >= 3, (
        "ISS 覆盖旧登记未回填 InstallDate（NSI 项与两蜂巢 _is1 项）")
    assert post.count("'EstimatedSize'") >= 3, (
        "ISS 覆盖旧登记未回填 EstimatedSize（NSI 项与两蜂巢 _is1 项）")
    assert "RegQueryDWordValue" in post
    assert "RegWriteDWordValue" in post


def test_uninstall_entry_no_modify_no_repair_all_faces() -> None:
    """Seventy-sixth C: no face ships a modify/repair entry point
    (no ModifyPath anywhere), yet the NSI face hand-writes its
    uninstall entry without NoModify/NoRepair -- Apps & Features /
    Programs and Features then offer a Change/Modify button for
    the NSI entry that has no modify program behind it (Windows
    falls back to the uninstall string), while the same product
    installed via ISS presents uninstall-only.  The 63C cross-face
    sync never backfills the two DWORDs either, so a zip/ISS
    overlay of an old NSI install keeps the dead button forever.
    NSI must register NoModify=1/NoRepair=1 (DWORD) itself, and
    the PS1 and ISS same-dir syncs must backfill both on
    pre-existing same-dir entries of both faces -- never create
    another face's entry.  The zip face owns no entry; its
    overlay path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # No modify entry point exists on any face to point at.
    assert '"ModifyPath"' not in NSI
    assert "'ModifyPath'" not in ISS
    assert '"ModifyPath"' not in PS1
    # NSI registers both DWORDs on its own entry.
    for name in ("NoModify", "NoRepair"):
        assert (
            f'WriteRegDWORD HKLM "{uninstall_key}" "{name}" 1'
        ) in NSI, f"NSI 卸载登记未写 {name}=1，应用和功能留死修改按钮"
    # PS1 backfills both inside the same-dir sync for the NSI
    # entry and the ISS _is1 entries.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    for name in ("NoModify", "NoRepair"):
        assert sync.count(f'-Name "{name}" -Value 1') == 2, (
            f"PS1 覆盖旧登记未回填 {name}=1（NSI 项与 _is1 项）")
    # ISS backfills both in its same-dir sync: the NSI entry plus
    # both _is1 hives.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    for name in ("NoModify", "NoRepair"):
        assert post.count(f"'{name}', 1)") >= 3, (
            f"ISS 覆盖旧登记未回填 {name}=1（NSI 项与两蜂巢 _is1 项）")
    assert "RegWriteDWordValue" in post


def test_registry_view_64bit_all_faces() -> None:
    """Seventy-seventh C: the product is x64-only, and two faces
    register in the native 64-bit registry view -- ISS via
    ArchitecturesInstallIn64BitMode, zip PS1 via the 64-bit
    PowerShell Explorer launches.  The NSIS stub is 32-bit and
    never called SetRegView, so every NSI HKLM read/write landed
    in WOW6432Node: NSI could not see the ISS all-users _is1
    entry or the zip HKLM registration (second-copy guard,
    adopt, uninstall cleanup all blind), and ISS/zip could not
    see the NSI entry or HKLM LIUHAO registration.  Worse, the
    PS1 the NSI face launches is the 32-bit PowerShell (System32
    redirection), so its HKLM writes also landed in WOW6432Node.
    NSI must SetRegView 64 in both onInit paths, PS1 must
    relaunch itself 64-bit on a 64-bit OS, and every face must
    still read/clean the legacy 32-bit-view entries an old NSI
    install left behind -- same-dir guarded, never another
    copy's entry.
    """
    bs = chr(92)
    # ISS face already registers native 64-bit.
    assert "ArchitecturesInstallIn64BitMode=x64compatible" in ISS
    # NSI: native view from the first registry access, both
    # installer and uninstaller.
    oninit = NSI.split("Function .onInit", 1)[1].split(
        "Function .onVerifyInstDir", 1)[0]
    assert "SetRegView 64" in oninit, (
        "NSI .onInit 未切 64 位注册表视图，HKLM 登记落 WOW6432Node")
    unoninit = NSI.split("Function un.onInit", 1)[1].split(
        "Function .onInit", 1)[0]
    assert "SetRegView 64" in unoninit, (
        "NSI un.onInit 未切 64 位视图，卸载清不到原生登记")
    # Legacy 32-bit-view entries stay visible to the NSI
    # second-copy guard and adopt path, view restored after.
    reject = NSI.split("!macro JarvisRejectSecondCopy", 1)[1].split(
        "!macroend", 1)[0]
    assert "SetRegView 32" in reject, "NSI 第二份守卫未查旧 32 位视图登记"
    assert "SetRegView 64" in reject, "NSI 第二份守卫查旧登记后未恢复 64 位视图"
    assert oninit.count("SetRegView 32") >= 1, (
        "NSI 沿用登记未查旧 32 位视图，旧 NSI 装默认不沿用")
    # Install and uninstall clean the legacy same-dir entries
    # (duplicate stale Apps & Features entry otherwise) and
    # restore the native view.
    section = NSI.split('Section "Jarvis', 1)[1].split(
        "SectionEnd", 1)[0]
    legacy_install = section.split('"NoRepair" 1', 1)[1]
    assert "SetRegView 32" in legacy_install, (
        "NSI 安装未清旧 32 位视图同目录登记")
    assert "DeleteRegKey HKLM" in legacy_install
    assert legacy_install.index("SetRegView 32") < (
        legacy_install.index("SetRegView 64")), (
        "NSI 安装清旧登记后未恢复 64 位视图")
    uninstall = NSI.split('Section "Uninstall"', 1)[1]
    assert "SetRegView 32" in uninstall, (
        "NSI 卸载未清旧 32 位视图同目录登记，留孤儿入口")
    assert uninstall.index("SetRegView 32") < (
        uninstall.index("SetRegView 64", uninstall.index("SetRegView 32"))), (
        "NSI 卸载清旧登记后未恢复 64 位视图")
    # PS1: 32-bit PowerShell on a 64-bit OS (the NSI launch path)
    # relaunches itself via Sysnative before any registry work,
    # forwarding bound parameters and the exit code.
    assert "Is64BitOperatingSystem" in PS1
    assert "Is64BitProcess" in PS1
    assert f"Sysnative{bs}WindowsPowerShell" in PS1, (
        "PS1 未经 Sysnative 重拉 64 位 PowerShell")
    assert PS1.index("Sysnative") < PS1.index("$VersionPy"), (
        "PS1 64 位重拉须在任何登记读写之前")
    # PS1 still reads the legacy 32-bit view for the second-copy
    # guard and cleans same-dir legacy entries in the sync.
    registered = PS1.split("function Get-RegisteredInstallDirs", 1)[1].split(
        "function Get-RegisteredDataDir", 1)[0]
    assert "Registry32" in registered, (
        "PS1 第二份守卫未查旧 32 位视图登记")
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert "Registry32" in sync, (
        "PS1 覆盖未清旧 32 位视图同目录登记")
    assert "DeleteSubKeyTree" in sync
    # ISS: legacy 32-bit view visible to adopt/conflict, and
    # same-dir legacy entries cleaned on install and uninstall.
    cross = ISS.split("function CrossFaceInstallDir", 1)[1].split(
        "function CrossFaceDataDir", 1)[0]
    assert "HKLM32" in cross, "ISS 沿用登记未查旧 32 位视图"
    conflict = ISS.split("function ConflictingInstallDir", 1)[1].split(
        "function VersionSegmentAt", 1)[0]
    assert "HKLM32" in conflict, "ISS 第二份守卫未查旧 32 位视图登记"
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert "HKLM32" in post, "ISS 覆盖未清旧 32 位视图同目录登记"
    unstep = ISS.split("procedure CurUninstallStepChanged", 1)[1]
    assert "HKLM32" in unstep, "ISS 卸载未清旧 32 位视图同目录登记"


def test_uninstall_entry_readme_all_faces() -> None:
    """Seventy-eighth C: START-HERE.txt is a required file on
    every face and the Start Menu usage link points at it, yet no
    face wrote the standard Readme value on its uninstall entry
    -- Apps & Features / Programs and Features details had no
    usage-instructions entry point for the same product however
    it was installed, and the 63C cross-face sync never backfilled
    it either.  NSI must register Readme itself, and the PS1 and
    ISS same-dir syncs must backfill it on pre-existing same-dir
    entries of both faces (the ISS sync also covers its own
    hive's _is1 entry, which Inno itself leaves without Readme)
    -- only while START-HERE.txt is present, never pointing at a
    missing file, never creating another face's entry.  The zip
    face owns no entry; its overlay path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # The readme target is a required file on every face, so the
    # registered path cannot dangle on a complete install.
    assert f"$INSTDIR{bs}START-HERE.txt" in NSI
    assert "'START-HERE.txt'" in ISS
    assert '"START-HERE.txt",' in PS1
    # NSI registers Readme on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "Readme" '
        f'"$INSTDIR{bs}START-HERE.txt"'
    ) in NSI, "NSI 卸载登记未写 Readme，应用和功能详情无使用说明入口"
    # PS1 backfills Readme inside the same-dir sync for the NSI
    # entry and the ISS _is1 entries, guarded on the file.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "Readme"') == 2, (
        "PS1 覆盖旧登记未回填 Readme（NSI 项与 _is1 项）")
    assert sync.count(
        'Test-Path -LiteralPath (Join-Path $InstallDir '
        '"START-HERE.txt")') == 2, (
        "PS1 回填 Readme 未守卫 START-HERE.txt 在位")
    # ISS backfills Readme in its same-dir sync: the NSI entry
    # plus both _is1 hives, guarded on the file.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'Readme'") >= 3, (
        "ISS 覆盖旧登记未回填 Readme（NSI 项与两蜂巢 _is1 项）")
    assert post.count(
        "FileExists(ExpandConstant('{app}" + bs + "START-HERE.txt'))"
    ) >= 3, "ISS 回填 Readme 未守卫 START-HERE.txt 在位"


def test_uninstall_entry_publisher_update_urls_all_faces() -> None:
    """Seventy-ninth C: the public release page is the declared
    sole download/install entry (README), yet no face wrote the
    standard URLInfoAbout / URLUpdateInfo values on its uninstall
    entry -- Apps & Features / Programs and Features details had
    no publisher-site or update-info link for the same product
    however it was installed, and the 63C cross-face sync never
    backfilled them either.  ISS must declare AppPublisherURL /
    AppUpdatesURL (Inno writes URLInfoAbout / URLUpdateInfo on
    its own _is1 entry), NSI must register both values itself,
    and the PS1 and ISS same-dir syncs must backfill both on
    pre-existing same-dir entries of both faces -- never
    creating another face's entry.  The zip face owns no entry;
    its overlay path is the PS1 backfill.  One URL everywhere:
    the release page README declares as the sole entry.
    """
    url = "https://yhd952700-prog.github.io/liuhao-release/"
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares both URLs so Inno writes them natively.
    assert f"AppPublisherURL={url}" in ISS, (
        "ISS 未声明 AppPublisherURL，_is1 登记无发布者链接")
    assert f"AppUpdatesURL={url}" in ISS, (
        "ISS 未声明 AppUpdatesURL，_is1 登记无更新信息链接")
    # NSI registers both values on its own entry.
    for name in ("URLInfoAbout", "URLUpdateInfo"):
        assert (
            f'WriteRegStr HKLM "{uninstall_key}" "{name}" "{url}"'
        ) in NSI, f"NSI 卸载登记未写 {name}，详情无发布者/更新链接"
    # PS1 backfills both inside the same-dir sync for the NSI
    # entry and the ISS _is1 entries, same URL.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    for name in ("URLInfoAbout", "URLUpdateInfo"):
        assert sync.count(f'-Name "{name}"') == 2, (
            f"PS1 覆盖旧登记未回填 {name}（NSI 项与 _is1 项）")
    assert sync.count(f'-Value "{url}"') >= 4, (
        "PS1 回填链接与发布页 URL 不一致")
    # ISS backfills both in its same-dir sync: the NSI entry
    # plus both _is1 hives (the hive Inno did not write this
    # run would otherwise keep the missing/stale values).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    for name in ("URLInfoAbout", "URLUpdateInfo"):
        assert post.count(f"'{name}'") >= 3, (
            f"ISS 覆盖旧登记未回填 {name}（NSI 项与两蜂巢 _is1 项）")
    assert post.count(f"'{url}'") >= 6, (
        "ISS 回填链接与发布页 URL 不一致")


def test_uninstall_entry_help_link_all_faces() -> None:
    """Eightieth C: the public release page is the declared sole
    download/install entry (README) and 79C wired it as the
    publisher/update links, yet no face wrote the standard
    HelpLink value on its uninstall entry -- Apps & Features /
    Programs and Features details had no support/help link for
    the same product however it was installed, and the 63C
    cross-face sync never backfilled it either.  ISS must declare
    AppSupportURL (Inno writes HelpLink on its own _is1 entry),
    NSI must register HelpLink itself, and the PS1 and ISS
    same-dir syncs must backfill it on pre-existing same-dir
    entries of both faces -- never creating another face's
    entry.  The zip face owns no entry; its overlay path is the
    PS1 backfill.  One URL everywhere: the release page README
    declares as the sole entry.
    """
    url = "https://yhd952700-prog.github.io/liuhao-release/"
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the support URL so Inno writes HelpLink.
    assert f"AppSupportURL={url}" in ISS, (
        "ISS 未声明 AppSupportURL，_is1 登记无支持链接")
    # NSI registers HelpLink on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "HelpLink" "{url}"'
    ) in NSI, "NSI 卸载登记未写 HelpLink，详情无支持链接"
    # PS1 backfills HelpLink inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, same URL.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "HelpLink"') == 2, (
        "PS1 覆盖旧登记未回填 HelpLink（NSI 项与 _is1 项）")
    assert sync.count(f'-Value "{url}"') >= 6, (
        "PS1 回填支持链接与发布页 URL 不一致")
    # ISS backfills HelpLink in its same-dir sync: the NSI entry
    # plus both _is1 hives (the hive Inno did not write this
    # run would otherwise keep the missing/stale value).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'HelpLink'") >= 3, (
        "ISS 覆盖旧登记未回填 HelpLink（NSI 项与两蜂巢 _is1 项）")
    assert post.count(f"'{url}'") >= 9, (
        "ISS 回填支持链接与发布页 URL 不一致")


def test_uninstall_entry_display_name_all_faces() -> None:
    """Eighty-first C: the same product showed three different
    names in Apps & Features depending on the installing face.
    NSI registered DisplayName "Jarvis <version>" (no brand
    suffix), ISS declared UninstallDisplayName={#AppName} so
    Inno wrote "Jarvis · 贾维斯" with no version, and the PS1/ISS
    same-dir syncs refreshed only the NSI entry's DisplayName in
    NSI's format while never touching the _is1 DisplayName -- a
    zip overlay left the ISS entry versionless and an ISS
    overlay kept the NSI entry brandless, so users (and winget
    listings) could not tell whether the two entries were the
    same product at the same version.  All faces must register
    one DisplayName, the AppVerName form "Jarvis · 贾维斯
    <version>": ISS declares it as UninstallDisplayName, NSI
    writes it itself, and the PS1 and ISS same-dir syncs
    backfill it on pre-existing same-dir entries of both faces
    -- never creating another face's entry.  The zip face owns
    no entry; its overlay path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the AppVerName form so Inno writes it on _is1.
    assert "UninstallDisplayName={#AppName} {#AppVersion}" in ISS, (
        "ISS 卸载显示名未带版本号，与 NSI 面不一致")
    assert "UninstallDisplayName={#AppName}\n" not in ISS, (
        "ISS 仍声明无版本号的卸载显示名")
    # NSI registers the same DisplayName on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "DisplayName" '
        '"Jarvis · 贾维斯 ${VERSION}"'
    ) in NSI, "NSI 卸载登记显示名缺品牌后缀，与 ISS 面不一致"
    # PS1 backfills DisplayName inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, same format.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "DisplayName"') == 2, (
        "PS1 覆盖旧登记未回填 DisplayName（NSI 项与 _is1 项）")
    assert sync.count('-Value "Jarvis · 贾维斯 $Version"') == 2, (
        "PS1 回填显示名与三面统一格式不一致")
    assert '-Value "Jarvis $Version"' not in sync, (
        "PS1 仍回填无品牌后缀的旧显示名")
    # ISS backfills DisplayName in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the versionless name).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count(
        "'DisplayName', 'Jarvis · 贾维斯 {#AppVersion}'") >= 3, (
        "ISS 覆盖旧登记未回填 DisplayName（NSI 项与两蜂巢 _is1 项）")
    assert "'DisplayName', 'Jarvis {#AppVersion}'" not in post, (
        "ISS 仍回填无品牌后缀的旧显示名")


def test_uninstall_entry_comments_all_faces() -> None:
    """Eighty-second C: 79C/80C wired the publisher, update and
    support links and 81C unified the display name, yet no face
    wrote the standard Comments value on its uninstall entry --
    Apps & Features / Programs and Features details showed no
    product description for the same product however it was
    installed, and the 63C cross-face sync never backfilled it
    either.  ISS must declare AppComments (Inno writes Comments
    on its own _is1 entry), NSI must register Comments itself,
    and the PS1 and ISS same-dir syncs must backfill it on
    pre-existing same-dir entries of both faces -- never
    creating another face's entry.  The zip face owns no entry;
    its overlay path is the PS1 backfill.  One description
    everywhere: the product one-liner.
    """
    comments = "Jarvis · 贾维斯 AI 员工平台"
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the comments so Inno writes Comments.
    assert f"AppComments={comments}" in ISS, (
        "ISS 未声明 AppComments，_is1 登记无产品说明")
    # NSI registers Comments on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "Comments" "{comments}"'
    ) in NSI, "NSI 卸载登记未写 Comments，详情无产品说明"
    # PS1 backfills Comments inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, same text.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "Comments"') == 2, (
        "PS1 覆盖旧登记未回填 Comments（NSI 项与 _is1 项）")
    assert sync.count(f'-Value "{comments}"') == 2, (
        "PS1 回填产品说明与三面统一文案不一致")
    # ISS backfills Comments in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the missing value).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count(f"'Comments', '{comments}'") >= 3, (
        "ISS 覆盖旧登记未回填 Comments（NSI 项与两蜂巢 _is1 项）")



def test_uninstall_entry_contact_all_faces() -> None:
    """Eighty-third C: 79C/80C wired the publisher, update and
    support links, 81C unified the display name and 82C added
    the product description, yet no face wrote the standard
    Contact value on its uninstall entry -- Apps & Features /
    Programs and Features details showed no contact for the
    same product however it was installed, and the 63C
    cross-face sync never backfilled it either.  ISS must
    declare AppContact (Inno writes Contact on its own _is1
    entry), NSI must register Contact itself, and the PS1 and
    ISS same-dir syncs must backfill it on pre-existing
    same-dir entries of both faces -- never creating another
    face's entry.  The zip face owns no entry; its overlay
    path is the PS1 backfill.  One contact everywhere: the
    company mailbox and WhatsApp number.
    """
    contact = "info@liuhaoglobal.com · WhatsApp +852 9871 8421"
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the contact so Inno writes Contact.
    assert f"AppContact={contact}" in ISS, (
        "ISS 未声明 AppContact，_is1 登记无联系方式")
    # NSI registers Contact on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "Contact" "{contact}"'
    ) in NSI, "NSI 卸载登记未写 Contact，详情无联系方式"
    # PS1 backfills Contact inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, same text.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "Contact"') == 2, (
        "PS1 覆盖旧登记未回填 Contact（NSI 项与 _is1 项）")
    assert sync.count(f'-Value "{contact}"') == 2, (
        "PS1 回填联系方式与三面统一文案不一致")
    # ISS backfills Contact in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the missing value).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count(f"'Contact', '{contact}'") >= 3, (
        "ISS 覆盖旧登记未回填 Contact（NSI 项与两蜂巢 _is1 项）")


def test_uninstall_entry_help_telephone_all_faces() -> None:
    """Eighty-fourth C: 83C added the Contact value (mailbox and
    WhatsApp number), yet no face wrote the standard
    HelpTelephone value on its uninstall entry -- Apps &
    Features / Programs and Features support information showed
    no support phone for the same product however it was
    installed, and the 63C cross-face sync never backfilled it
    either.  ISS must declare AppSupportPhone (Inno writes
    HelpTelephone on its own _is1 entry), NSI must register
    HelpTelephone itself, and the PS1 and ISS same-dir syncs
    must backfill it on pre-existing same-dir entries of both
    faces -- never creating another face's entry.  The zip face
    owns no entry; its overlay path is the PS1 backfill.  One
    support phone everywhere: the company WhatsApp number,
    labelled as WhatsApp rather than a voice line.
    """
    phone = "WhatsApp +852 9871 8421"
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the support phone so Inno writes HelpTelephone.
    assert f"AppSupportPhone={phone}" in ISS, (
        "ISS 未声明 AppSupportPhone，_is1 登记无支持电话")
    # NSI registers HelpTelephone on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "HelpTelephone" "{phone}"'
    ) in NSI, "NSI 卸载登记未写 HelpTelephone，支持信息无支持电话"
    # PS1 backfills HelpTelephone inside the same-dir sync for
    # the NSI entry and the ISS _is1 entries, same number.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "HelpTelephone"') == 2, (
        "PS1 覆盖旧登记未回填 HelpTelephone（NSI 项与 _is1 项）")
    assert sync.count(f'-Value "{phone}"') == 2, (
        "PS1 回填支持电话与三面统一号码不一致")
    # ISS backfills HelpTelephone in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the missing value).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count(f"'HelpTelephone', '{phone}'") >= 3, (
        "ISS 覆盖旧登记未回填 HelpTelephone（NSI 项与两蜂巢 _is1 项）")


def test_uninstall_entry_display_icon_backfill_all_faces() -> None:
    """Eighty-fifth C: DisplayIcon is the one uninstall-entry
    value both installer faces write on their own entry (ISS
    via UninstallDisplayIcon, NSI via WriteRegStr) that the
    63C cross-face same-dir sync never backfilled -- overlaying
    the same directory from another face refreshed every other
    value on the pre-existing NSI entry and on the _is1 hive
    Inno did not write this run, but left their icon missing
    or stale, so Apps & Features showed the default blank
    icon for the same product.  The PS1 and ISS same-dir
    syncs must backfill DisplayIcon on pre-existing same-dir
    entries of both faces, only when the icon file is present
    (never point at a missing file, same guard as Readme),
    and never create another face's entry.  The zip face owns
    no entry; its overlay path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # ISS declares the icon so Inno writes DisplayIcon on its
    # own _is1 entry; NSI registers it on its own entry.
    assert f"UninstallDisplayIcon={{app}}{bs}assets{bs}jarvis.ico" in ISS, (
        "ISS 未声明 UninstallDisplayIcon，_is1 登记无图标")
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "DisplayIcon" '
        f'"$INSTDIR{bs}assets{bs}jarvis.ico"'
    ) in NSI, "NSI 卸载登记未写 DisplayIcon，列表无图标"
    # PS1 backfills DisplayIcon inside the same-dir sync for
    # the NSI entry and the ISS _is1 entries, icon present only.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "DisplayIcon"') == 2, (
        "PS1 覆盖旧登记未回填 DisplayIcon（NSI 项与 _is1 项）")
    assert sync.count(
        f'(Join-Path $InstallDir "assets{bs}jarvis.ico")') >= 2, (
        "PS1 回填图标未指向随包 assets/jarvis.ico")
    # ISS backfills DisplayIcon in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the missing/stale icon).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'DisplayIcon',") >= 3, (
        "ISS 覆盖旧登记未回填 DisplayIcon（NSI 项与两蜂巢 _is1 项）")
    assert post.count(
        f"ExpandConstant('{{app}}{bs}assets{bs}jarvis.ico')") >= 3, (
        "ISS 回填图标未指向随包 assets/jarvis.ico")


def test_uninstall_entry_version_major_minor_all_faces() -> None:
    """Eighty-sixth C: the uninstall entries on all three faces
    carry only the DisplayVersion string; none writes the
    numeric VersionMajor/VersionMinor DWORDs that Windows
    Installer entries carry and inventory tooling (winget /
    Intune / SCCM ARP detection) reads for version checks, so
    the same product is invisible to numeric version detection
    however it was installed.  Worse, the 63C cross-face
    same-dir sync refreshes DisplayVersion on overlay, so once
    any face writes the numeric pair an overlay from another
    face would leave it stale (DisplayVersion 2.1 beside
    VersionMinor 0).  NSI must register the pair derived from
    ${VERSION} on its own entry before the finishing PS1
    (27C half-install completeness), and the PS1 and ISS
    same-dir syncs must backfill it on pre-existing same-dir
    entries of both faces, derived from the version source of
    truth (never hard-coded, never bogus on an unparseable
    version), and never create another face's entry.  The zip
    face owns no entry; its overlay path is the PS1 backfill.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # NSI derives major/minor from ${VERSION} (the injected
    # version.py truth) and registers both DWORDs on its own
    # entry; hard-coded numbers would go stale on a bump.
    assert '${WordFind} "${VERSION}" "." "+1"' in NSI, (
        "NSI 未从 ${VERSION} 派生主版本号")
    assert '${WordFind} "${VERSION}" "." "+2"' in NSI, (
        "NSI 未从 ${VERSION} 派生次版本号")
    assert f'WriteRegDWORD HKLM "{uninstall_key}" "VersionMajor"' in NSI, (
        "NSI 卸载登记未写 VersionMajor，数字版号检测读不到")
    assert f'WriteRegDWORD HKLM "{uninstall_key}" "VersionMinor"' in NSI, (
        "NSI 卸载登记未写 VersionMinor，数字版号检测读不到")
    # PS1 backfills the pair inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, parsed overflow-safe
    # from $Version (47C: a huge segment must not throw).
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert "[int]::TryParse" in sync, (
        "PS1 派生主/次版本号未用 TryParse 防段溢出抛错")
    assert sync.count('-Name "VersionMajor"') == 2, (
        "PS1 覆盖旧登记未回填 VersionMajor（NSI 项与 _is1 项）")
    assert sync.count('-Name "VersionMinor"') == 2, (
        "PS1 覆盖旧登记未回填 VersionMinor（NSI 项与 _is1 项）")
    # ISS derives the pair from {#AppVersion} through the
    # existing overflow-guarded segment parser and backfills
    # it in its same-dir sync: the NSI entry plus both _is1
    # hives (the hive Inno did not write this run would
    # otherwise keep the missing/stale numeric version; the
    # hive Inno did write is same-dir and gets it here too,
    # so no reliance on Inno writing it itself).
    assert "function AppVersionMajorMinor" in ISS, (
        "ISS 未从 {#AppVersion} 派生主/次版本号")
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'VersionMajor',") >= 3, (
        "ISS 覆盖旧登记未回填 VersionMajor（NSI 项与两蜂巢 _is1 项）")
    assert post.count("'VersionMinor',") >= 3, (
        "ISS 覆盖旧登记未回填 VersionMinor（NSI 项与两蜂巢 _is1 项）")


def test_uninstall_entry_language_all_faces() -> None:
    """Eighty-seventh C: the product UI is Chinese on every
    face (ISS defaults to chinesesimplified with no language
    dialog, english is only an installer-messages fallback;
    NSI ships SimpChinese only; the zip PS1 is Chinese), yet
    no face explicitly writes the standard Language DWORD
    (zh-CN, 2052) on its uninstall entry and the 63C
    cross-face same-dir sync never backfills it -- the NSI
    hand-written entry certainly lacks it, so inventory
    tooling reading ARP language cannot tell the product
    locale however it was installed, and overlaying from
    another face leaves the pre-existing entry missing or
    stale.  NSI must register Language 2052 on its own entry
    before the finishing PS1 (27C half-install completeness),
    and the PS1 and ISS same-dir syncs must backfill it on
    pre-existing same-dir entries of both faces (the ISS sync
    also covers its own hive's _is1 entry, so no reliance on
    Inno writing it itself), never creating another face's
    entry.  The zip face owns no entry; its overlay path is
    the PS1 backfill.  One product language everywhere:
    zh-CN, not the ISS english messages fallback.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # The product language is zh-CN on every face.
    assert 'Name: "chinesesimplified"' in ISS
    assert "ShowLanguageDialog=no" in ISS
    assert '!insertmacro MUI_LANGUAGE "SimpChinese"' in NSI
    # NSI registers Language on its own entry.
    assert (
        f'WriteRegDWORD HKLM "{uninstall_key}" "Language" 2052'
    ) in NSI, "NSI 卸载登记未写 Language，清单语言检测读不到"
    # PS1 backfills Language inside the same-dir sync for the
    # NSI entry and the ISS _is1 entries, same LCID.
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "Language"') == 2, (
        "PS1 覆盖旧登记未回填 Language（NSI 项与 _is1 项）")
    assert sync.count('-Name "Language" -Value 2052') == 2, (
        "PS1 回填语言与产品 zh-CN 2052 不一致")
    # ISS backfills Language in its same-dir sync: the NSI
    # entry plus both _is1 hives (the hive Inno did not write
    # this run would otherwise keep the missing/stale value).
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'Language', 2052") >= 3, (
        "ISS 覆盖旧登记未回填 Language（NSI 项与两蜂巢 _is1 项）")
    assert "'Language', 1033" not in post, (
        "ISS 把安装器英文文案回退误登记为产品语言")


def test_uninstall_entry_install_source_all_faces() -> None:
    """Eighty-eighth C: no face writes the standard ARP
    InstallSource value, so inventory/support tooling cannot
    tell where the installed copy was installed from however
    it was installed, and overlaying from another face leaves
    a pre-existing entry missing or stale.  NSI must register
    InstallSource=$EXEDIR on its own entry before the
    finishing PS1 (27C half-install completeness); the ISS
    same-dir sync must backfill ExpandConstant('{src}') on
    the NSI entry and both _is1 hives; the zip PS1 backfills
    $PSScriptRoot (the extracted source tree it runs from)
    on both entries.  The PS1 must not backfill under
    -SkipCopy: that is the NSI finishing run, which executes
    from $INSTDIR, so $PSScriptRoot there is the install dir
    itself and would clobber the true $EXEDIR source NSI just
    wrote.  Same-dir guard as above, never create another
    face's entry; the zip face owns no entry.
    """
    bs = chr(92)
    uninstall_key = (
        f"Software{bs}Microsoft{bs}Windows{bs}CurrentVersion"
        f"{bs}Uninstall{bs}Jarvis"
    )
    # NSI registers its own source dir on its own entry.
    assert (
        f'WriteRegStr HKLM "{uninstall_key}" "InstallSource" "$EXEDIR"'
    ) in NSI, "NSI 卸载登记未写 InstallSource，安装来源读不到"
    # PS1 backfills the zip source tree on both entries, but
    # never under -SkipCopy (NSI finishing run from $INSTDIR).
    sync = PS1.split("# 跨面卸载项版本同步", 1)[1].split(
        "# 升级环境下发", 1)[0]
    assert sync.count('-Name "InstallSource"') == 2, (
        "PS1 覆盖旧登记未回填 InstallSource（NSI 项与 _is1 项）")
    assert sync.count('-Name "InstallSource" -Value $PSScriptRoot') == 2, (
        "PS1 回填 InstallSource 不是 zip 源目录 $PSScriptRoot")
    assert sync.count("-not $SkipCopy") >= 2, (
        "PS1 -SkipCopy 收尾面会以安装目录冒充 InstallSource")
    # ISS backfills its setup source dir in the same-dir sync:
    # the NSI entry plus both _is1 hives.
    post = ISS.split("procedure CurStepChanged", 1)[1].split(
        "ProgramFallback", 1)[0]
    assert post.count("'InstallSource',") >= 3, (
        "ISS 覆盖旧登记未回填 InstallSource（NSI 项与两蜂巢 _is1 项）")
    assert post.count("ExpandConstant('{src}')") >= 3, (
        "ISS 回填 InstallSource 不是安装器源目录 {src}")


def test_installer_own_identity_consistent_all_faces() -> None:
    """Eighty-ninth C: the uninstall-entry identity was unified
    face by face (publisher 74C, display name 81C), but the
    installer binaries themselves still disagree. The ISS setup
    exe carries ProductName "Jarvis · 贾维斯", FileDescription
    "Jarvis · 贾维斯 安装程序" and LegalCopyright "Copyright (C)
    2026 LIUHAO GLOBAL" plus an OriginalFilename, while the NSI
    setup exe carries ProductName "Jarvis", FileDescription
    "Jarvis <version> 安装器", LegalCopyright "LIUHAO GLOBAL"
    and no OriginalFilename/InternalName at all; neither exe
    declares InternalName. Explorer properties, SmartScreen and
    inventory tooling therefore see two different products
    depending on which face the user downloaded, and a renamed
    NSI setup cannot be traced back to its original file name.
    The NSI window titles and the zip PS1 banner likewise say
    plain "Jarvis <version> 安装器" instead of the one product
    name. All three faces must present the same installer
    identity; OriginalFilename stays each exe's own output name
    (the two faces ship differently named files on purpose).
    """
    # ISS version resource is the canonical identity; it only
    # lacks InternalName.
    assert "VersionInfoProductName={#AppName}" in ISS
    assert "VersionInfoDescription={#AppName} 安装程序" in ISS
    assert "VersionInfoCopyright=Copyright (C) 2026 {#AppPublisher}" in ISS
    assert (
        "VersionInfoOriginalFileName=Jarvis-Setup-{#AppVersion}.exe" in ISS
    )
    assert "VersionInfoInternalName=Jarvis-Setup" in ISS, (
        "ISS 安装器版本资源缺 InternalName")
    # NSI version resource must carry the same identity, with
    # OriginalFilename matching its own OutFile name.
    assert 'VIAddVersionKey "ProductName" "Jarvis · 贾维斯"' in NSI, (
        "NSI 安装器 ProductName 与 ISS 不一致")
    assert (
        'VIAddVersionKey "FileDescription" "Jarvis · 贾维斯 安装程序"'
        in NSI
    ), "NSI 安装器 FileDescription 与 ISS 不一致"
    assert (
        'VIAddVersionKey "LegalCopyright" '
        '"Copyright (C) 2026 LIUHAO GLOBAL"' in NSI
    ), "NSI 安装器 LegalCopyright 与 ISS 不一致"
    assert (
        'VIAddVersionKey "OriginalFilename" '
        '"Jarvis-${VERSION}-Setup.exe"' in NSI
    ), "NSI 安装器缺 OriginalFilename，改名后溯源不到原文件名"
    assert 'VIAddVersionKey "InternalName" "Jarvis-Setup"' in NSI, (
        "NSI 安装器版本资源缺 InternalName")
    assert 'OutFile "../dist/Jarvis-${VERSION}-Setup.exe"' in NSI
    # Window titles / banner present the same product name.
    assert 'Name "Jarvis · 贾维斯 ${VERSION}"' in NSI, (
        "NSI 安装器窗口标题不是统一产品名")
    assert (
        '!define MUI_WELCOMEPAGE_TITLE "安装 Jarvis · 贾维斯 ${VERSION}"'
        in NSI
    ), "NSI 欢迎页标题不是统一产品名"
    assert (
        '!define MUI_FINISHPAGE_TITLE "Jarvis · 贾维斯 ${VERSION} 已安装"'
        in NSI
    ), "NSI 完成页标题不是统一产品名"
    assert '"Jarvis · 贾维斯 $Version 安装程序"' in PS1, (
        "zip PS1 横幅不是统一产品名/安装程序口径")


def test_shortcut_metadata_consistent_all_faces() -> None:
    """Ninetieth C: the same start-menu/desktop shortcuts carry
    different metadata depending on the install face. The zip PS1
    (which the NSI face also runs with -SkipCopy to finish) sets
    target, arguments, working directory, Jarvis icon and a
    Description tooltip on every group/top-level link. The ISS
    [Icons] entries lag: 使用说明 has no WorkingDir/IconFilename/
    Comment, 许可证与合规材料（离线） and both 测试证书工具
    entries have no IconFilename (generic icons in the start
    menu), 卸载 has no WorkingDir/Comment and the desktop link
    has no Comment, so ISS-installed shortcuts show generic
    icons, empty tooltips and a default working directory where
    the other faces show the branded, described link. Every ISS
    [Icons] entry must carry WorkingDir, IconFilename and Comment
    like the PS1-created links; NSI must keep delegating shortcut
    creation to that same PS1 finisher (no own CreateShortCut
    with divergent metadata).
    """
    icons = ISS[ISS.index("\n[Icons]\n"):ISS.index("\n[Run]\n")]
    entries = [ln for ln in icons.splitlines()
               if ln.startswith('Name: "')]
    assert len(entries) == 9, entries
    for entry in entries:
        assert 'WorkingDir: "' in entry, entry
        assert 'IconFilename: "{app}\\assets\\jarvis.ico"' in entry, entry
        assert 'Comment: "' in entry, entry
    # Tooltip text matches the PS1 Description for the same links.
    for text in ("启动贾维斯（关窗后驻留托盘，服务继续运行）",
                 "首次使用说明", "卸载贾维斯"):
        assert f'Comment: "{text}"' in icons, text
        assert f'Desc = "{text}"' in PS1 or \
            f'Description = "{text}"' in PS1, text
    # PS1 reference face sets all three on every link it creates.
    assert "$sc.WorkingDirectory = $InstallDir" in PS1
    assert "$sc.IconLocation = $icon; $sc.Description" in PS1
    assert "$sc.WorkingDirectory = $entry.Work" in PS1
    assert "$sc.IconLocation = $entry.Icon" in PS1
    assert "$sc.Description = $entry.Desc" in PS1
    # NSI face delegates to the same PS1 finisher, no own links.
    assert "CreateShortCut" not in NSI
    assert "-SkipCopy -SetupMutexHeld" in NSI


def test_start_menu_top_level_link_all_faces() -> None:
    """Ninety-first C: the zip PS1 face creates a top-level
    Programs\\Jarvis.lnk next to the Jarvis group (and the NSI
    face inherits it by running that same PS1 finisher), but the
    ISS face only ever created the group links plus desktop --
    the same product installed through ISS has no top-level
    start-menu entry where the other two faces do. ISS already
    knows this link everywhere else: [UninstallDelete] deletes
    it from both user and common Programs, and the /NOICONS
    opt-out sweep deletes it too; only creation is missing.
    The ISS [Icons] entry must create {autoprograms}\\Jarvis
    with the same target/metadata as the PS1 top link, guarded
    so /NOICONS still creates nothing and a /GROUP=<other>
    acceptance install stays isolated from the real top-level
    link (the group-name guard the [Icons] group entries get
    for free from {group}).
    """
    icons = ISS[ISS.index("\n[Icons]\n"):ISS.index("\n[Run]\n")]
    top = [ln for ln in icons.splitlines()
           if ln.startswith('Name: "{autoprograms}\\Jarvis"')]
    assert len(top) == 1, top
    entry = top[0]
    assert 'Filename: "{app}\\runtime\\pythonw.exe"' in entry, entry
    assert 'Parameters: """{app}\\scripts\\jarvis_desktop.py"" app"' in entry
    assert 'WorkingDir: "{app}"' in entry, entry
    assert 'IconFilename: "{app}\\assets\\jarvis.ico"' in entry, entry
    assert 'Comment: "启动贾维斯（关窗后驻留托盘，服务继续运行）"' in entry
    assert "Check: StartMenuTopLinkWanted" in entry, entry
    # Guard: opt-out creates nothing; non-default group (acceptance
    # isolation) must not touch the real top-level link.
    assert "function StartMenuTopLinkWanted: Boolean;" in ISS
    guard = ISS[ISS.index("function StartMenuTopLinkWanted"):]
    guard = guard[:guard.index("\nend;")]
    assert "not WizardNoIcons" in guard, guard
    assert "WizardGroupValue = 'Jarvis'" in guard, guard
    # PS1 reference face creates the same top-level link (NSI face
    # delegates to that finisher, asserted in the 90C test).
    assert '$programsLink = Join-Path ' in PS1
    assert '"Programs")) "Jarvis.lnk"' in PS1
    assert "$topLinks += $programsLink" in PS1
    # Deletion side already covers it on every face.
    assert 'Name: "{userprograms}\\Jarvis.lnk"' in ISS
    assert 'Name: "{commonprograms}\\Jarvis.lnk"' in ISS
    assert 'Delete "$SMPROGRAMS\\Jarvis.lnk"' in NSI


def test_cert_tool_guidance_start_menu_optout_all_faces() -> None:
    """Ninety-second C: cert-tool guidance must survive the
    start-menu opt-out on every face. The NSI welcome text
    already names the fallback (run signing\\信任签名证书.cmd
    under /NOSTARTMENU) and the zip PS1 completion message
    branches on -NoStartMenuShortcut the same way, but the ISS
    welcome (both data-dir branches) unconditionally told the
    user to run the start-menu 测试证书工具（安装信任） link --
    a /NOICONS install (AllowNoIcons, 56C) creates no group
    links, so the first screen pointed at a shortcut that will
    not exist, and BEFORE-INSTALL.txt said the same. The ISS
    welcome must branch on WizardNoIcons, and the pre-install
    note must name the /NOICONS fallback, matching NSI/PS1.
    """
    # Premise: ISS opt-out exists and the group link is the
    # normal-path entry the guidance refers to.
    assert "AllowNoIcons=yes" in ISS
    assert 'Name: "{group}\\测试证书工具（安装信任）"' in ISS
    # ISS welcome branches on the opt-out, both welcome variants
    # consume the branched hint (no unconditional start-menu
    # sentence left in either branch).
    welcome = ISS[ISS.index("procedure InitializeWizard"):]
    welcome = welcome[:welcome.index("WizardForm.WelcomeLabel2.Caption")]
    assert "if WizardNoIcons then" in welcome, welcome
    assert (
        "如需本机信任，装完后主动运行安装目录 signing 下的"
        "「信任签名证书.cmd」" in welcome
    ), "ISS /NOICONS 首屏未指 signing 下的证书工具"
    assert (
        "如需本机信任，装完后主动运行开始菜单"
        "「测试证书工具（安装信任）」" in welcome
    ), "ISS 正常首屏证书工具指引丢失"
    assert welcome.count("+ CertTrustHint +") == 2, welcome
    # NSI reference face: welcome names the /NOSTARTMENU fallback.
    nsi_welcome = NSI[NSI.index("MUI_WELCOMEPAGE_TEXT"):]
    nsi_welcome = nsi_welcome[:nsi_welcome.index("\n")]
    assert "/NOSTARTMENU" in nsi_welcome, nsi_welcome
    assert "signing 下的「信任签名证书.cmd」" in nsi_welcome
    # PS1 reference face: completion message branches on the
    # opt-out switch between the two entry points.
    done = PS1[PS1.index('Write-Host "安装完成。"'):]
    assert "if ($NoStartMenuShortcut)" in done
    assert "运行安装目录 signing 下的「信任签名证书.cmd」" in done
    assert "运行开始菜单「测试证书工具（安装信任）」" in done
    # Pre-install note shown by the ISS wizard names the same
    # /NOICONS fallback instead of only the start-menu link.
    before = (ROOT / "installer/assets/BEFORE-INSTALL.txt").read_text(
        encoding="utf-8")
    assert "/NOICONS" in before, "BEFORE-INSTALL 未给 /NOICONS 证书工具回退入口"
    assert "signing 下的" in before
    assert "「信任签名证书.cmd」" in before


def test_desktop_link_single_name_cross_face_overlay() -> None:
    """Ninety-third C: a normal (non-opt-out) cross-face overlay
    leaves two desktop icons for the same target.  The ISS face
    creates {autodesktop}\\Jarvis · 贾维斯.lnk (AppName) while
    the zip PS1 face (and NSI via its finisher) creates
    Desktop\\Jarvis.lnk; each face only deletes the other name
    on the opt-out path (59C/70C), so ISS-then-zip or
    zip-then-ISS with the desktop shortcut enabled ends with
    both links side by side.  The start-menu group already
    dedupes this way (PS1 clears the stale known set incl. the
    AppName variants before rebuild, ISS [InstallDelete] clears
    the whole group) and the top-level link shares one name;
    the desktop must do the same: whichever face installs with
    the desktop link enabled removes the other face's name from
    both the user and common desktop, keeping exactly one.
    """
    # Premise: the two faces create different desktop names.
    assert 'Name: "{autodesktop}\\{#AppName}"' in ISS
    assert '#define AppName "Jarvis · 贾维斯"' in ISS
    assert '"Desktop")) "Jarvis.lnk"' in PS1
    # ISS normal path: desktopicon selected deletes the PS1 name
    # from both desktop locations (the opt-out branch already
    # deletes both names; the selected branch must delete the
    # foreign name only, never its own AppName link).
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    assert "if WizardIsTaskSelected('desktopicon') then" in post, (
        "ISS 桌面链正常路径未清 PS1 名 Jarvis.lnk，换面覆盖留双图标")
    selected = post[post.index(
        "if WizardIsTaskSelected('desktopicon') then"):]
    selected = selected[:selected.index("if WizardNoIcons then")]
    assert ("TrackStaleLinkDelete(ExpandConstant('{userdesktop}\\Jarvis.lnk'))"
            in selected), selected
    assert ("TrackStaleLinkDelete(ExpandConstant('{commondesktop}\\Jarvis.lnk'))"
            in selected), selected
    assert "Jarvis · 贾维斯.lnk" not in selected, selected
    # PS1 normal path: desktop link enabled deletes the ISS
    # AppName link from both desktop locations before creating
    # its own Jarvis.lnk (common location may need admin;
    # failure must not block the install, same as opt-out).
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    normal = shortcuts[shortcuts.index("} else {",
                                       shortcuts.index(
                                           "if ($NoDesktopShortcut)")):]
    normal = normal[:normal.index("foreach ($link in $topLinks)")]
    assert "Jarvis · 贾维斯.lnk" in normal, (
        "PS1 桌面链正常路径未清 ISS AppName 名，换面覆盖留双图标")
    assert "CommonDesktopDirectory" in normal, normal
    assert "Remove-Item" in normal, normal
    assert "SilentlyContinue" in normal, normal
    assert "$topLinks += $desktopLink" in normal, normal
    # NSI face delegates shortcut creation to the same PS1
    # finisher, so it inherits the dedupe (no own link code).
    assert "CreateShortCut" not in NSI
    assert "-SkipCopy -SetupMutexHeld" in NSI


def test_start_menu_single_location_cross_face_overlay() -> None:
    """Ninety-fourth C: a normal cross-face overlay leaves the
    start-menu set in both shell locations.  The ISS face creates
    the top-level link and Jarvis group under {autoprograms}/
    {group} -- common Programs in all-users mode, per-user
    otherwise -- while the zip PS1 face (NSI via its finisher)
    always creates the per-user set.  Each face only deletes the
    other location's set on the opt-out path (70C), so an
    all-users ISS install overlaid by zip/NSI (or a per-user set
    overlaid by all-users ISS) ends with duplicate top-level
    links and a merged group holding both name variants, the
    stale half pointing at the same tree with old metadata.
    The desktop already dedupes this way (93C); the start menu
    must do the same: whichever face installs with the start
    menu enabled removes the known set from the location it did
    not just create into, keeping exactly one set.  The ISS
    all-users /NOICONS path also never deleted the per-user
    group set ([InstallDelete] {group} resolves to the common
    group there), so opt-out must clear both locations.
    /GROUP= acceptance installs stay isolated (group-name
    guard, same as the top-level link creation guard)."""
    group = (
        "Jarvis.lnk", "使用说明.lnk", "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk", "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk", "卸载 Jarvis.lnk",
        "Jarvis · 贾维斯.lnk", "卸载 Jarvis · 贾维斯.lnk",
    )
    # Premise: ISS creates mode-dependent, PS1 always per-user.
    assert 'Name: "{autoprograms}\\Jarvis"' in ISS
    assert 'Name: "{group}\\{#AppName}"' in ISS
    assert 'GetFolderPath("Programs")) "Jarvis"' in PS1
    # ISS normal path: start menu enabled deletes the known set
    # from the other location (per-user set in all-users mode,
    # common set otherwise), group-name guarded so /GROUP=
    # acceptance installs never touch the real Jarvis group.
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    assert ("if (not WizardNoIcons) and "
            "(WizardGroupValue = 'Jarvis') then") in post, (
        "ISS 开始菜单正常路径未清另一位置已知集，换面覆盖留双套")
    normal = post[post.index(
        "if (not WizardNoIcons) and (WizardGroupValue = 'Jarvis') then"):]
    assert "IsAdminInstallMode" in normal, normal
    for const in ("{userprograms}", "{commonprograms}"):
        assert (f"TrackStaleLinkDelete(ExpandConstant('{const}\\Jarvis.lnk'))"
                in normal), const
        for name in group:
            assert (f"TrackStaleLinkDelete(ExpandConstant("
                    f"'{const}\\Jarvis\\{name}'))") in normal, (
                const, name)
        assert (f"TrackStaleGroupDirDelete(ExpandConstant('{const}\\Jarvis'))"
                in normal), const
    # ISS opt-out: /NOICONS clears both locations, including
    # the per-user group set the all-users {group} clear misses.
    optout = post[post.index("if WizardNoIcons then"):]
    optout = optout[:optout.index(
        "if (not WizardNoIcons) and (WizardGroupValue = 'Jarvis') then")]
    for name in group:
        assert (f"TrackStaleLinkDelete(ExpandConstant("
                f"'{{userprograms}}\\Jarvis\\{name}'))") in optout, name
    assert "TrackStaleGroupDirDelete(ExpandConstant('{userprograms}\\Jarvis'))" \
        in optout
    # PS1 normal path: the common set is foreign in both modes
    # (enabled builds the per-user set, opt-out builds none),
    # so the common cleanup must not be gated on opt-out.
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    assert "if ($NoStartMenuShortcut) {\n  $commonProgramsDir" \
        not in shortcuts, (
            "PS1 公共开始菜单清理仍只在 opt-out 时执行，"
            "正常换面覆盖留双套")
    common = shortcuts[shortcuts.index(
        'GetFolderPath("CommonPrograms")'):]
    assert "$commonTopLink" in common, common
    assert "$staleGroupLinks" in common, common
    assert "SilentlyContinue" in common, common
    # NSI face delegates shortcut creation to the same PS1
    # finisher, so it inherits the dedupe (no own link code).
    assert "CreateShortCut" not in NSI
    assert "-SkipCopy -SetupMutexHeld" in NSI
    # NSI compile premise (94C): ${WordFind} needs its own
    # include; packaging/build_release.py runs bare makensis
    # with no injection, so a missing include breaks the NSI
    # face build outright (86C added the use, not the include).
    assert "${WordFind}" in NSI
    assert '!include "WordFunc.nsh"' in NSI, (
        "NSI 用 ${WordFind} 却未 include WordFunc.nsh，"
        "裸 makensis 编不过")


def test_uninstall_data_delete_offer_all_faces() -> None:
    """Ninety-fifth C: uninstall data-deletion offer parity.
    BEFORE-INSTALL promises every face asks once whether to
    also delete the data directory (default No, two explicit
    confirmations, silent keeps data).  Only the ISS face
    kept that promise: the NSI uninstaller silently kept the
    data with no offer at all, so an NSI user who wanted a
    clean removal (account DB, JWT/model keys, Key ciphertext)
    had no supported path short of hunting the directory by
    hand, and the zip manual-uninstall guidance never
    mentioned the optional data deletion either.  The NSI
    face must offer the same double-confirm deletion of the
    owned data directory it already resolves for trace
    cleanup, guarded so a tampered marker can never aim the
    recursive delete at the install tree, a system root, or
    a parent of either; silent uninstall keeps data."""
    # Premise: ISS offers, default No, silent keeps.
    assert "是否同时删除下面这些数据目录" in ISS
    assert "MB_YESNO or MB_DEFBUTTON2" in ISS
    assert "if UninstallSilent then" in ISS
    before = (ROOT / "installer/assets/BEFORE-INSTALL.txt").read_text(
        encoding="utf-8-sig")
    assert "是否同时删除数据" in before
    assert "连续两次确认" in before
    # NSI: dedicated offer function with silent + ownership
    # guards before any prompt or recursive delete.
    assert "Function un.JarvisOfferDeleteData" in NSI, (
        "NSI 卸载无删数据询问，与 ISS/BEFORE-INSTALL 承诺不一致")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "${If} ${Silent}" in offer, "NSI 静默卸载必须保留数据、不询问"
    assert offer.index("${If} ${Silent}") < offer.index("MessageBox")
    # Guards: non-empty, longer than a drive root, exists,
    # never the install tree or a system/user root, never a
    # parent of the install tree (tampered marker defence).
    for guard in (
        '$JarvisDataDir == ""',
        "$R0 <= 3",
        '${FileExists} "$JarvisDataDir\\*.*"',
        "$JarvisDataDir == $INSTDIR",
        "$JarvisDataDir == $WINDIR",
        "$JarvisDataDir == $PROFILE",
        "$JarvisDataDir == $LOCALAPPDATA",
    ):
        assert guard in offer, guard
        assert offer.index(guard) < offer.index("MessageBox"), guard
    # Two confirmations, both defaulting to No, sensitive
    # contents named like the ISS prompt; the recursive
    # delete happens only after the second Yes.
    assert offer.count("MB_YESNO|MB_ICONEXCLAMATION|MB_DEFBUTTON2") == 1
    assert offer.count("MB_YESNO|MB_ICONSTOP|MB_DEFBUTTON2") == 1
    assert "是否同时删除数据目录" in offer
    assert "二次确认" in offer
    assert "JWT 签名密钥" in offer
    assert "模型 Key 密文" in offer
    assert offer.count('RMDir /r "$JarvisDataDir"') == 1
    assert (offer.index("二次确认")
            < offer.index('RMDir /r "$JarvisDataDir"'))
    # Wired into the uninstall section after the program tree
    # is gone, reusing the owned data dir resolved by the
    # trace cleanup (marker/registry read before tree delete).
    uninst = NSI[NSI.index('Section "Uninstall"'):]
    assert "Call un.JarvisCleanDataTraces" in uninst
    assert "Call un.JarvisOfferDeleteData" in uninst, (
        "NSI 卸载段未调用删数据询问")
    assert (uninst.index('RMDir /r "$INSTDIR"')
            < uninst.index("Call un.JarvisOfferDeleteData"))
    # Zip face: manual guidance gains the same optional,
    # double-confirmed data deletion as its final step.
    assert "是否同时删除数据目录" in PS1, (
        "zip 手动卸载指引未提可选删数据")
    assert "连续两次确认" in PS1
    assert "默认保留" in PS1


def test_uninstall_stop_failure_aborts_all_faces() -> None:
    """Ninety-sixth C: uninstall stop-failure parity.

    Install/upgrade on every face aborts before writing when
    the running Jarvis cannot be stopped cleanly, and the NSI
    uninstaller does the same before deleting anything
    (JarvisStopRunning Abort).  The ISS uninstaller was the
    lone exception: CurUninstallStepChanged only warned and
    kept deleting into locked files, and a silent uninstall
    skipped even that check ([UninstallRun] stop ignores its
    exit code), so it could report success over a locked,
    still-loginable residue.  The ISS face must fail closed
    in InitializeUninstall (after the setup mutex, before
    any deletion; missing runtime skips like NSI; silent
    aborts without a dialog), the warn-and-continue block
    must go, and the zip manual-uninstall guidance must
    state the same gate."""
    # Premise: NSI uninstall aborts on stop failure, before
    # the tree delete; install faces already abort too.
    macro = NSI.split("!macro JarvisStopRunning", 1)[1].split(
        "!macroend", 1)[0]
    assert "Abort" in macro
    uninst = NSI[NSI.index('Section "Uninstall"'):]
    assert uninst.index("JarvisStopRunning") < uninst.index(
        'RMDir /r "$INSTDIR"')
    assert "未能停干净" in PS1 and "throw" in PS1
    # ISS: fail-closed stop check in InitializeUninstall,
    # after acquiring the mutex and before returning True.
    init_un = ISS[ISS.index("function InitializeUninstall"):]
    init_un = init_un[:init_un.index("function DeleteStartupProbes")]
    assert "-m src.desktop stop" in init_un, (
        "ISS 卸载初始化未做停服校验，停不干净仍继续删树")
    assert init_un.index("AcquireSetupMutex") < init_un.index(
        "-m src.desktop stop"), "停服校验须在持互斥之后"
    # Missing runtime skips (partial install), like NSI.
    assert "FileExists(ExpandConstant('{app}\\runtime\\python.exe'))" \
        in init_un
    # Exec failure or nonzero stop code aborts the uninstall
    # (Result := False) with nothing deleted; silent shows
    # no dialog but still aborts.
    stop_block = init_un[init_un.index("-m src.desktop stop"):]
    assert "StopCode <> 0" in stop_block
    assert "Result := False" in stop_block, (
        "ISS 停不干净须中止卸载（同 NSI Abort），不得警告继续")
    assert "未删除任何文件" in stop_block
    assert "if not UninstallSilent then" in stop_block
    # The old warn-and-continue path is gone, silent or not.
    assert "卸载会继续，但部分文件可能删不掉" not in ISS, (
        "ISS 卸载仍有警告继续删树的旧路径")
    # Zip face: manual guidance states the same gate before
    # the autostart/cert/tree-delete steps.
    assert "停不干净" in PS1.split("[CmdletBinding()]")[0], (
        "zip 手动卸载指引未写停不干净不得删树")
    header = PS1.split("[CmdletBinding()]")[0]
    assert header.index("停不干净") < header.index("移除测试证书.cmd")


def test_uninstall_data_delete_failure_surfaced_all_faces() -> None:
    """Ninety-seventh C: data-delete failure must not claim success.

    After the double confirmation, every face deletes a data
    directory that may hold the JWT signing key, model master
    key and API-key ciphertext.  The NSI face printed
    "deleted" unconditionally after RMDir /r, the ISS face
    ignored DelTree's result, and the zip manual guidance
    never told the user to verify -- a locked residue could
    survive while the user believed the secrets were gone.
    Each face must re-check that the directory is actually
    gone and warn explicitly when it remains."""
    # NSI: existence re-check after RMDir, before the success
    # line; residue warns and sets a nonzero error level.
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    rmdir = offer.index('RMDir /r "$JarvisDataDir"')
    after = offer[rmdir:]
    assert 'IfFileExists "$JarvisDataDir\\*.*"' in after or \
        '${FileExists} "$JarvisDataDir\\*.*"' in after, (
        "NSI 删数据目录后未复核残留，无条件报已删")
    assert after.index("数据目录未能完全删除") < after.index(
        "已按两次确认删除数据目录"), (
        "NSI 残留警告须在成功文案之前分流")
    assert "SetErrorLevel 1" in after, (
        "NSI 数据目录残留须非零退出，不得报卸载成功")
    # ISS: DelTree result re-checked per candidate; any
    # remaining directory is named in a warning, not silence.
    post = ISS[ISS.index("CurUninstallStep = usPostUninstall"):]
    assert "DelTree(Dir, True, True, True);" in post
    del_block = post[post.index("DelTree(Dir, True, True, True);"):]
    assert "DirExists(Dir)" in del_block, (
        "ISS 删数据目录后未复核残留")
    assert "数据目录未能完全删除" in del_block, (
        "ISS 数据目录残留未显性告知")
    # Zip face: manual guidance tells the user to verify the
    # directory is gone and not assume secrets are cleared.
    header = PS1.split("[CmdletBinding()]")[0]
    assert "确认数据目录已完全删除" in header, (
        "zip 手动卸载指引未写删后复核")
    assert header.index("连续两次确认") < header.index(
        "确认数据目录已完全删除")


def test_uninstall_program_tree_delete_failure_surfaced_all_faces() -> None:
    """Ninety-eighth C: program-tree delete failure must not
    claim success.  The ISS face registers owned files it
    could not delete (UninstallResidue) and names them in
    usPostUninstall.  The NSI face ran RMDir /r "$INSTDIR"
    with no re-check at all -- after the shortcuts and
    registry entries were already deleted -- so a locked
    residue (runtime, signing tools, data-dir.txt) became
    an orphan with no entry point while the uninstaller
    reported success and exit 0.  The zip manual guidance
    likewise never told the user to verify the program
    directory is actually gone.  Each face must surface a
    remaining program tree explicitly."""
    # Premise: ISS surfaces owned-file residue by name.
    assert "UninstallResidue" in ISS
    assert "以下文件这次没能删掉" in ISS
    # NSI: existence re-check after the tree RMDir, before
    # the data-delete offer; residue warns (interactive
    # dialog, silent log only) and sets a nonzero error
    # level so silent uninstall cannot report success.
    uninst = NSI[NSI.index('Section "Uninstall"'):]
    rmdir = uninst.index('RMDir /r "$INSTDIR"')
    after = uninst[rmdir:]
    assert 'IfFileExists "$INSTDIR\\*.*"' in after or \
        '${FileExists} "$INSTDIR\\*.*"' in after, (
        "NSI 删程序目录后未复核残留，无条件报卸载成功")
    assert "程序目录未能完全删除" in after, (
        "NSI 程序目录残留未显性告知")
    assert after.index("程序目录未能完全删除") < after.index(
        "Call un.JarvisOfferDeleteData"), (
        "NSI 程序目录残留警告须在删数据询问之前")
    assert "SetErrorLevel 1" in after, (
        "NSI 程序目录残留须非零退出，不得报卸载成功")
    assert "${IfNot} ${Silent}" in after or \
        "${If} ${Silent}" in after, (
        "NSI 静默卸载残留警告不得弹框、只记日志与退出码")
    # Zip face: manual guidance tells the user to verify the
    # program directory is gone right after deleting it,
    # before the shortcut/registry cleanup step.
    header = PS1.split("[CmdletBinding()]")[0]
    assert "确认程序目录已完全删除" in header, (
        "zip 手动卸载指引未写程序目录删后复核")
    assert header.index("再直接删除程序目录") < header.index(
        "确认程序目录已完全删除") < header.index(
        "删除桌面与开始菜单")


def test_uninstall_cert_remove_failure_aborts_all_faces() -> None:
    """Ninety-ninth C: owned-cert removal failure must abort.

    Every face removes the owned test certificate before
    deleting the program tree (72C), because the removal
    tool lives inside that tree.  But no face checked the
    result: the ISS [UninstallRun] entry ignores its exit
    code, the NSI section only DetailPrinted a warning and
    kept deleting, and the zip manual guidance never told
    the user to confirm.  A failed removal therefore left
    the self-signed certificate trusted on the machine,
    deleted the only clean removal tool, and still
    reported uninstall success.  Like the stop failure
    (96C), cert-removal failure must abort before anything
    is deleted (missing tool/cert in a partial tree skips;
    silent aborts without a dialog), and the zip guidance
    must state the same gate.
    """
    # ISS: fail-closed cert check in InitializeUninstall,
    # after the stop check, before any deletion.
    init_un = ISS[ISS.index("function InitializeUninstall"):]
    init_un = init_un[:init_un.index("function DeleteStartupProbes")]
    assert "trust-jarvis-signing.ps1" in init_un, (
        "ISS 卸载初始化未校验移除证书结果，失败仍继续删树")
    assert init_un.index("-m src.desktop stop") < init_un.index(
        "trust-jarvis-signing.ps1"), "证书校验须在停服校验之后"
    assert "-Action Remove -Yes" in init_un
    # Partial tree (tool or .cer missing) skips, like NSI.
    assert "FileExists(ExpandConstant(" \
        "'{app}\\signing\\trust-jarvis-signing.ps1'))" in init_un
    assert "FileExists(ExpandConstant(" \
        "'{app}\\signing\\Jarvis-CodeSigning.cer'))" in init_un
    cert_block = init_un[init_un.index("trust-jarvis-signing.ps1"):]
    assert "CertCode <> 0" in cert_block
    assert "Result := False" in cert_block, (
        "ISS 移除证书失败须中止卸载，不得警告继续")
    assert "证书可能仍被本机信任" in cert_block
    assert "未删除任何文件" in cert_block
    assert "if not UninstallSilent then" in cert_block
    # NSI: cert failure aborts before the tree delete; the
    # old warn-and-continue wording is gone; silent logs
    # only.  Partial tree (missing .cer) skips.
    uninst = NSI[NSI.index('Section "Uninstall"'):]
    cert = uninst.index("trust-jarvis-signing.ps1")
    cert_seg = uninst[cert:uninst.index(
        "Call un.JarvisCleanAutostartOrphan")]
    assert "Jarvis-CodeSigning.cer" in cert_seg, (
        "NSI 证书移除须以工具与 .cer 同在为前提，半删树跳过")
    assert cert_seg.index("Jarvis-CodeSigning.cer") < cert_seg.index(
        "-Action Remove -Yes")
    assert "卸载已中止：移除自有测试证书失败" in cert_seg, (
        "NSI 移除证书失败未中止卸载")
    assert "Abort" in cert_seg
    assert "证书可能仍被本机信任" in cert_seg
    assert "未删除任何文件" in cert_seg
    assert "${IfNot} ${Silent}" in cert_seg, (
        "NSI 静默卸载证书失败不得弹框、只记日志并中止")
    assert "移除自有测试证书失败（trust-jarvis-signing.ps1 返回 $0），卸载继续" not in cert_seg, (
        "NSI 移除证书失败仍有警告继续删树的旧路径")
    assert cert < uninst.index('RMDir /r "$INSTDIR"')
    # Zip face: manual guidance states the same gate --
    # confirm removal succeeded before deleting the tree.
    header = PS1.split("[CmdletBinding()]")[0]
    assert "确认测试证书已移除" in header, (
        "zip 手动卸载指引未写确认证书已移除")
    assert "移除失败时不要删除" in header
    assert header.index("移除测试证书.cmd") < header.index(
        "移除失败时不要删除") < header.index(
        "再直接删除程序目录")


def test_uninstall_auto_login_delete_failure_surfaced_all_faces() -> None:
    """Hundredth C: auto-login credential deletion failure must
    surface on every face.

    The passwordless-login family (71C) is deleted
    unconditionally so keeping the data directory and
    reinstalling cannot silently restore passwordless login.
    But no face checked the result: the ISS bare DeleteFile
    calls ignore their return value and never register in
    UninstallResidue (unlike the compliance files in the same
    procedure, which go through TryDeleteOwnedFile), the NSI
    trace cleaner Deletes without rechecking, and the zip
    manual guidance step 5 has no confirm-deleted gate
    (steps 2/3/6 gained theirs in 99C/98C/97C).  A locked
    credential (desktop shell / antivirus holding it)
    therefore survived a "successful" uninstall, and
    reinstalling on the kept data silently restored
    passwordless login -- contradicting the ISS prompt's
    promise that reinstalling still requires logging in.
    Like the data/program-tree deletion failures (97C/98C),
    every face must delete-then-verify and surface any
    residue explicitly (silent uninstall logs / nonzero
    exit only, no dialog).
    """
    family = (
        "auto-login.bin",
        "auto-login.tmp",
        "auto-login-consent.json",
        "auto-login-consent.tmp",
    )
    # ISS: each family member goes through TryDeleteOwnedFile
    # so a locked file lands in the UninstallResidue list
    # surfaced at usPostUninstall; no bare DeleteFile remains.
    iss_uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    owned = iss_uninstall.index("if UninstallDataDirOwned")
    post = iss_uninstall.index("if CurUninstallStep = usPostUninstall")
    for name in family:
        needle = (
            f"TryDeleteOwnedFile(UninstallDataDir + "
            f"'\\desktop\\{name}');"
        )
        assert needle in iss_uninstall, (
            f"ISS 免密凭据 {name} 未走残留登记删除，失败静默")
        assert owned < iss_uninstall.index(needle) < post, name
        bare = f"DeleteFile(UninstallDataDir + '\\desktop\\{name}');"
        assert bare not in iss_uninstall, (
            f"ISS 免密凭据 {name} 仍有裸 DeleteFile 静默路径")
    # NSI: after the four Deletes, recheck existence and
    # surface residue with warning + nonzero exit; silent
    # uninstall logs only.
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    last_delete = clean.index(
        'Delete "$JarvisDataDir\\desktop\\auto-login-consent.tmp"')
    recheck = clean[last_delete:]
    for name in family:
        assert (
            f'${{FileExists}} "$JarvisDataDir\\desktop\\{name}"'
            in recheck
        ), f"NSI 免密凭据 {name} 删后未复核"
    assert "免密登录凭据未能完全删除" in recheck, (
        "NSI 免密凭据残留未显性警告")
    assert "静默恢复免密登录" in recheck
    assert "${IfNot} ${Silent}" in recheck, (
        "NSI 静默卸载免密凭据残留不得弹框、只记日志")
    assert "SetErrorLevel 1" in recheck, (
        "NSI 免密凭据残留须非零退出，不得报卸载成功")
    # Zip face: manual guidance step 5 states the same
    # confirm-deleted gate before the data-directory step.
    header = PS1.split("[CmdletBinding()]")[0]
    assert "确认这一族已完全删除" in header, (
        "zip 手动卸载指引第5步未写确认免密凭据族已删除")
    assert "静默恢复免密登录" in header
    assert header.index("auto-login.bin") < header.index(
        "确认这一族已完全删除") < header.index(
        "是否同时删除数据目录")


def test_uninstall_runtime_trace_delete_failure_surfaced_all_faces() -> None:
    """101st C: runtime-trace deletion failure must surface on
    every face.

    The login traces (run/instance.json with pid/address,
    config/current_url.txt, .jarvis-startup-probe-*, plus the
    legacy-default logs/bootstrap.log family and desktop.json)
    are deleted unconditionally so a kept data directory does
    not retain "how the last login worked / where the data
    is".  But no face checked the result: ISS bare DeleteFile
    calls ignore their return value and never register in
    UninstallResidue (unlike the auto-login family fixed in
    100C in the same procedure), the NSI trace cleaner
    Deletes without rechecking, and the zip manual guidance
    never even mentions these traces, so a zip uninstall
    following it literally keeps them all.  A locked trace
    (desktop shell / antivirus holding it) therefore
    survived a "successful" uninstall.  Like the auto-login
    family (100C), every face must delete-then-verify and
    surface any residue explicitly (silent uninstall logs /
    nonzero exit only, no dialog).
    """
    # ISS: instance/current_url/desktop.json go through
    # TryDeleteOwnedFile; the probe and bootstrap helpers
    # route their per-file deletes the same way so locked
    # files land in the UninstallResidue list surfaced at
    # usPostUninstall.  No bare DeleteFile remains for them.
    iss_uninstall = ISS[ISS.index("procedure CurUninstallStepChanged"):]
    for rel in ("run\\instance.json", "config\\current_url.txt"):
        needle = f"TryDeleteOwnedFile(UninstallDataDir + '\\{rel}');"
        assert needle in iss_uninstall, (
            f"ISS 运行痕迹 {rel} 未走残留登记删除，失败静默")
        bare = f"DeleteFile(UninstallDataDir + '\\{rel}');"
        assert bare not in iss_uninstall, (
            f"ISS 运行痕迹 {rel} 仍有裸 DeleteFile 静默路径")
    desktop = (
        "TryDeleteOwnedFile(ExpandConstant("
        "'{localappdata}\\Jarvis\\desktop.json'));"
    )
    assert desktop in iss_uninstall, (
        "ISS desktop.json 未走残留登记删除，失败静默")
    assert "DeleteFile(ExpandConstant('{localappdata}" not in ISS, (
        "ISS desktop.json 仍有裸 DeleteFile 静默路径")
    probes = ISS.split("function DeleteStartupProbes", 1)[1].split(
        "end;", 1)[0]
    assert "TryDeleteOwnedFile(Dir + '\\' + FindRec.Name)" in probes, (
        "ISS 启动探针删失败未登记残留，失败静默")
    bootstrap = ISS.split(
        "procedure DeleteBootstrapLogFamily", 1)[1].split(
        "\nend;", 1)[0]
    for suffix in ("", ".1", ".2", ".lock"):
        needle = (
            f"TryDeleteOwnedFile(LogsDir + "
            f"'\\bootstrap.log{suffix}');"
        )
        assert needle in bootstrap, (
            f"ISS bootstrap.log{suffix} 未走残留登记删除，失败静默")
    assert (
        "TryDeleteOwnedFile(LogsDir + '\\' + FindRec.Name)"
        in bootstrap
    ), "ISS bootstrap.log.rolltmp-* 删失败未登记残留，失败静默"
    assert "DeleteFile(LogsDir" not in bootstrap, (
        "ISS bootstrap.log 族仍有裸 DeleteFile 静默路径")
    # NSI: after the trace Deletes, recheck existence and
    # surface residue with warning + nonzero exit; silent
    # uninstall logs only.  Legacy-default traces get the
    # same recheck inside their guarded block.
    clean = NSI.split("Function un.JarvisCleanDataTraces", 1)[1].split(
        "FunctionEnd", 1)[0]
    probe_delete = clean.index(
        'Delete "$JarvisDataDir\\.jarvis-startup-probe-*"')
    recheck = clean[probe_delete:]
    for rel in (
        "run\\instance.json",
        "config\\current_url.txt",
        ".jarvis-startup-probe-*",
    ):
        assert f'${{FileExists}} "$JarvisDataDir\\{rel}"' in recheck, (
            f"NSI 运行痕迹 {rel} 删后未复核")
    assert "运行痕迹未能完全删除" in recheck, (
        "NSI 运行痕迹残留未显性警告")
    assert "${IfNot} ${Silent}" in recheck, (
        "NSI 静默卸载运行痕迹残留不得弹框、只记日志")
    assert "SetErrorLevel 1" in recheck, (
        "NSI 运行痕迹残留须非零退出，不得报卸载成功")
    legacy_delete = clean.index(
        'Delete "$LOCALAPPDATA\\Jarvis\\desktop.json"')
    legacy_recheck = clean[legacy_delete:]
    for rel in (
        "logs\\bootstrap.log",
        "logs\\bootstrap.log.1",
        "logs\\bootstrap.log.2",
        "logs\\bootstrap.log.lock",
        "logs\\bootstrap.log.rolltmp-*",
        "desktop.json",
    ):
        assert (
            f'${{FileExists}} "$LOCALAPPDATA\\Jarvis\\{rel}"'
            in legacy_recheck
        ), f"NSI 旧默认运行痕迹 {rel} 删后未复核"
    # Zip face: manual guidance names the same traces in
    # step 5 (before the data-directory decision) with a
    # confirm-deleted gate.
    header = PS1.split("[CmdletBinding()]")[0]
    for needle in (
        "run\\instance.json",
        "config\\current_url.txt",
        ".jarvis-startup-probe-*",
        "bootstrap.log",
        "desktop.json",
    ):
        assert needle in header, (
            f"zip 手动卸载指引未点名运行痕迹 {needle}")
    assert "确认运行痕迹已完全删除" in header, (
        "zip 手动卸载指引未写确认运行痕迹已删除")
    assert header.index("auto-login.bin") < header.index(
        "确认运行痕迹已完全删除") < header.index(
        "是否同时删除数据目录")


def test_uninstall_known_link_delete_failure_surfaced_all_faces() -> None:
    """102nd C: known-shortcut deletion failure must surface on
    every face.

    The known-link set (desktop two names + start-menu top
    level + Jarvis group, user and common locations) is
    deleted on uninstall so no dead shortcut keeps pointing
    at the removed program tree.  But no face checked the
    result: ISS deletes only via [UninstallDelete]/[Icons]
    manifest (its own comment admits a per-user uninstall
    hitting the common location only logs), usPostUninstall
    never rechecks, so residue never reaches
    UninstallResidue; the NSI macro bare-Deletes without
    rechecking; and the zip manual guidance step 4 is the
    only one of the six steps without a confirm-deleted
    gate (steps 2/3/5/6 got theirs in 99/98/100+101/97C).
    A locked or permission-denied shortcut therefore
    survived a "successful" uninstall as a dead entry.
    Like the auto-login (100C) and runtime-trace (101C)
    families, every face must delete-then-verify and
    surface any residue explicitly (silent uninstall logs /
    nonzero exit only, no dialog).
    """
    group_names = (
        "Jarvis.lnk",
        "使用说明.lnk",
        "许可证与合规材料（离线）.lnk",
        "收集诊断信息（离线）.lnk",
        "测试证书工具（安装信任）.lnk",
        "测试证书工具（移除信任）.lnk",
        "卸载 Jarvis.lnk",
        "Jarvis · 贾维斯.lnk",
        "卸载 Jarvis · 贾维斯.lnk",
    )
    # ISS: usPostUninstall rechecks the whole known-link set
    # (both locations) through TryDeleteOwnedFile before the
    # residue report, so a locked/denied link is retried and
    # lands in UninstallResidue instead of surviving silently.
    post = ISS[ISS.index("if CurUninstallStep = usPostUninstall then"):]
    residue_report = post.index("if UninstallResidue <> '' then")
    recheck = post[:residue_report]
    for const in ("{userdesktop}", "{commondesktop}"):
        for name in ("Jarvis.lnk", "Jarvis · 贾维斯.lnk"):
            needle = (
                f"TryDeleteOwnedFile(ExpandConstant("
                f"'{const}\\{name}'));"
            )
            assert needle in recheck, (
                f"ISS 已知链 {const}\\{name} 卸载后未复核，失败静默")
    for const in ("{userprograms}", "{commonprograms}"):
        needle = (
            f"TryDeleteOwnedFile(ExpandConstant("
            f"'{const}\\Jarvis.lnk'));"
        )
        assert needle in recheck, (
            f"ISS 已知链 {const}\\Jarvis.lnk 卸载后未复核，失败静默")
        for name in group_names:
            needle = (
                f"TryDeleteOwnedFile(ExpandConstant("
                f"'{const}\\Jarvis\\{name}'));"
            )
            assert needle in recheck, (
                f"ISS 已知链 {const}\\Jarvis\\{name} 卸载后未复核，失败静默")
    # NSI: the known-links macro rechecks every deleted link
    # and surfaces residue with warning + nonzero exit;
    # silent uninstall logs only.  The macro runs in both
    # shell contexts, so both locations are covered.
    macro = NSI.split("!macro JarvisDeleteKnownLinks", 1)[1].split(
        "!macroend", 1)[0]
    last_delete = macro.rindex('RMDir "$SMPROGRAMS\\Jarvis"')
    nsi_recheck = macro[last_delete:]
    for name in ("Jarvis.lnk", "Jarvis · 贾维斯.lnk"):
        assert f'${{FileExists}} "$DESKTOP\\{name}"' in nsi_recheck, (
            f"NSI 已知链 $DESKTOP\\{name} 删后未复核")
    assert '${FileExists} "$SMPROGRAMS\\Jarvis.lnk"' in nsi_recheck, (
        "NSI 已知链 $SMPROGRAMS\\Jarvis.lnk 删后未复核")
    for name in group_names:
        assert (
            f'${{FileExists}} "$SMPROGRAMS\\Jarvis\\{name}"'
            in nsi_recheck
        ), f"NSI 已知链 $SMPROGRAMS\\Jarvis\\{name} 删后未复核"
    assert "快捷方式未能完全删除" in nsi_recheck, (
        "NSI 已知链残留未显性警告")
    assert "${IfNot} ${Silent}" in nsi_recheck, (
        "NSI 静默卸载已知链残留不得弹框、只记日志")
    assert "SetErrorLevel 1" in nsi_recheck, (
        "NSI 已知链残留须非零退出，不得报卸载成功")
    # Zip face: manual guidance step 4 names both desktop
    # names and both locations, with a confirm-deleted gate
    # before the auto-login step 5.
    header = PS1.split("[CmdletBinding()]")[0]
    for needle in (
        "Jarvis · 贾维斯.lnk",
        "公共桌面",
        "公共开始菜单",
        "确认快捷方式已完全删除",
    ):
        assert needle in header, (
            f"zip 手动卸载指引第 4 步未写 {needle}")
    assert header.index(
        "确认快捷方式已完全删除") < header.index("auto-login.bin")


def test_purge_upgrade_residue_failure_surfaced_all_faces() -> None:
    """103rd C: overlay-residue purge failure must surface on
    every face.

    purge_upgrade_residue deletes pruned old files plus the
    excluded old config (config/production.yaml, docker.env)
    that an overlay upgrade would otherwise keep running
    beside the new tree.  The zip PS1 warns explicitly on a
    nonzero exit and on a missing script/python (the NSI
    face inherits that warning through its -SkipCopy PS1
    finishing step), and the install continues.  The ISS
    face instead ran the purge as a bare [Run] entry:
    Inno ignores the exit code there, so a locked residue
    file or a half-deleted old config survived a
    "successful" upgrade with no warning at all (the PS1
    comment itself records ISS ignoring the exit code).
    Like the PS1, ISS must run the purge after the
    required-file verification, check both the Exec result
    and the exit code (missing script/python included),
    warn explicitly (silent install logs only), and still
    not block the install.
    """
    # PS1 (zip + NSI -SkipCopy finishing): purge after the
    # hash verification, nonzero/missing both warn, install
    # continues.
    purge = PS1.index("purge_upgrade_residue.py")
    assert PS1.index("文件核对通过") < purge
    ps1_purge = PS1[purge:PS1.index("# 登记本副本位置到 HKCU")]
    assert "$LASTEXITCODE -ne 0" in ps1_purge
    assert ps1_purge.count("覆盖残留清理未完全成功") >= 2, (
        "PS1 purge 非零与缺脚本两路都须显性警告")
    # NSI: no own purge; the -SkipCopy PS1 finishing step is
    # the single authority and its output reaches the log.
    assert "purge_upgrade_residue.py" not in NSI
    assert "-SkipCopy -SetupMutexHeld" in NSI
    # ISS: no bare [Run] purge entry (exit code ignored
    # there); ssPostInstall Execs it after CheckRequiredFiles
    # only when verification passed (same order as PS1,
    # which throws before purging a damaged tree).
    run_section = ISS.split("\n[Run]\n", 1)[1].split("\n[UninstallDelete]\n", 1)[0]
    assert "purge_upgrade_residue.py" not in run_section, (
        "ISS purge 仍在 [Run] 裸跑，退出码被忽略、失败静默")
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("procedure CurUninstallStepChanged")]
    assert post.index("CheckRequiredFiles;") < post.index(
        "purge_upgrade_residue.py"), (
        "ISS purge 须在装后核对之后（同 PS1 顺序）")
    iss_purge = post[post.index("CheckRequiredFiles;"):]
    iss_purge = iss_purge[:iss_purge.index("跨面登记")]
    assert "if not InstallVerifyFailed then" in iss_purge, (
        "ISS 核对失败的损坏树不得再跑 purge（同 PS1 先 throw）")
    assert "FileExists(ExpandConstant(" in iss_purge
    assert "scripts\\purge_upgrade_residue.py" in iss_purge
    assert "runtime\\python.exe" in iss_purge
    assert "ewWaitUntilTerminated" in iss_purge
    assert "PurgeCode <> 0" in iss_purge, (
        "ISS purge 退出码未校验，失败静默")
    assert "覆盖残留清理未完全成功" in iss_purge, (
        "ISS purge 失败未显性警告（同 PS1 文案口径）")
    assert "Log(" in iss_purge, "ISS purge 失败须写日志（静默安装可查）"
    assert "if not WizardSilent then" in iss_purge, (
        "ISS 静默安装 purge 警告不得弹框、只记日志")
    assert "InstallVerifyFailed := True" not in iss_purge, (
        "ISS purge 失败不阻断安装（同 PS1 警告继续），不得置核对失败")


def test_core_registration_write_failure_surfaced_all_faces() -> None:
    """104th C: core cross-face registration write failure must
    surface on every face.

    The LIUHAO GLOBAL\\Jarvis InstallDir/Version/DataDir values
    are what the other faces read for second-copy detection,
    the downgrade-guard fallback and cross-user uninstall
    trace cleanup.  The zip PS1 warns explicitly when those
    writes fail and continues (HKCU block and same-dir HKLM
    block; the NSI face inherits the HKCU warning through its
    -SkipCopy PS1 finishing step).  The ISS face instead
    discarded every RegWriteStringValue result in
    ssPostInstall, and the NSI face never checked the error
    flag after its HKLM InstallDir/Version writes: a registry
    ACL/policy refusal left the copy invisible to the other
    installers (or a stale Version/DataDir in place) behind a
    "successful" install.  Like the PS1, both faces must check
    the core writes, warn explicitly (ISS silent install logs
    only), and still not block the install.
    """
    # PS1 (zip + NSI -SkipCopy finishing): HKCU core block and
    # same-dir HKLM block both warn and continue.
    assert "警告：写入安装登记失败" in PS1
    assert "警告：写入 HKLM 数据目录登记失败" in PS1
    # ISS: ssPostInstall checks the core RegWrite results
    # (uninstall-key DataDir both hives, HKCU LIUHAO triple,
    # same-dir HKLM LIUHAO pair) into one failure flag, then
    # warns once: Log always, MsgBox only when not silent,
    # and never flips InstallVerifyFailed (warn-and-continue,
    # same as PS1).
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("procedure CurUninstallStepChanged")]
    assert post.count("RegWriteFailed := True") >= 7, (
        "ISS 核心登记写（卸载键 DataDir 双蜂巢 + HKCU 三值 + "
        "HKLM 同目录两值）须逐个查 RegWrite 返回值")
    assert "if RegWriteFailed then" in post, (
        "ISS 核心登记写失败未汇总告知")
    warn = post[post.index("if RegWriteFailed then"):]
    warn = warn[:warn.index("安装位置说明.txt")]
    assert "警告：写入安装登记失败" in warn, (
        "ISS 登记写失败未显性警告（同 PS1 文案口径）")
    assert "Log(" in warn, "ISS 登记写失败须写日志（静默安装可查）"
    assert "if not WizardSilent then" in warn, (
        "ISS 静默安装登记警告不得弹框、只记日志")
    assert "InstallVerifyFailed := True" not in warn, (
        "ISS 登记写失败不阻断安装（同 PS1 警告继续）")
    # NSI: error flag cleared before the HKLM core writes and
    # checked right after them, warning to the log and
    # continuing into the finishing PS1 (no Abort).
    core = NSI.index(
        'WriteRegStr HKLM "Software\\LIUHAO GLOBAL\\Jarvis" '
        '"InstallDir"')
    before = NSI[max(0, core - 600):core]
    assert "ClearErrors" in before, (
        "NSI 核心登记写前须 ClearErrors，免旧错误标志误报")
    after = NSI[core:NSI.index("DisplayName", core)]
    assert "IfErrors" in after, (
        "NSI HKLM InstallDir/Version 写后未查错误标志，失败静默")
    assert "警告：写入安装登记失败" in after, (
        "NSI 登记写失败未显性警告（同 PS1 文案口径）")
    assert "Abort" not in after, (
        "NSI 登记写失败不阻断安装（同 PS1 警告继续）")


def test_uninstall_entry_write_failure_surfaced_all_faces() -> None:
    """105th C: uninstall-entry write failure must surface on
    every face (104C leftover).

    104C covered the core LIUHAO registration writes.  The
    uninstall-entry family stayed silent on two faces: the
    ISS cross-face backfill (63C: NSI HKLM Uninstall\\Jarvis
    plus both _is1 hives, ~58 RegWrite calls incl.
    DisplayVersion, which the downgrade-guard fallback reads)
    discarded every result, and the NSI face never checked
    the error flag across its own HKLM Uninstall\\Jarvis
    entry writes (DisplayName..NoRepair, incl.
    UninstallString/QuietUninstallString/InstallLocation).
    A registry ACL/policy refusal left Apps & Features
    showing the old version, the downgrade guard reading a
    stale DisplayVersion, or no uninstall entry at all,
    behind a "successful" install.  The zip PS1 already
    warns explicitly from its catch block and continues
    (the NSI face inherits that for the backfill through
    its -SkipCopy finishing step, but not for its own
    entry writes, which happen before the PS1 runs).
    Like the PS1, ISS must track every backfill write into
    one flag and warn once (silent install logs only), NSI
    must check the error flag across its entry writes and
    warn to the log, and neither may block the install.
    """
    # PS1 (zip + NSI -SkipCopy finishing): backfill block
    # warns explicitly on failure and continues.
    assert "警告：同步跨面卸载项版本登记失败" in PS1
    # ISS: every backfill RegWrite in the 63C block (NSI
    # entry + both _is1 hives) is tracked, none discarded;
    # the flag is reset before the block and warned once
    # after it: Log always, MsgBox only when not silent,
    # never flips InstallVerifyFailed.
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("procedure CurUninstallStepChanged")]
    backfill = post[post.index("跨面卸载项版本同步（第六十三批 C"):]
    backfill = backfill[:backfill.index("旧 32 位视图登记清理")]
    writes = backfill.count("RegWriteStringValue(") + backfill.count(
        "RegWriteDWordValue(")
    assert writes >= 50, "ISS 跨面回填写集异常缩小，测针失效"
    assert backfill.count("TrackBackfillRegWrite(") == writes, (
        "ISS 跨面卸载项回填仍有 RegWrite 返回值被丢弃，失败静默")
    assert "BackfillRegWriteFailed := False" in post, (
        "ISS 回填失败标志须在回填前复位")
    assert post.index("BackfillRegWriteFailed := False") < post.index(
        "跨面卸载项版本同步（第六十三批 C")
    assert "if BackfillRegWriteFailed then" in post, (
        "ISS 回填写失败未汇总告知")
    warn = post[post.index("if BackfillRegWriteFailed then"):]
    warn = warn[:warn.index("安装位置说明.txt")]
    assert "警告：同步跨面卸载项版本登记失败" in warn, (
        "ISS 回填写失败未显性警告（同 PS1 文案口径）")
    assert "Log(" in warn, "ISS 回填写失败须写日志（静默安装可查）"
    assert "if not WizardSilent then" in warn, (
        "ISS 静默安装回填警告不得弹框、只记日志")
    assert "InstallVerifyFailed := True" not in warn, (
        "ISS 回填写失败不阻断安装（同 PS1 警告继续）")
    # NSI: error flag cleared before its own uninstall-entry
    # writes, checked across them (helpers that may set the
    # flag -- WordFind/GetTime/GetSize -- must not mask or
    # fake a write failure), warned once to the log before
    # the finishing PS1, no Abort.
    entry = NSI.index(
        'WriteRegStr HKLM "Software\\Microsoft\\Windows\\'
        'CurrentVersion\\Uninstall\\Jarvis" "DisplayName"')
    before = NSI[max(0, entry - 900):entry]
    assert "ClearErrors" in before, (
        "NSI 卸载入口写前须 ClearErrors，免旧错误标志误报")
    region = NSI[entry:NSI.index("-SkipCopy -SetupMutexHeld", entry)]
    assert region.count("IfErrors") >= 2, (
        "NSI 卸载入口写后未分段查错误标志，失败静默")
    assert "警告：写入卸载入口登记失败" in region, (
        "NSI 卸载入口写失败未显性警告")
    assert "Abort" not in region, (
        "NSI 卸载入口写失败不阻断安装（同 PS1 警告继续）")


def test_legacy_32bit_cleanup_delete_failure_surfaced_all_faces() -> None:
    """106th C: install-time legacy 32-bit-view cleanup delete
    failure must surface on every face (105C leftover).

    77C made install clean the same-dir legacy WOW6432Node
    entries (old NSI uninstall key + HKLM LIUHAO values) so
    Apps & Features does not keep a duplicate stale entry.
    The zip PS1 runs that cleanup inside its sync try/catch
    and warns explicitly.  ISS discarded every delete result
    and NSI never checked the error flag, so a registry
    ACL/policy refusal left the duplicate old entry (stale
    version, second uninstaller) behind a "successful"
    install.  Only the two sentinel deletions are tracked --
    the uninstall key (its InstallLocation was just read)
    and the LIUHAO InstallDir value (just read) -- because
    Version/DataDir may legitimately be absent and deleting
    an absent value reports failure; an ACL refusal on the
    key necessarily fails the sentinel first.  Like the PS1,
    ISS/NSI must warn once and never block the install.
    """
    # PS1 (zip + NSI -SkipCopy finishing): legacy cleanup is
    # inside the sync try block; the catch warns explicitly
    # and names the duplicate-entry consequence.
    assert "DeleteSubKeyTree" in PS1
    assert "警告：同步跨面卸载项版本登记失败" in PS1
    assert "重复入口" in PS1, (
        "PS1 旧登记清理失败警告未点明重复入口后果")
    # ISS: both sentinel deletions tracked, Version/DataDir
    # untracked (absent-value false positives), flag reset
    # before the block, warned once after it: Log always,
    # MsgBox only when not silent, never InstallVerifyFailed.
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("procedure CurUninstallStepChanged")]
    legacy = post[post.index("旧 32 位视图登记清理"):]
    legacy = legacy[:legacy.index("核心登记写失败汇总警告")]
    assert legacy.count("TrackLegacyRegDelete(") == 2, (
        "ISS 旧 32 位登记清理哨兵删除未逐个跟踪，失败静默")
    assert "TrackLegacyRegDelete(RegDeleteKeyIncludingSubkeys(HKLM32" in legacy, (
        "ISS 旧卸载键删除失败未跟踪")
    assert "TrackLegacyRegDelete(RegDeleteValue(HKLM32" in legacy, (
        "ISS 旧 LIUHAO InstallDir 删除失败未跟踪")
    assert "LegacyRegDeleteFailed := False" in post, (
        "ISS 旧登记删除失败标志须在清理前复位")
    assert post.index("LegacyRegDeleteFailed := False") < post.index(
        "旧 32 位视图登记清理")
    assert "if LegacyRegDeleteFailed then" in post, (
        "ISS 旧登记删除失败未汇总告知")
    warn = post[post.index("if LegacyRegDeleteFailed then"):]
    warn = warn[:warn.index("安装位置说明.txt")]
    assert "警告：清理旧版卸载入口登记失败" in warn, (
        "ISS 旧登记删除失败未显性警告")
    assert "Log(" in warn, "ISS 旧登记删除失败须写日志（静默安装可查）"
    assert "if not WizardSilent then" in warn, (
        "ISS 静默安装旧登记警告不得弹框、只记日志")
    assert "InstallVerifyFailed := True" not in warn, (
        "ISS 旧登记删除失败不阻断安装（同 PS1 警告继续）")
    # NSI: error flag cleared before each sentinel deletion
    # (ReadRegStr on a missing value sets it), checked after
    # each, cleared again after the untracked Version/DataDir
    # deletions so an absent value cannot pollute downstream,
    # warned once to the log before the finishing PS1.
    start = NSI.index("旧 32 位视图登记清理（第七十七批 C）")
    region = NSI[start:NSI.index("-SkipCopy -SetupMutexHeld", start)]
    assert "Var JarvisLegacyRegDeleteFailed" in NSI, (
        "NSI 未声明旧登记删除失败标志")
    assert region.count("ClearErrors") >= 3, (
        "NSI 旧登记删除前后未清错误标志，缺值/旧标志会误报或污染下游")
    assert region.count("IfErrors") >= 2, (
        "NSI 旧登记哨兵删除后未查错误标志，失败静默")
    assert region.count("StrCpy $JarvisLegacyRegDeleteFailed 1") == 2, (
        "NSI 旧登记两哨兵删除须各置失败标志")
    assert "警告：清理旧版卸载入口登记失败" in region, (
        "NSI 旧登记删除失败未显性警告")
    assert "Abort" not in region, (
        "NSI 旧登记删除失败不阻断安装（同 PS1 警告继续）")


def test_uninstall_registry_delete_failure_surfaced_all_faces() -> None:
    """107th C: uninstall-time registry delete failure must surface
    on every face (106C leftover).

    106C surfaced install-time legacy 32-bit cleanup.  The mirror
    gap: uninstall deletes the cross-face registrations (native
    HKCU/HKLM LIUHAO values, HKLM Uninstall\\Jarvis, both _is1
    hives, the WOW6432Node legacy view) and the autostart Run
    value, discarding every result -- a registry ACL/policy
    refusal left an orphan Apps & Features entry (and a Run value
    erroring at every logon) behind a "successful" uninstall;
    ISS even logged the autostart value as cleaned unconditionally.
    Only sentinel deletions are tracked (the key/value just read
    as pointing at this copy): Version/DataDir may legitimately
    be absent and deleting an absent value reports failure.
    ISS collects names into UninstallRegResidue and reports once
    in usPostUninstall (Log always, MsgBox only when not silent,
    never blocks); NSI sets JarvisUninstallRegDeleteFailed per
    sentinel and warns once with SetErrorLevel 1 before the
    data-delete offer; the zip PS1 has no uninstaller, so its
    manual-uninstall guidance must demand the same confirm-after
    check for the registry step it already lists.
    """
    # PS1 manual guidance: registry step gets confirm-after wording.
    guide = PS1[:PS1.index("[CmdletBinding()]")]
    assert "确认登记已完全删除" in guide, (
        "PS1 手动卸载指引登记删除步缺删后确认，残留孤儿入口无提示")
    assert "孤儿入口" in guide, (
        "PS1 手动卸载指引未点明登记残留的孤儿入口后果")
    # ISS: helper + residue var, reset in InitializeUninstall,
    # every sentinel tracked, reported once in usPostUninstall.
    assert "UninstallRegResidue: String;" in ISS, (
        "ISS 未声明卸载登记残留清单")
    assert "function TrackUninstallRegDelete(" in ISS, (
        "ISS 未定义卸载登记删除跟踪函数")
    init = ISS[ISS.index("function InitializeUninstall"):]
    init = init[:init.index("procedure CurUninstallStepChanged")]
    assert "UninstallRegResidue := '';" in init, (
        "ISS 卸载登记残留清单须在 InitializeUninstall 复位")
    un = ISS[ISS.index("procedure CleanIs1UninstallKey"):]
    # 3 CleanIs1 (_is1 key x2 branches + DataDir-only value)
    # + 7 usUninstall cross-face (HKCU/HKLM/HKLM32 LIUHAO
    # InstallDir, HKLM + HKLM32 Uninstall\\Jarvis x2 branches)
    # + 1 autostart Run value + 3 upgrade Environment values
    # (110C) = 14 sentinel sites.
    assert un.count("TrackUninstallRegDelete(") == 14, (
        "ISS 卸载登记哨兵删除未逐个跟踪，失败静默")
    assert "TrackUninstallRegDelete(RegDeleteValue(HKLM32" in un, (
        "ISS 卸载旧 32 位 LIUHAO InstallDir 删除失败未跟踪")
    assert un.count(
        "TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM32"
    ) == 2, "ISS 卸载旧 32 位卸载键两分支删除失败未跟踪"
    assert un.count(
        "TrackUninstallRegDelete(RegDeleteKeyIncludingSubkeys(HKLM,"
    ) == 2, "ISS 卸载原生 HKLM 卸载键两分支删除失败未跟踪"
    assert "TrackUninstallRegDelete(RegDeleteValue(HKCU," in un, (
        "ISS 卸载 HKCU 登记/自启值删除失败未跟踪")
    report = un[un.index("if UninstallRegResidue <> '' then"):]
    assert "警告：以下注册表登记未能删除" in report, (
        "ISS 卸载登记删除失败未汇总告知")
    assert "Log(" in report, "ISS 卸载登记残留须写日志（静默卸载可查）"
    assert "if not UninstallSilent then" in report, (
        "ISS 静默卸载登记残留不得弹框、只记日志")
    assert "孤儿入口" in report, (
        "ISS 卸载登记残留未点明孤儿入口后果")
    # NSI: flag var, reset in the Uninstall section before the
    # autostart sweep, every sentinel ClearErrors+IfErrors,
    # warned once with SetErrorLevel 1 before the data offer.
    assert "Var JarvisUninstallRegDeleteFailed" in NSI, (
        "NSI 未声明卸载登记删除失败标志")
    sec = NSI[NSI.index('Section "Uninstall"'):]
    assert "StrCpy $JarvisUninstallRegDeleteFailed 0" in sec, (
        "NSI 卸载登记删除失败标志须在卸载段复位")
    assert sec.index(
        "StrCpy $JarvisUninstallRegDeleteFailed 0") < sec.index(
        "Call un.JarvisCleanAutostartOrphan"), (
        "NSI 标志复位须在自启清扫前，免漏记自启删除失败")
    # 2 autostart + 1 HKCU LIUHAO + 2 HKLM Uninstall\\Jarvis
    # + 2 HKCU _is1 + 2 HKLM _is1 + 1 HKLM LIUHAO
    # + 2 legacy-32 Uninstall\\Jarvis + 1 legacy-32 LIUHAO
    # + 3 upgrade Environment values (110C) = 16 (11 in-section
    # registrations + 3 env here, 2 autostart in its function).
    auto = NSI[NSI.index("Function un.JarvisCleanAutostartOrphan"):]
    auto = auto[:auto.index("FunctionEnd")]
    assert auto.count("StrCpy $JarvisUninstallRegDeleteFailed 1") == 2, (
        "NSI 自启值两分支删除失败未置标志")
    assert sec.count("StrCpy $JarvisUninstallRegDeleteFailed 1") == 14, (
        "NSI 卸载登记哨兵删除未逐个置失败标志，失败静默")
    assert sec.count("ClearErrors") >= 11, (
        "NSI 卸载登记哨兵删除前未清错误标志，缺值/旧标志会误报")
    warn = sec[max(0, sec.index("警告：以下注册表登记未能删除") - 200):]
    warn = warn[:warn.index("Call un.JarvisOfferDeleteData")]
    assert "DetailPrint" in warn, "NSI 卸载登记残留须记日志"
    assert "${IfNot} ${Silent}" in warn, (
        "NSI 静默卸载登记残留不得弹框、只记日志")
    assert "SetErrorLevel 1" in warn, (
        "NSI 卸载登记残留须非零退出，同程序树/快捷方式残留口径")
    assert "孤儿入口" in warn, (
        "NSI 卸载登记残留未点明孤儿入口后果")


def test_stale_trust_anchor_delete_failure_surfaced_all_faces() -> None:
    """108th C: stale trust-anchor delete failure must surface.

    57C made an unstamped/half-stamped overwrite clear the old
    JARVIS_UPGRADE_PUBLIC_KEY / JARVIS_UPGRADE_MANIFEST_URL pair,
    but no face checked that the clear worked: ISS discarded both
    RegDeleteValue results, and zip PS1 only had the generic
    upgrade-environment catch (which claims auto-upgrade may be
    unconfigured -- the opposite of the real residue).  A registry
    ACL/policy refusal left the old public key + manifest URL
    effective behind a "successful" install, auto-upgrade still
    pointing at the previous channel.  Only values that exist are
    tracked (deleting an absent value reports failure and would
    false-alarm on a first install).  ISS tracks both deletes and
    warns once in ssPostInstall (Log always, MsgBox only when not
    silent, never blocks); PS1 reads the User values back after
    deleting and warns by name, and its catch names the stale
    anchor possibility; NSI delegates environment delivery to the
    finish PS1 (57C single authority) and must not grow a second
    Environment deleter at install time.
    """
    # ISS: flag declared, reset before the deletes in
    # ssPostInstall, both deletes existence-guarded and tracked,
    # warned once alongside the other ssPostInstall summaries.
    assert "TrustAnchorDeleteFailed: Boolean;" in ISS, (
        "ISS 未声明旧信任锚清除失败标志")
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("\nend;", post.index("ssPostInstall"))]
    assert "TrustAnchorDeleteFailed := False;" in post, (
        "ISS 旧信任锚清除失败标志须在 ssPostInstall 复位")
    assert post.index("TrustAnchorDeleteFailed := False;") < post.index(
        "#ifndef UpgradePublicKey"), (
        "ISS 标志复位须在删值前，免漏记清除失败")
    for name in ("JARVIS_UPGRADE_PUBLIC_KEY",
                 "JARVIS_UPGRADE_MANIFEST_URL"):
        assert f"RegValueExists(HKCU, 'Environment', '{name}')" in post, (
            f"ISS 删 {name} 前未查存在，缺值返 False 会误报")
        assert f"RegDeleteValue(HKCU, 'Environment', '{name}')" in post, name
    assert post.count("TrustAnchorDeleteFailed := True;") == 2, (
        "ISS 旧信任锚两值删除失败未逐个置标志，失败静默")
    warn = post[post.index("if TrustAnchorDeleteFailed then"):]
    assert "警告：清除旧升级信任锚失败" in warn, (
        "ISS 旧信任锚清除失败未汇总告知")
    assert "Log(" in warn, "ISS 旧信任锚残留须写日志（静默安装可查）"
    assert "if not WizardSilent then" in warn, (
        "ISS 静默安装旧信任锚残留不得弹框、只记日志")
    assert "旧渠道" in warn, (
        "ISS 旧信任锚残留未点明自动升级仍指向旧渠道后果")
    # zip PS1: after deleting, read both User values back and warn
    # by name if either survived; the generic catch must also name
    # the stale-anchor possibility (a throw mid-pair leaves a
    # mismatched half pair effective).
    env_block = PS1[PS1.index("# 升级环境下发"):]
    env_block = env_block[:env_block.index("# 数据目录骨架")]
    assert "GetEnvironmentVariable" in env_block, (
        "PS1 删旧信任锚后未回读复核，清除失败静默")
    assert env_block.index(
        'SetEnvironmentVariable("JARVIS_UPGRADE_MANIFEST_URL", $null') < \
        env_block.index("GetEnvironmentVariable"), (
        "PS1 回读复核须在两值删除之后")
    assert "警告：清除旧升级信任锚失败" in env_block, (
        "PS1 旧信任锚清除失败未显性警告")
    assert "旧渠道" in env_block, (
        "PS1 旧信任锚残留未点明自动升级仍指向旧渠道后果")
    catch = env_block[env_block.index("} catch {"):]
    assert "旧升级信任锚可能仍生效" in catch, (
        "PS1 升级环境 catch 未点明旧信任锚可能仍生效")
    # NSI: install-time environment delivery stays delegated to
    # the finish PS1 (which now surfaces the failure); no second
    # Environment deleter/writer at install time.
    install_part = NSI[:NSI.index('Section "Uninstall"')]
    assert 'DeleteRegValue HKCU "Environment"' not in install_part, (
        "NSI 安装期不得另删 Environment 值，双权威")
    assert 'WriteRegStr HKCU "Environment"' not in install_part
    assert "清除失败由收尾 PS1" in install_part, (
        "NSI 未登记旧信任锚清除失败经收尾 PS1 告知口径")
    calls = [line for line in NSI.splitlines()
             if "nsExec::ExecToLog" in line
             and "Install-Jarvis.ps1" in line]
    finish = [line for line in calls if "-PreflightOnly" not in line]
    assert len(finish) == 1, finish


def test_install_stale_link_delete_failure_surfaced_all_faces() -> None:
    """109th C: install-time stale known-link delete failure must surface.

    Opt-out (58C/70C/94C), single-name dedupe (93C) and single-
    location dedupe (94C) delete known links that must not exist
    after install, but no face checked the deletes worked: ISS
    discarded every DeleteFile result in ssPostInstall ("no
    permission just returns False, does not block" -- and does not
    tell), and zip PS1 used SilentlyContinue for the desktop
    opt-out/dedupe and common-location sets, printing only the
    successes.  A locked link or a common location the current
    user cannot write left the shortcut the user explicitly opted
    out of (or the duplicate stale copy) in place behind a
    "successful" install.  Only links that exist are tracked
    (deleting an absent link reports failure and would
    false-alarm).  ISS tracks each delete and warns once in
    ssPostInstall (Log always, MsgBox only when not silent, never
    blocks); PS1 collects residue by re-testing after each
    SilentlyContinue delete and warns by path before reporting
    completion; NSI delegates shortcut finishing to the PS1
    (single authority) and must not grow a second link deleter.
    """
    # ISS: flag + existence-guarded tracking helper, reset before
    # the opt-out deletes, no bare DeleteFile left in the
    # ssPostInstall known-link cleanup, warned once with the
    # other ssPostInstall summaries.
    assert "StaleLinkDeleteFailed: Boolean;" in ISS, (
        "ISS 未声明旧快捷方式删除失败标志")
    assert "procedure TrackStaleLinkDelete(const Path: String);" in ISS, (
        "ISS 未抽旧快捷方式删除跟踪 helper")
    helper = ISS[ISS.index("procedure TrackStaleLinkDelete"):]
    helper = helper[:helper.index("\nend;")]
    assert "FileExists(Path)" in helper, (
        "ISS 删旧链前未查存在，缺链返 False 会误报")
    assert "not DeleteFile(Path)" in helper, (
        "ISS 旧链删除返回值未跟踪，失败静默")
    assert "StaleLinkDeleteFailed := True;" in helper
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("SaveStringsToUTF8File")]
    assert "StaleLinkDeleteFailed := False;" in post, (
        "ISS 旧链删除失败标志须在 ssPostInstall 复位")
    assert post.index("StaleLinkDeleteFailed := False;") < post.index(
        "WizardIsTaskSelected('desktopicon')"), (
        "ISS 标志复位须在 opt-out 删链前，免漏记删除失败")
    assert "DeleteFile(ExpandConstant(" not in post, (
        "ISS ssPostInstall 仍有裸 DeleteFile 删旧链，失败静默")
    assert post.count("TrackStaleLinkDelete(ExpandConstant(") >= 40, (
        "ISS opt-out/去重/双位置旧链未逐个跟踪删除")
    warn = ISS[ISS.index("if StaleLinkDeleteFailed then"):]
    warn = warn[:warn.index("静默安装时用户看不到向导页")]
    assert "警告：旧快捷方式未能删除" in warn, (
        "ISS 旧快捷方式删除失败未汇总告知")
    assert "Log(" in warn, "ISS 旧链残留须写日志（静默安装可查）"
    assert "if not WizardSilent then" in warn, (
        "ISS 静默安装旧链残留不得弹框、只记日志")
    assert "仍残留" in warn, (
        "ISS 旧链残留未点明取消/去重未生效后果")
    # zip PS1: residue collected by re-testing after each
    # SilentlyContinue delete in the shortcut section, warned by
    # path before the completion banner; the user-location
    # opt-out delete must not throw late either (same warn-and-
    # continue caliber as ISS/common locations).
    shortcuts = PS1[PS1.index("# 6. 快捷方式"):]
    assert "$staleLinkResidue = @()" in shortcuts, (
        "PS1 未建旧快捷方式残留收集")
    assert shortcuts.count("$staleLinkResidue +=") >= 4, (
        "PS1 opt-out/去重/公共位置删链后未逐处复核残留")
    assert "警告：旧快捷方式未能删除" in shortcuts, (
        "PS1 旧快捷方式删除失败未显性警告")
    assert shortcuts.index("警告：旧快捷方式未能删除") < shortcuts.index(
        "安装完成。"), "PS1 旧链残留警告须在报安装完成之前"
    assert "仍残留" in shortcuts, (
        "PS1 旧链残留未点明取消/去重未生效后果")
    # NSI: shortcut finishing stays delegated to the finish PS1
    # (which now surfaces residue); no second install-time link
    # deleter in the NSI install section.
    install_part = NSI[:NSI.index('Section "Uninstall"')]
    assert "旧快捷方式删除失败由收尾 PS1" in install_part, (
        "NSI 未登记旧快捷方式删除失败经收尾 PS1 告知口径")
    # The known-link delete macro is defined before the uninstall
    # section but only inserted there; install-time link work
    # stays in the finish PS1.
    assert install_part.count("!insertmacro JarvisDeleteKnownLinks") == 0, (
        "NSI 安装期不得另删已知链，双权威")


def test_uninstall_upgrade_env_delete_failure_surfaced_all_faces() -> None:
    """110th C: uninstall-time upgrade-environment delete failure
    must surface on every face (108C leftover).

    108C surfaced install-time stale trust-anchor clearing and
    107C surfaced uninstall-time registration deletes, but the
    three HKCU Environment values (JARVIS_UPGRADE_BACKUP_ROOT /
    PUBLIC_KEY / MANIFEST_URL) deleted at uninstall were in
    neither: NSI discarded all three DeleteRegValue results, and
    ISS relied on [Registry] uninsdeletevalue with no recheck in
    usPostUninstall (an unstamped ISS build does not even carry
    the anchor entries, so cross-face residue was never looked
    at).  A registry ACL/policy refusal left the old backup
    root and trust anchor effective behind a "successful"
    uninstall -- new processes keep inheriting them and a
    reinstall can silently point auto-upgrade at the old
    channel.  Only values that exist are tracked (deleting an
    absent value reports failure and would false-alarm).  ISS
    rechecks all three in usPostUninstall (product AppId only,
    sandbox GUID must not touch the real values), retries the
    delete through the 107C tracker and names the env
    consequence in the summary; NSI existence-guards each
    delete into the same 107C failure flag and summary; the zip
    PS1 manual guidance must demand the same confirm-after
    check for the env step it already lists.
    """
    names = ("JARVIS_UPGRADE_BACKUP_ROOT",
             "JARVIS_UPGRADE_PUBLIC_KEY",
             "JARVIS_UPGRADE_MANIFEST_URL")
    # PS1 manual guidance: env step gets confirm-after wording
    # plus the still-effective consequence.
    guide = PS1[:PS1.index("[CmdletBinding()]")]
    assert "确认升级环境值已完全删除" in guide, (
        "PS1 手动卸载指引升级环境值删除步缺删后确认，残留无提示")
    assert "旧信任锚" in guide, (
        "PS1 手动卸载指引未点明环境值残留仍生效后果")
    assert "仍生效" in guide
    # ISS: usPostUninstall rechecks all three values, existence-
    # guarded, product-AppId only, tracked via the 107C helper,
    # before the residue summary; summary names the env
    # consequence.
    un = ISS[ISS.index("procedure CleanIs1UninstallKey"):]
    post = un[un.index("if CurUninstallStep = usPostUninstall then"):]
    summary = post.index("if UninstallRegResidue <> '' then")
    for name in names:
        assert f"RegValueExists(HKCU, 'Environment', '{name}')" in post, (
            f"ISS 卸载未复核 {name} 残留，删除失败静默")
        assert post.index(
            f"RegValueExists(HKCU, 'Environment', '{name}')") < summary, (
            f"ISS {name} 复核须在残留汇总报告之前")
        assert f"RegDeleteValue(HKCU, 'Environment', '{name}')" in post, (
            f"ISS 卸载未重试删除残留 {name}")
    assert post.count(
        "TrackUninstallRegDelete(RegDeleteValue(HKCU, 'Environment'") == 3, (
        "ISS 卸载三环境值删除失败未逐个跟踪，失败静默")
    env_block = post[post.index("JARVIS_UPGRADE_BACKUP_ROOT") - 400:summary]
    assert "IsProductAppId" in env_block, (
        "ISS 卸载环境值复核未守产品 AppId，沙箱异 GUID 会碰真实值")
    report = post[summary:]
    assert "升级环境" in report, (
        "ISS 卸载登记残留汇总未点明升级环境残留仍生效后果")
    assert "仍生效" in report
    # NSI: each env delete existence-guarded (ReadRegStr +
    # IfErrors skip) and tracked into the 107C flag; no bare
    # DeleteRegValue left for Environment; summary names the
    # env values and consequence.
    sec = NSI[NSI.index('Section "Uninstall"'):]
    for name in names:
        assert f'ReadRegStr $R0 HKCU "Environment" "{name}"' in sec, (
            f"NSI 删 {name} 前未查存在，缺值置错误标志会误报")
    assert sec.count('DeleteRegValue HKCU "Environment"') == 3
    env_sec = sec[sec.index('ReadRegStr $R0 HKCU "Environment"'):]
    env_sec = env_sec[:env_sec.index("SendMessage ${HWND_BROADCAST}")]
    assert env_sec.count(
        "StrCpy $JarvisUninstallRegDeleteFailed 1") == 3, (
        "NSI 卸载三环境值删除失败未逐个置标志，失败静默")
    assert env_sec.count("ClearErrors") >= 3, (
        "NSI 卸载环境值删除前未清错误标志，缺值/旧标志会误报")
    warn = sec[sec.index("警告：以下注册表登记未能删除"):]
    warn = warn[:warn.index("Call un.JarvisOfferDeleteData")]
    assert "JARVIS_UPGRADE" in warn, (
        "NSI 卸载登记残留汇总未点明升级环境残留仍生效后果")
    assert "仍生效" in warn


def test_install_marker_write_failure_surfaced_all_faces() -> None:
    """111th C: install marker/receipt/note write failure must
    surface on every face.

    ISS ssPostInstall wrote data-dir.txt (the marker the
    launcher, cross-face upgrade and uninstall read to find
    this copy's data directory), install-info.json and the
    location note via SaveStringsToUTF8File and discarded all
    three Boolean results.  A locked/AV-held/ACL-refused
    marker left the previous data-dir.txt pointing at the old
    data directory (or none, falling back to the default)
    behind a "successful" install -- the app then opens a
    different data directory than the one just installed and
    the user's accounts/keys look lost.  The zip PS1 writes
    the same three files with WriteAllText/Out-File under
    ErrorActionPreference=Stop (throws, loud) and NSI runs
    that PS1 as its finish step and Aborts on non-zero, so
    only ISS was silent.  ISS must track all three writes,
    collect the failed names and warn (Log + MsgBox unless
    silent) naming the stale-marker consequence; PS1/NSI
    must state the same contract at their write/finish site
    so the three faces cannot drift apart again.
    """
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("function TryDeleteOwnedFile")]
    # All three ISS writes tracked, none bare.
    assert post.count("if not SaveStringsToUTF8File(") == 3, (
        "ISS data-dir.txt/install-info.json/安装位置说明三写未逐个查返回值，写失败静默")
    assert post.count("SaveStringsToUTF8File(") == 3, (
        "ISS ssPostInstall 出现未跟踪的 SaveStringsToUTF8File 写")
    for name in ("data-dir.txt", "install-info.json", "安装位置说明.txt"):
        assert f"MarkerWriteFailed := MarkerWriteFailed + '{name}'" in post or \
            f"'{name}'" in post[post.index("if not SaveStringsToUTF8File("):], name
    # Summary warning after the last write, naming consequence.
    summary = post.index("if MarkerWriteFailed <> '' then")
    assert post.rindex("if not SaveStringsToUTF8File(") < summary, (
        "ISS marker 写失败汇总须在三写之后")
    warn = post[summary:]
    assert "写入安装标记失败" in warn, "ISS marker 写失败无汇总警告"
    assert "旧数据目录" in warn, "ISS marker 警告未点明陈旧 marker 指旧数据目录后果"
    assert "WizardSilent" in warn, "ISS marker 警告静默安装须只记日志"
    # PS1: same three writes stay loud under Stop, contract stated.
    assert '$ErrorActionPreference = "Stop"' in PS1
    assert "第一百一十一批 C" in PS1, "PS1 marker 写处未登记三面告知口径"
    marker_ps1 = PS1[PS1.index("# 5. 写 data-dir.txt"):]
    marker_ps1 = marker_ps1[:marker_ps1.index("# 6. 快捷方式")]
    assert "WriteAllText" in marker_ps1 and "Out-File" in marker_ps1
    # NSI: finish PS1 non-zero Abort is its marker-write surface.
    assert "第一百一十一批 C" in NSI, "NSI 收尾处未登记 marker 写失败告知口径"
    finish = NSI[NSI.index("-SkipCopy -SetupMutexHeld"):]
    assert "安装收尾失败" in finish[:600] and "Abort" in finish[:600], (
        "NSI 收尾 PS1 非零未中止，marker 写失败会静默报成功")


def test_overlay_clear_failure_surfaced_all_faces() -> None:
    """覆盖清根失败三面告知（第一百一十二批 C）。

    清根集三面同集已有测（24C），但失败口径不一：zip PS1 的
    Remove-Item 在 ErrorActionPreference=Stop 下抛错中止（显性），
    ISS 走 [InstallDelete] 原生段，唯 NSI 十一处 RMDir/Delete 后
    从不复核——旧 console 哈希件/ui2 旧件/旧 TS 核心/旧二进制/
    旧 config 被锁或无权限删不掉时，解压照常覆盖同名件、残留旧件
    与新版混跑，必备+哈希核对只查新件在位查不出多余旧件，安装
    仍报成功。装后 purge 只清 config 与剪枝清单，救不回清根残留。
    NSI 须删后逐项复核残留（目录查内容、文件查存在、*.lock 查
    通配残留）、汇总警告点名混跑后果、静默只记日志、警告继续
    不阻断（同 109/111C 口径）；PS1/ISS 写处登记同口径防漂移。
    """
    extract = NSI.index('File /r "../dist/Jarvis-${VERSION}/*.*"')
    clear = NSI.index("覆盖清根集与 ISS")
    region = NSI[clear:extract]
    # Every clear target re-checked after deletion, incl. runtime-restic.
    for rel in CLEAR_DIRS + ["runtime-restic"]:
        assert f'RMDir /r "$INSTDIR\\{rel}"' in region, rel
        assert f'${{FileExists}} "$INSTDIR\\{rel}\\*.*"' in region, (
            f"NSI 清根 {rel} 删后未复核残留，删失败静默混跑")
    for rel in ("config\\production.yaml", "config\\docker.env"):
        assert f'Delete "$INSTDIR\\{rel}"' in region, rel
        assert f'${{FileExists}} "$INSTDIR\\{rel}"' in region, (
            f"NSI 清根 {rel} 删后未复核残留，旧配置删失败静默")
    assert 'Delete "$INSTDIR\\config\\*.lock"' in region
    assert 'FindFirst $0 $1 "$INSTDIR\\config\\*.lock"' in region, (
        "NSI 清根 config\\*.lock 删后未复核通配残留")
    # Summary warning before extract, naming mixed-run consequence.
    assert "覆盖清根未完全成功" in region, "NSI 清根残留无汇总警告"
    assert "混跑" in region, "NSI 清根警告未点明旧件与新版混跑后果"
    assert "${Silent}" in region, "NSI 清根警告静默安装须只记日志"
    assert "第一百一十二批 C" in region
    # PS1: clear stays loud under Stop, contract stated at clear site.
    assert "第一百一十二批 C" in PS1, "PS1 清根处未登记三面告知口径"
    ps1_clear = PS1[PS1.index("OVERLAY-CLEAR-BEGIN"):PS1.index("OVERLAY-CLEAR-END")]
    # 目录清根 Remove-Item 不带静默开关：删失败在 Stop 下抛错中止。
    assert "Remove-Item -LiteralPath $clearPath -Recurse -Force" in ps1_clear, (
        "PS1 清根目录删除被改静默，清根失败不再抛错")
    # ISS: native [InstallDelete] segment, contract stated there.
    assert "第一百一十二批 C" in ISS, "ISS [InstallDelete] 未登记三面告知口径"
    iss_clear = ISS[ISS.index("[InstallDelete]"):ISS.index("[Icons]")]
    assert "第一百一十二批 C" in iss_clear


def test_uninstaller_write_failure_surfaced_all_faces() -> None:
    """卸载器本体写失败三面告知（第一百一十三批 C）。

    NSI WriteUninstaller 此前写后从不查错误标志、也不复核文件
    在位：旧卸载器被锁/杀毒隔离/无权限写不进时，覆盖升级留
    旧版卸载器（旧卸载逻辑清不掉新版残留）、新装则
    UninstallString/QuietUninstallString 与开始菜单卸载链指向
    缺失 exe；必备+哈希核对查不到（卸载器安装时生成、不在随包
    清单），安装仍报成功。ISS 面卸载器由 Inno 原生写、失败不
    静默报成功，zip PS1 只在卸载器实存时建卸载链/写静默串，
    唯 NSI 面静默。NSI 须写前清标志、写后查标志并复核在位，
    失败警告点名后果、静默只记日志、警告继续不阻断（同 112C
    口径）；PS1/ISS 写处登记同口径防漂移。
    """
    write = NSI.index('WriteUninstaller "$INSTDIR\\Uninstall-Jarvis.exe"')
    # Warning must land before the core registration that follows.
    reg = NSI.index('WriteRegStr HKLM "Software\\LIUHAO GLOBAL\\Jarvis" "InstallDir"')
    region = NSI[write:reg]
    assert "第一百一十三批 C" in NSI[max(0, write - 1200):reg], (
        "NSI WriteUninstaller 处未登记三面告知口径")
    # Error flag checked around the write (stale uninstaller case:
    # file exists but overwrite failed, existence alone cannot tell).
    before = NSI[max(0, write - 400):write]
    assert "ClearErrors" in before, "NSI WriteUninstaller 前未清错误标志"
    assert "IfErrors" in region, (
        "NSI WriteUninstaller 后未查错误标志，旧卸载器残留静默")
    # Existence re-checked after the write (fresh-install case).
    assert '${FileExists} "$INSTDIR\\Uninstall-Jarvis.exe"' in region, (
        "NSI WriteUninstaller 后未复核卸载器在位，缺失静默")
    assert "卸载器写入失败" in region, "NSI 卸载器写失败无警告"
    assert "旧版卸载器" in region, "NSI 警告未点明旧版卸载器残留后果"
    assert "${Silent}" in region, "NSI 卸载器警告静默安装须只记日志"
    # PS1: uninstall link / quiet string only for an existing
    # uninstaller, contract stated at that guard.
    assert "第一百一十三批 C" in PS1, "PS1 卸载器处未登记三面告知口径"
    # ISS: native uninstaller write, contract stated at the
    # cross-face uninstaller cleanup entry.
    assert "第一百一十三批 C" in ISS, "ISS 卸载器处未登记三面告知口径"
    iss_entry = ISS.index('Type: files; Name: "{app}\\Uninstall-Jarvis.exe"')
    assert "第一百一十三批 C" in ISS[max(0, iss_entry - 800):iss_entry]


def test_shortcut_create_failure_surfaced_all_faces() -> None:
    """快捷方式创建失败三面告知（第一百一十四批 C）。

    PS1 面顶层+组链两处 WScript.Shell Save() 此前无 try、无
    保存后复核、恒报「已创建」：已有链被锁/只读、桌面或开始
    菜单目录无权限时 Save 抛错中止整装（NSI 面收尾非零
    Abort「安装收尾失败」、zip 面抛错退出），而程序文件/
    登记/marker 已全部完成、重试同锁必再败，用户以为没装上。
    109C 删链失败已是收集残留警告继续，ISS 面 [Icons] 原生
    创建失败显性不静默，唯创建侧 PS1/NSI 面以整装失败收场。
    PS1 须逐链 try+保存后复核在位、组目录建失败收集并跳过
    组链、公共空组目录删失败入残留集，失败汇总警告点名入口
    缺失后果、警告继续不阻断；ISS/NSI 登记同口径防漂移。
    """
    assert "第一百一十四批 C" in PS1, "PS1 建链处未登记三面告知口径"
    # Failure collection exists beside the 109C residue collection.
    assert "$shortcutCreateFailed = @()" in PS1
    # Both Save() sites are guarded and re-checked for existence;
    # no bare Save() may remain outside a try block.
    assert PS1.count("$sc.Save()") == 2
    saves = [i for i in range(len(PS1)) if PS1.startswith("$sc.Save()", i)]
    for at in saves:
        window = PS1[max(0, at - 600):at + 600]
        assert "try {" in window, "PS1 Save() 未置于 try 内，失败中止整装"
        assert "Test-Path -LiteralPath $link" in window, (
            "PS1 Save() 后未复核快捷方式在位")
        assert "$shortcutCreateFailed +=" in window, (
            "PS1 建链失败未收集汇总")
    # Group dir creation failure is collected, not a hard abort.
    group_dir = PS1.index("New-Item -ItemType Directory -Force -Path (ConvertTo-EscapedPath $groupDir)")  # 127C 通配转义
    assert "try {" in PS1[max(0, group_dir - 400):group_dir], (
        "PS1 组目录创建未置于 try 内")
    # Common empty group dir removal failure joins the residue set.
    common_rm = PS1.index("Remove-Item -LiteralPath $commonGroupDir")
    assert "$staleLinkResidue += $commonGroupDir" in PS1[common_rm:common_rm + 600], (
        "PS1 公共空组目录删失败未入残留集，静默残留")
    # Summary warning lands before the completion banner.
    warn = PS1.index("警告：快捷方式未能创建")
    done = PS1.index('Write-Host "安装完成。"')
    assert warn < done, "PS1 建链失败警告须在报完成前"
    assert "安装继续" in PS1[warn:done]
    # ISS: native [Icons] creation, contract stated at that section.
    assert "第一百一十四批 C" in ISS, "ISS [Icons] 处未登记三面告知口径"
    icons = ISS.index("\n[Icons]\n")
    assert "第一百一十四批 C" in ISS[icons:icons + 1200]
    # NSI: creation via finish PS1, contract stated at that call.
    assert "第一百一十四批 C" in NSI, "NSI 收尾处未登记三面告知口径"
    finish = NSI.index('nsExec::ExecToLog \'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\\Install-Jarvis.ps1"')
    assert "第一百一十四批 C" in NSI[max(0, finish - 1500):finish]


def test_post_install_launch_failure_surfaced_all_faces() -> None:
    """装后自动启动失败三面告知（第一百一十五批 C）。

    PS1 面收尾裸 Start-Process 此前无 try：在「安装完成。」横幅
    之后、ErrorActionPreference=Stop 下，杀毒隔离 pythonw.exe/
    应用控制策略拦截/工作目录被删时抛错非零退出——zip 面自动
    化判整装失败，NSI 面收尾非零 Abort「安装收尾失败」，而程
    序文件/登记/marker/快捷方式已全部完成、重试同因必再败，
    用户以为没装上。ISS 面 [Run] postinstall nowait 启动不以
    成败判安装。PS1 须 try 包裹启动、失败警告点名程序已装好
    与手动启动入口、警告继续不阻断（脚本成功退出）；ISS/NSI
    登记同口径防漂移，NSI 不另拉起免双权威。
    """
    assert "第一百一十五批 C" in PS1, "PS1 启动处未登记三面告知口径"
    launch = PS1.index("Start-Process -FilePath $target")
    # The launch sits after the completion banner and inside the
    # -NoLaunch opt-out guard, wrapped in try/catch.
    done = PS1.index('Write-Host "安装完成。"')
    assert done < launch, "PS1 自动启动须在报安装完成之后"
    window = PS1[max(0, launch - 800):launch + 800]
    assert "if (-not $NoLaunch)" in window, "PS1 启动 opt-out 守卫丢失"
    assert "try {" in PS1[max(0, launch - 400):launch], (
        "PS1 Start-Process 未置于 try 内，启动失败中止整装")
    assert "} catch {" in PS1[launch:launch + 800], (
        "PS1 启动失败未 catch 警告继续")
    warn = PS1.index("警告：贾维斯未能自动启动")
    assert launch < warn, "PS1 启动失败警告须在启动尝试之后"
    assert "程序已装好" in PS1[warn:warn + 400], (
        "PS1 启动失败未点明程序已装好、非整装失败")
    assert "手动" in PS1[warn:warn + 400], (
        "PS1 启动失败未给手动启动入口")
    # No bare second launch site may bypass the guard.
    assert PS1.count("Start-Process -FilePath") == 1
    # ISS: [Run] postinstall nowait, contract stated at that entry.
    assert "第一百一十五批 C" in ISS, "ISS [Run] 处未登记三面告知口径"
    run = ISS.index("\n[Run]\n")
    assert "第一百一十五批 C" in ISS[run:run + 1200]
    assert "Flags: postinstall nowait skipifsilent" in ISS[run:run + 1200]
    # NSI: launch delegated to the finish PS1 (-NoLaunch arg),
    # contract stated at that call; no second launcher.
    assert "第一百一十五批 C" in NSI, "NSI 收尾处未登记三面告知口径"
    finish = NSI.index(
        'nsExec::ExecToLog \'powershell -NoProfile -ExecutionPolicy '
        'Bypass -File "$INSTDIR\\Install-Jarvis.ps1"')
    assert "第一百一十五批 C" in NSI[max(0, finish - 2000):finish]
    assert "$JarvisLaunchArg" in NSI[finish:finish + 300]


def test_group_link_preclear_delete_failure_surfaced_all_faces() -> None:
    """组链清旧/空组目录删除失败三面告知（第一百一十六批 C）。

    PS1 建组前清已知组链集与 opt-out 空组目录删此前为裸
    Remove-Item -Force：ErrorActionPreference=Stop 下已有组链
    被锁/只读、空组目录被占用时抛错中止整装——zip 面非零退
    出、NSI 面收尾非零报「安装收尾失败」，而程序文件/登记/
    marker 已全部完成、重试同锁必再败，且中止在建链失败收集
    与残留汇总警告之前。其余删链处均已 SilentlyContinue+删后
    复核收集残留警告继续（第一百零九/一百一十四批 C），唯用户
    组位置两处漏网。两处须同口径：删不掉收集残留汇总警告继
    续不阻断；将重建的组链不入残留集（Save 失败由建链收集
    告知，重建成功不误报）；空组目录确已删才报已移除。ISS
    [InstallDelete] {group} 整组清为 Inno 原生、失败显性不静
    默；NSI 经收尾 PS1 同口径、不另删链免双权威。
    """
    assert "第一百一十六批 C" in PS1, "PS1 组链清旧处未登记三面告知口径"
    # Pre-clear loop over the known group-link set: silenced delete,
    # post-delete recheck, residue collection for links that will
    # not be recreated (opt-out / target gone / AppName variants).
    preclear = PS1.index("foreach ($staleName in $staleGroupLinks)")
    # Top-level recreate loop only; the willRecreate probe inside
    # the pre-clear loop is indented and must not bound the window.
    recreate = PS1.index("\nforeach ($entry in $groupLinks) {")
    assert preclear < recreate, "PS1 组链清旧须在组链重建之前"
    window = PS1[preclear:recreate]
    assert ("Remove-Item -LiteralPath $staleLink -Force "
            "-ErrorAction SilentlyContinue") in window, (
        "PS1 组链清旧裸 Remove-Item，锁定时中止整装")
    assert "if (Test-Path -LiteralPath $staleLink)" in window, (
        "PS1 组链清旧未删后复核，删失败静默")
    assert "$staleLinkResidue += $staleLink" in window, (
        "PS1 组链清旧失败未收集残留汇总警告")
    assert "$willRecreate" in window, (
        "PS1 组链清旧未区分将重建链，重建成功会误报残留")
    # Opt-out empty group dir: silenced delete, residue on failure,
    # success message only after the dir is really gone.
    optout = PS1.index(
        "if ($NoStartMenuShortcut -and (Test-Path -LiteralPath $groupDir)")
    common = PS1.index("$commonProgramsDir =")
    assert optout < common, "PS1 opt-out 空组目录删须在公共集删之前"
    window = PS1[optout:common]
    assert ("Remove-Item -LiteralPath $groupDir -Force "
            "-ErrorAction SilentlyContinue") in window, (
        "PS1 opt-out 空组目录裸 Remove-Item，被占用时中止整装")
    assert "$staleLinkResidue += $groupDir" in window, (
        "PS1 opt-out 空组目录删失败未收集残留汇总警告")
    removed = window.index("已按 -NoStartMenuShortcut 移除空的开始菜单组")
    assert "else" in window[:removed], (
        "PS1 空组目录未删净也报已移除，告知不实")
    # No bare delete of either path may remain anywhere in PS1.
    assert "Remove-Item -LiteralPath $staleLink -Force\n" not in PS1
    assert "Remove-Item -LiteralPath $groupDir -Force\n" not in PS1
    # Residue summary warning sits before the completion banner.
    warn = PS1.index("警告：旧快捷方式未能删除")
    assert optout < warn < PS1.index('Write-Host "安装完成。"'), (
        "PS1 残留汇总警告须在报安装完成之前")
    # ISS: [InstallDelete] {group} whole-group clear, contract
    # stated at that entry.
    assert "第一百一十六批 C" in ISS, "ISS {group} 清组处未登记三面告知口径"
    group_clear = ISS.index('Type: filesandordirs; Name: "{group}"')
    assert "第一百一十六批 C" in ISS[max(0, group_clear - 1200):group_clear]
    # NSI: group-link clearing delegated to the finish PS1,
    # contract stated at that call; no second deleter.
    assert "第一百一十六批 C" in NSI, "NSI 收尾处未登记三面告知口径"
    finish = NSI.index(
        'nsExec::ExecToLog \'powershell -NoProfile -ExecutionPolicy '
        'Bypass -File "$INSTDIR\\Install-Jarvis.ps1"')
    assert "第一百一十六批 C" in NSI[max(0, finish - 2000):finish]
    assert "$JarvisStartMenuArg" in NSI[finish:finish + 300]


def test_empty_group_dir_delete_failure_surfaced_all_faces() -> None:
    """空组目录删除失败三面告知（第一百一十七批 C）。

    ISS 安装期四处空组目录删（/NOICONS 双位置 + 单位置去重
    双位置）此前裸 RemoveDir、返回值全丢弃：已知链删净但空
    Jarvis 组目录被锁/公共位置无权限时，空组残留开始菜单而
    安装报成功，用户明确取消开始菜单（或去重另一位置）后仍
    见 Jarvis 空组。zip PS1 用户空组目录（第一百一十六批 C）
    与公共空组目录（第一百一十四批 C）均已删后复核收集残留
    汇总警告，NSI 经收尾 PS1 同口径，唯 ISS 漏网。ISS 须同
    口径：空才删、删后仍在且仍空记 StaleLinkDeleteFailed
    汇总警告继续不阻断；目录非空（用户自加件）不删不误报，
    删后被放入文件亦不误报。
    """
    assert "第一百一十七批 C" in ISS, "ISS 空组目录删处未登记三面告知口径"
    assert "procedure TrackStaleGroupDirDelete(const Path: String);" in ISS, (
        "ISS 未抽空组目录删除跟踪 helper，四处裸 RemoveDir 失败静默")
    helper = ISS[ISS.index("procedure TrackStaleGroupDirDelete"):]
    helper = helper[:helper.index("\nend;")]
    assert "DirExists(Path)" in helper, (
        "ISS 空组目录删前未查存在，缺目录返 False 会误报")
    assert "not DataDirHasContent(Path)" in helper, (
        "ISS 空组目录未查空，非空用户自加件会被误报残留")
    assert "RemoveDir(Path)" in helper, "ISS helper 未真正删空组目录"
    assert helper.count("DataDirHasContent(Path)") >= 2, (
        "ISS 空组目录删后未复核仍空，删后被放入文件会误报")
    assert "StaleLinkDeleteFailed := True;" in helper, (
        "ISS 空组目录删失败未记汇总警告标志")
    post = ISS[ISS.index("procedure CurStepChanged"):]
    post = post[:post.index("SaveStringsToUTF8File")]
    assert post.count("TrackStaleGroupDirDelete(ExpandConstant(") == 4, (
        "ISS 四处空组目录删未逐处跟踪（opt-out/去重双位置）")
    for const in ("{userprograms}", "{commonprograms}"):
        assert post.count(
            f"TrackStaleGroupDirDelete(ExpandConstant('{const}\\Jarvis'))"
        ) == 2, const
    assert "RemoveDir(ExpandConstant(" not in post, (
        "ISS ssPostInstall 仍有裸 RemoveDir 删空组目录，失败静默")
    warn = ISS[ISS.index("if StaleLinkDeleteFailed then"):]
    warn = warn[:warn.index("静默安装时用户看不到向导页")]
    assert "空的 Jarvis 组目录" in warn, (
        "ISS 汇总警告未点名空组目录残留，用户不知手动删什么")
    assert "Log(" in warn and "if not WizardSilent then" in warn, (
        "ISS 空组目录残留须记日志、静默只记日志不弹框")
    # zip PS1: user (116C) and common (114C) empty group dirs
    # already collect residue; contract registered for 117C.
    assert "第一百一十七批 C" in PS1, "PS1 空组目录处未登记三面告知口径"
    assert "$staleLinkResidue += $groupDir" in PS1, (
        "PS1 用户空组目录删失败未收集残留汇总警告")
    assert "$staleLinkResidue += $commonGroupDir" in PS1, (
        "PS1 公共空组目录删失败未收集残留汇总警告")
    warn_ps1 = PS1.index("警告：旧快捷方式未能删除")
    assert warn_ps1 < PS1.index('Write-Host "安装完成。"'), (
        "PS1 残留汇总警告须在报安装完成之前")
    # NSI: empty-group-dir clearing delegated to the finish PS1,
    # contract stated at that call; no second deleter.
    assert "第一百一十七批 C" in NSI, "NSI 收尾处未登记三面告知口径"
    finish = NSI.index(
        'nsExec::ExecToLog \'powershell -NoProfile -ExecutionPolicy '
        'Bypass -File "$INSTDIR\\Install-Jarvis.ps1"')
    assert "第一百一十七批 C" in NSI[max(0, finish - 2500):finish]
    assert "$JarvisStartMenuArg" in NSI[finish:finish + 300]


def test_uninstall_empty_group_dir_delete_failure_surfaced_all_faces() -> None:
    """卸载期空组目录删除失败三面告知（第一百一十八批 C）。

    117C 只修安装期 opt-out/去重空组目录；卸载期同类仍静默：
    ISS 已知链只靠 [UninstallDelete] dirifempty 删组目录，
    usPostUninstall 复核重试删链（102C）后组目录变空也无人
    再删、空删失败更不进残留清单（102C 明言不在此列）；
    NSI 卸载宏 RMDir 组目录后只复核已知链残留，链删净但空
    组目录被锁/公共位置无权限时空 Jarvis 组残留开始菜单而
    卸载报成功、退出码 0；zip 手动卸载指引第 4 步只删链、
    只确认链删净，不提删空组文件夹。三面同口径：已知链删
    后空组目录再删一次，仍在且仍空即显性告知（ISS 进残留
    清单、NSI 警告+非零退出、zip 指引确认）；非空（用户
    自加件）不删不误报。
    """
    # ISS: helper + both locations after known-link recheck,
    # before the residue summary.
    assert "第一百一十八批 C" in ISS, "ISS 卸载空组目录处未登记三面告知口径"
    assert "procedure TryDeleteOwnedEmptyDir(const Path: String);" in ISS, (
        "ISS 未抽卸载空组目录删除 helper，dirifempty 失败静默")
    helper = ISS[ISS.index("procedure TryDeleteOwnedEmptyDir"):]
    helper = helper[:helper.index("\nend;")]
    assert "DirExists(Path)" in helper, (
        "ISS 卸载空组目录删前未查存在，缺目录会误报")
    assert helper.count("DataDirHasContent(Path)") >= 2, (
        "ISS 卸载空组目录未查空/删后未复核仍空，用户自加件会被误报")
    assert "RemoveDir(Path)" in helper, "ISS helper 未真正删空组目录"
    assert "UninstallResidue" in helper, (
        "ISS 卸载空组目录删失败未登记残留清单，静默残留")
    post = ISS[ISS.index("if CurUninstallStep = usPostUninstall"):]
    link_retry = post.index(
        "TryDeleteOwnedFile(ExpandConstant('{commonprograms}")
    summary = post.index("if UninstallResidue <> '' then")
    for const in ("{userprograms}", "{commonprograms}"):
        call = f"TryDeleteOwnedEmptyDir(ExpandConstant('{const}\\Jarvis'));"
        assert call in post, f"ISS 卸载未删 {const} 空组目录"
        assert link_retry < post.index(call) < summary, (
            "ISS 空组目录删须在已知链复核后、残留汇总前")
    assert "组目录空删失败属用户自加件保留口径，不在此列" not in ISS, (
        "ISS 102C 旧口径未更新，空组目录仍被排除在告知外")
    # NSI: macro (current/all both contexts) warns + nonzero
    # only when the group dir remains and is empty.
    assert "第一百一十八批 C" in NSI, "NSI 卸载空组目录处未登记三面告知口径"
    macro = NSI[NSI.index("!macro JarvisDeleteKnownLinks"):]
    macro = macro[:macro.index("!macroend")]
    assert 'RMDir "$SMPROGRAMS\\Jarvis"' in macro
    assert 'FindFirst $R9 $R8 "$SMPROGRAMS\\Jarvis\\*.*"' in macro, (
        "NSI 卸载未查组目录是否仍空，空组残留静默")
    assert '".."' in macro, "NSI 组目录空判定未跳过 ..，空组会被判非空漏报"
    assert '"."' in macro, "NSI 组目录空判定未跳过 .，空组会被判非空漏报"
    group_warn = macro.index('DetailPrint "警告：空的 Jarvis 组目录未能删除')
    assert macro.index("快捷方式未能完全删除") < group_warn, (
        "NSI 空组目录告知须在已知链残留复核之后，避免与死链警告重复")
    tail = macro[group_warn:]
    assert "DetailPrint" in tail, "NSI 空组目录残留未记日志告知"
    assert "MessageBox" in tail, "NSI 空组目录残留非静默未弹框告知"
    assert "SetErrorLevel 1" in tail, (
        "NSI 空组目录残留未置非零退出，自动化判卸载成功")
    assert "${Silent}" in tail, "NSI 空组目录残留静默卸载不应弹框"
    # zip PS1 manual-uninstall guidance: delete the empty group
    # folder too and confirm, keep non-empty user content.
    assert "第一百一十八批 C" in PS1, "PS1 卸载指引未登记三面告知口径"
    guide = PS1[:PS1.index("[CmdletBinding()]")]
    assert "空的 Jarvis 组文件夹" in guide, (
        "zip 手动卸载指引未提删空组文件夹，照指引做仍留空组")
    assert guide.index("确认快捷方式已完全删除") < guide.index(
        "空的 Jarvis 组文件夹"), "zip 指引空组文件夹须在删链确认之后"
    assert "组文件夹非空" in guide, (
        "zip 指引未说明非空组文件夹保留用户自加件")


def test_uninstall_app_tree_untracked_residue_surfaced_all_faces() -> None:
    """119C: untracked residue left in the ISS program tree
    must not claim a clean uninstall.  98C closed the NSI
    face (RMDir /r plus existence re-check) and the zip
    guidance (confirm the program directory is gone), and
    the ISS face names owned files it could not delete
    (UninstallResidue).  But Inno only deletes manifest
    files plus the listed [UninstallDelete] set: runtime
    residue outside that set -- __pycache__ trees when the
    purge_pycache [UninstallRun] entry fails (its exit code
    is ignored and the script itself swallows rmtree
    errors), non-empty {app}\\logs / data / plugins
    (dirifempty only), a locked {app}\\bootstrap.log or
    data-dir.txt -- stays in {app} with no entry point
    (shortcuts and registration already gone) while the
    uninstaller reports success.  The ISS face must scan
    the program tree top level in usPostUninstall, exclude
    only the uninstaller self files Inno removes after
    (unins000.exe/.dat, else every uninstall false-alarms),
    and register any remaining names in UninstallResidue
    (silent log only, never delete untracked user files,
    never abort).  NSI/zip already surface the whole tree;
    they only register the shared口径."""
    # ISS: scan helper + call before the residue summary.
    assert "第一百一十九批 C" in ISS, "ISS 程序目录残留处未登记三面告知口径"
    assert "procedure RegisterAppTreeResidue;" in ISS, (
        "ISS 未抽程序目录残留扫描 helper，清单外残留静默")
    helper = ISS[ISS.index("procedure RegisterAppTreeResidue;"):]
    helper = helper[:helper.index("\nend;")]
    assert "FindFirst(ExpandConstant('{app}') + '\\*'" in helper, (
        "ISS 未扫描程序目录顶层残留")
    for skip in ("'.'", "'..'", "'unins000.exe'", "'unins000.dat'"):
        assert skip in helper, f"ISS 程序目录残留扫描未排除 {skip}，会误报"
    assert "UninstallResidue" in helper, (
        "ISS 程序目录残留未登记残留清单，静默残留")
    assert "程序目录仍有残留" in helper, "ISS 程序目录残留未点名告知"
    assert "DelTree" not in helper, (
        "ISS 清单外残留只告知不删除，用户自加件不得被卸载器删")
    assert "DeleteFile" not in helper, (
        "ISS 清单外残留只告知不删除，用户自加件不得被卸载器删")
    post = ISS[ISS.index("if CurUninstallStep = usPostUninstall"):]
    call = post.index("RegisterAppTreeResidue;")
    summary = post.index("if UninstallResidue <> '' then")
    assert call < summary, "ISS 程序目录残留扫描须在残留汇总前"
    assert "if not UninstallSilent then" in post[summary:], (
        "ISS 静默卸载残留只记日志不弹框")
    # NSI: whole-tree re-check already surfaces residue;
    # register the shared口径 beside it.
    assert "第一百一十九批 C" in NSI, "NSI 程序目录残留处未登记三面告知口径"
    uninst = NSI[NSI.index('Section "Uninstall"'):]
    assert uninst.index('RMDir /r "$INSTDIR"') < uninst.index(
        "程序目录未能完全删除")
    # Zip PS1 guidance: confirm-gone gate already there;
    # register the shared口径 in step 3.
    assert "第一百一十九批 C" in PS1, "PS1 卸载指引未登记三面告知口径"
    guide = PS1[:PS1.index("[CmdletBinding()]")]
    assert guide.index("确认程序目录已完全删除") < guide.index(
        "第一百一十九批 C") < guide.index("删除桌面与开始菜单"), (
        "zip 指引程序目录残留口径须登记在第 3 步确认门处")


def test_setup_mutex_creation_failure_fail_closed_all_faces() -> None:
    """120C: total mutex-creation failure must not fail open.

    The zip PS1 face throws and stops with zero changes when
    neither the Global nor the Local setup mutex can be
    created.  The ISS face only logged and continued without
    any concurrency protection, and the NSI face silently
    continued with a zero handle (only the 183 duplicate case
    was checked): an install/uninstall could then race
    another installer/uninstaller clearing roots, deleting
    the tree and writing registration, yet report success.
    All faces must fail closed before any change, with a
    message distinct from the duplicate-instance one."""
    # ISS: creation failure returns False with its own message;
    # both callers surface that message, not the duplicate one.
    assert "第一百二十批 C" in ISS, "ISS 互斥创建失败处未登记三面口径"
    acquire = ISS[ISS.index("function AcquireSetupMutex"):]
    acquire = acquire[:acquire.index("function DDriveUsable")]
    assert "跳过并发保护" not in acquire, (
        "ISS 互斥创建失败仍跳过并发保护继续，fail-open")
    assert "无法取得安装互斥对象" in acquire, (
        "ISS 互斥创建失败未点名告知")
    failed = acquire[acquire.index("无法取得安装互斥对象"):]
    assert "Result := False" in failed, (
        "ISS 互斥创建失败未中止，仍无保护继续")
    assert ISS.count("MsgBox(SetupMutexErrorMsg") == 2, (
        "ISS 安装/卸载两调用方未用互斥失败专属文案")
    # NSI: zero handle after both attempts aborts in the macro
    # shared by install and uninstall.
    assert "第一百二十批 C" in NSI, "NSI 互斥创建失败处未登记三面口径"
    macro = NSI[NSI.index("!macro JarvisAcquireSetupMutex"):]
    macro = macro[:macro.index("!macroend")]
    assert "无法取得安装互斥对象" in macro, (
        "NSI 互斥创建失败未点名告知，句柄 0 静默继续")
    zero = macro[macro.index("${If} $0 == 0", macro.index("183")):]
    assert "Abort" in zero, "NSI 互斥创建失败未中止，仍无保护继续"
    assert "未改动任何文件" in zero, "NSI 互斥创建失败未声明零改动"
    # Zip PS1: already fail-closed; register the shared口径.
    assert "第一百二十批 C" in PS1, "PS1 互斥处未登记三面口径"
    enter = PS1[PS1.index("function Enter-SetupMutex"):]
    enter = enter[:enter.index("\nfunction ", 10)]
    assert 'throw "无法取得安装互斥对象' in enter, (
        "PS1 互斥创建失败未中止零改动")


def test_backup_root_preflight_all_faces() -> None:
    """121C: the upgrade backup root must pass the same
    preflight on every face before stop/clear/copy.

    The zip PS1 preflight only probed the backup root for
    writability (the NSI face shares it via -PreflightOnly):
    a reserved device name, trailing dot/space segment or a
    relative path passed, and the relative value was written
    verbatim into HKCU\\Environment, to be resolved against
    whatever cwd the upgrader later runs in.  The ISS face
    only guarded the default derivation landing on the
    system drive (an explicit /BACKUPS= bypassed even the
    no-drive fail-closed check): reserved/relative/unwritable
    backup roots were discovered only when [Dirs] created
    the directory after stop and InstallDelete root-clearing
    (half-installed), or the bad root was registered and the
    install reported success.  All faces must reject a
    non-absolute, unusable-name or unwritable backup root
    with zero changes, naming the override to fix it."""
    # ISS: PrepareToInstall checks the resolved backup root
    # (explicit, stamped or derived) before the stop block.
    assert "第一百二十一批 C" in ISS, "ISS 备份根预检处未登记三面口径"
    prep = ISS[ISS.index("function PrepareToInstall"):]
    prep = prep[:prep.index("procedure CurPageChanged")]
    assert "DirNameIssue(BackupRoot)" in prep, (
        "ISS 备份根保留名/尾点尾空格未预检，[Dirs] 才失败半装")
    assert "DirCreatable(BackupRoot)" in prep, (
        "ISS 备份根不可写未预检，停服清根后才失败半装")
    assert "备份目录不可写" in prep, "ISS 备份根不可写未点名告知"
    assert prep.index("DirCreatable(BackupRoot)") < prep.index(
        "src.desktop stop"), "ISS 备份根预检不在停服之前"
    # Zip PS1: absolute + usable name before the writable
    # probes, all before PreflightOnly returns / any change.
    assert "第一百二十一批 C" in PS1, "PS1 备份根预检处未登记三面口径"
    assert 'Assert-DirNameUsable $BackupRoot "备份目录"' in PS1, (
        "PS1 备份根保留名/尾点尾空格未预检，坏值写进升级环境")
    assert "IsPathRooted($BackupRoot)" in PS1, (
        "PS1 相对备份根未拒绝，原样写进环境按升级 cwd 解析")
    assert PS1.index("IsPathRooted($BackupRoot)") < PS1.index(
        "Assert-DirWritablePreflight $BackupRoot"), (
        "PS1 备份根绝对/名预检不在可写探写之前")
    # NSI: /BACKUPS= reaches the shared PS1 preflight before
    # stop/clear/extract, so the same rejection applies.
    assert "第一百二十一批 C" in NSI, "NSI 备份根预检处未登记三面口径"
    preflight = NSI[NSI.index("-PreflightOnly"):]
    assert "$JarvisBackupArg" in preflight[:200], (
        "NSI /BACKUPS= 未进 PS1 预检，备份根预检被绕过")


def test_program_dir_inside_data_dir_rejected_all_faces() -> None:
    """122C: program-inside-data nesting must be rejected on
    every face before stop/clear/copy.

    The zip PS1 preflight rejects nesting both ways (data in
    program and program in data; the NSI face shares it via
    -PreflightOnly).  The ISS wizard data page and
    PrepareToInstall only checked data-inside-program: picking
    program D:\\MyData\\Jarvis with data D:\\MyData in the
    wizard, or silent /DIR=D:\\JarvisData\\Jarvis
    /DATA=D:\\JarvisData, installed successfully with the
    program tree inside the data tree -- uninstall's
    delete-data offer then DelTrees the whole data directory
    including the program and the uninstaller itself, and
    upgrade root-clearing runs inside the data tree.  All
    faces must reject program-inside-data with zero changes,
    naming a dedicated program directory instead."""
    # ISS: wizard data page rejects the reverse nesting too,
    # not only data-inside-program.
    assert "第一百二十二批 C" in ISS, "ISS 程序在数据内处未登记三面口径"
    page = ISS[ISS.index("function NextButtonClick"):]
    page = page[:page.index("function IsConflictingDir")]
    assert "IsSameOrChildDir(WizardForm.DirEdit.Text, Dir)" in page, (
        "ISS 向导数据页未查程序目录在数据目录内，放行嵌套安装")
    assert "程序目录不能放在数据目录里" in page, (
        "ISS 向导程序在数据内未点名告知")
    # ISS: PrepareToInstall (silent installs skip the wizard)
    # rejects it before the stop block.
    prep = ISS[ISS.index("function PrepareToInstall"):]
    prep = prep[:prep.index("procedure CurPageChanged")]
    assert "IsSameOrChildDir(Dir, ResolvedDataDir)" in prep, (
        "ISS 静默安装未查程序目录在数据目录内，放行嵌套安装")
    assert "程序目录不能放在数据目录里" in prep, (
        "ISS 静默程序在数据内未点名告知")
    assert prep.index("IsSameOrChildDir(Dir, ResolvedDataDir)") < prep.index(
        "src.desktop stop"), "ISS 程序在数据内预检不在停服之前"
    # Zip PS1: already rejects both ways; register the口径.
    assert "第一百二十二批 C" in PS1, "PS1 程序在数据内处未登记三面口径"
    assert "Test-SameOrChildDir $InstallDir $DataDir" in PS1, (
        "PS1 程序目录在数据目录内未拒绝")
    assert PS1.index("Test-SameOrChildDir $InstallDir $DataDir") < PS1.index(
        "if ($PreflightOnly)"), "PS1 程序在数据内预检不在预检退出之前"
    # NSI: /DATA= reaches the shared PS1 preflight before
    # stop/clear/extract, so the same rejection applies.
    assert "第一百二十二批 C" in NSI, "NSI 程序在数据内处未登记三面口径"
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，程序在数据内预检被绕过")


def test_backup_root_nesting_with_program_data_rejected_all_faces() -> None:
    """123C: the backup root must not nest with the program
    or data directory in either direction, on any face.

    Program/data nesting is rejected both ways (122C) and the
    backup root passes name/writable preflight (121C), but no
    face checked the backup root against the other two trees:
    /BACKUPS=D:\\Jarvis\\backups (inside the program tree) or
    D:\\JarvisData\\backups (inside the data tree) installed
    fine, so uninstall's program-tree delete / delete-data
    DelTree wiped every upgrade backup with it, and a data
    snapshot would recursively include the backup root.
    The reverse also passed: program or data inside the
    backup root (e.g. data D:\\JarvisBackups\\data with the
    derived root D:\\JarvisBackups) puts live trees inside
    the tree backup retention manages.  All faces must reject
    backup/program and backup/data nesting both ways with
    zero changes, naming a dedicated backup directory."""
    # ISS: PrepareToInstall rejects all four nestings before
    # the stop block (silent installs skip the wizard).
    assert "第一百二十三批 C" in ISS, "ISS 备份根嵌套处未登记三面口径"
    prep = ISS[ISS.index("function PrepareToInstall"):]
    prep = prep[:prep.index("procedure CurPageChanged")]
    for expr in (
        "IsSameOrChildDir(BackupRoot, Dir)",
        "IsSameOrChildDir(BackupRoot, ResolvedDataDir)",
        "IsSameOrChildDir(Dir, BackupRoot)",
        "IsSameOrChildDir(ResolvedDataDir, BackupRoot)",
    ):
        assert expr in prep, f"ISS 备份根嵌套未拒绝：{expr}"
        assert prep.index(expr) < prep.index("src.desktop stop"), (
            f"ISS 备份根嵌套预检不在停服之前：{expr}")
    assert "备份目录不能放在程序目录里" in prep, (
        "ISS 备份在程序内未点名告知")
    assert "备份目录不能放在数据目录里" in prep, (
        "ISS 备份在数据内未点名告知")
    # Zip PS1: same four rejections in preflight, before the
    # writable probes and the PreflightOnly return.
    assert "第一百二十三批 C" in PS1, "PS1 备份根嵌套处未登记三面口径"
    for expr in (
        "Test-SameOrChildDir $BackupRoot $InstallDir",
        "Test-SameOrChildDir $BackupRoot $DataDir",
        "Test-SameOrChildDir $InstallDir $BackupRoot",
        "Test-SameOrChildDir $DataDir $BackupRoot",
    ):
        assert expr in PS1, f"PS1 备份根嵌套未拒绝：{expr}"
        assert PS1.index(expr) < PS1.index(
            "Assert-DirWritablePreflight $BackupRoot"), (
            f"PS1 备份根嵌套预检不在可写探写之前：{expr}")
    assert "备份目录不能放在程序目录里" in PS1, (
        "PS1 备份在程序内未点名告知")
    assert "备份目录不能放在数据目录里" in PS1, (
        "PS1 备份在数据内未点名告知")
    # NSI: /BACKUPS= and /DATA= reach the shared PS1
    # preflight (with $INSTDIR) before stop/clear/extract,
    # so the same rejections apply on that face.
    assert "第一百二十三批 C" in NSI, "NSI 备份根嵌套处未登记三面口径"
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisBackupArg" in preflight[:200], (
        "NSI /BACKUPS= 未进 PS1 预检，备份根嵌套预检被绕过")
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，备份根嵌套预检被绕过")


def test_data_backup_dangerous_roots_rejected_all_faces() -> None:
    """124C: data and backup dirs must not be dangerous roots.

    The program dir rejects drive roots, the Windows tree and
    exact user roots (24C) and data rejects the Program Files
    tree, but data/backup accepted D:\\, C:\\Windows\\...,
    %USERPROFILE%, Desktop, Documents, %LOCALAPPDATA%,
    %APPDATA% and %TEMP% themselves on every face.  The app
    then writes the account DB and keys into a shared root,
    and uninstall delete-data diverges: NSI refuses to offer
    deleting such roots (95C) so secrets have no supported
    clean path, while ISS offered DelTree on the whole
    profile/Desktop/Windows tree.  All faces must reject
    dangerous data/backup roots with zero changes, and ISS
    uninstall must skip such candidates like NSI."""
    # ISS: shared predicate mirrors the program-dir guard set
    # (drive root, Windows/System32 tree, exact user roots).
    assert "第一百二十四批 C" in ISS, "ISS 危险根处未登记三面口径"
    assert "function IsDangerousDedicatedDir" in ISS, (
        "ISS 缺数据/备份危险根判定")
    pred = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    pred = pred[:pred.index("function DriveKindHint")]
    for needle in ("'{win}'", "'{sys}'", "'{%USERPROFILE}'",
                   "'{userdocs}'", "'{userdesktop}'",
                   "'{localappdata}'", "'{userappdata}'",
                   "'{tmp}'"):
        assert needle in pred, f"ISS 危险根集缺 {needle}"
    # ISS wizard data page + PrepareToInstall (silent) reject
    # data and backup dangerous roots before the stop block.
    wizard = ISS[ISS.index("function NextButtonClick"):]
    wizard = wizard[:wizard.index("function InitializeUninstall")]
    assert "IsDangerousDedicatedDir(Dir)" in wizard, (
        "ISS 向导数据页未拒绝危险数据根")
    prep = ISS[ISS.index("function PrepareToInstall"):]
    prep = prep[:prep.index("procedure CurPageChanged")]
    for expr in ("IsDangerousDedicatedDir(ResolvedDataDir)",
                 "IsDangerousDedicatedDir(BackupRoot)"):
        assert expr in prep, f"ISS 预检未拒绝：{expr}"
        assert prep.index(expr) < prep.index("src.desktop stop"), (
            f"ISS 危险根预检不在停服之前：{expr}")
    assert "数据目录不能是盘根、系统目录或用户目录根" in prep, (
        "ISS 数据危险根未点名告知")
    assert "备份目录不能是盘根、系统目录或用户目录根" in prep, (
        "ISS 备份危险根未点名告知")
    # ISS uninstall delete-data skips dangerous candidates
    # (legacy/tampered registry), mirroring the NSI 95C list,
    # instead of offering DelTree on a shared root.
    uninst = ISS[ISS.index("Candidates[0] := UninstallDataDir"):]
    assert "IsDangerousDedicatedDir(Candidates[I])" in uninst, (
        "ISS 卸载删数据未跳过危险根候选")
    assert uninst.index(
        "IsDangerousDedicatedDir(Candidates[I])") < uninst.index(
        "DelTree(Dir, True, True, True)"), (
        "ISS 卸载危险根护栏不在 DelTree 之前")
    # Zip PS1: Assert-SafeDataDir grows the same set and the
    # backup root gets the same assert in preflight, before
    # the writable probes / PreflightOnly return.
    assert "第一百二十四批 C" in PS1, "PS1 危险根处未登记三面口径"
    assert "function Assert-SafeDedicatedDir" in PS1, (
        "PS1 缺数据/备份危险根判定")
    ps_pred = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    ps_pred = ps_pred[:ps_pred.index("function Assert-FreeSpaceMB")]
    for needle in ("$env:SystemRoot", "$env:USERPROFILE",
                   '"Documents"', '"Desktop"',
                   "$env:LOCALAPPDATA", "$env:APPDATA", "$env:TEMP"):
        assert needle in ps_pred, f"PS1 危险根集缺 {needle}"
    assert 'Assert-SafeDedicatedDir $DataDir "数据目录"' in PS1, (
        "PS1 预检未拒绝危险数据根")
    assert 'Assert-SafeDedicatedDir $BackupRoot "备份目录"' in PS1, (
        "PS1 预检未拒绝危险备份根")
    assert PS1.index(
        'Assert-SafeDedicatedDir $BackupRoot') < PS1.index(
        "Assert-DirWritablePreflight $BackupRoot"), (
        "PS1 备份危险根预检不在可写探写之前")
    assert "不能是盘根、系统目录或用户目录根" in PS1, (
        "PS1 危险根未点名告知")
    # NSI: /DATA= and /BACKUPS= reach the shared PS1
    # preflight before stop/clear/extract, so the same
    # rejections apply; its uninstall exact-root list (95C)
    # stays the mirror for the ISS uninstall skip.
    assert "第一百二十四批 C" in NSI, "NSI 危险根处未登记三面口径"
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，危险根预检被绕过")
    assert "$JarvisBackupArg" in preflight[:200], (
        "NSI /BACKUPS= 未进 PS1 预检，危险根预检被绕过")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index('Section "Uninstall"')]
    for needle in ("$WINDIR", "$PROFILE", "$DESKTOP", "$TEMP"):
        assert needle in offer, f"NSI 卸载危险根集缺 {needle}"


def test_program_dir_dangerous_roots_rejected_all_faces() -> None:
    """125C: ISS program dir must reject dangerous roots too.

    The 24C program-dir guard only landed on zip PS1
    (Assert-SafeInstallDir) and NSI (JarvisGuardInstDir); the
    ISS wizard dir page and PrepareToInstall never rejected
    /DIR=D:\\ (data moved elsewhere), C:\\Windows\\...,
    %USERPROFILE%/Desktop/Documents/%LOCALAPPDATA%/%APPDATA%/
    %TEMP% themselves, Program Files itself, or the
    D:\\JarvisData tree.  Program files then scatter over a
    shared root, [InstallDelete] recursively clears
    {app}\\sidecar/go-engine/runtime-node/ui2-workbench
    under it (deleting same-named user dirs), and the
    registered location is later refused by the PS1/NSI
    guards, so cross-face upgrade has no supported path.
    ISS must reject the same set with zero changes."""
    # ISS: predicate mirrors the PS1/NSI guard set (drive
    # root/no drive, data + Windows/System32 trees, exact
    # Program Files and user roots).
    assert "第一百二十五批 C" in ISS, "ISS 程序目录护栏处未登记三面口径"
    assert "function IsDangerousProgramDir" in ISS, (
        "ISS 缺程序目录危险根判定")
    pred = ISS[ISS.index("function IsDangerousProgramDir"):]
    pred = pred[:pred.index("function DriveKindHint")]
    for needle in ("'D:\\JarvisData'", "'{win}'", "'{sys}'",
                   "'{commonpf}'", "'{commonpf32}'",
                   "'{commonpf64}'", "'{%USERPROFILE}'",
                   "'{userdocs}'", "'{userdesktop}'",
                   "'{localappdata}'", "'{userappdata}'",
                   "'{tmp}'"):
        assert needle in pred, f"ISS 程序目录护栏集缺 {needle}"
    assert "IsSameOrChildDir(Full, 'D:\\JarvisData')" in pred, (
        "ISS 程序目录护栏未整树拒绝数据目录树")
    # UNC and drive-relative paths rejected like PS1/NSI
    # (ExtractFileDrive alone passes both forms).
    assert "Copy(Full, 1, 2)" in pred, "ISS 程序目录护栏未拒绝 UNC"
    assert "Copy(Full, 3, 1)" in pred, (
        "ISS 程序目录护栏未拒绝盘符相对路径")
    # ISS wizard dir page + PrepareToInstall (silent) reject
    # before the stop block, naming a dedicated directory.
    wizard = ISS[ISS.index("function NextButtonClick"):]
    wizard = wizard[:wizard.index("function InitializeUninstall")]
    assert "IsDangerousProgramDir(WizardForm.DirEdit.Text)" in wizard, (
        "ISS 向导目录页未拒绝危险程序目录")
    prep = ISS[ISS.index("function PrepareToInstall"):]
    prep = prep[:prep.index("procedure CurPageChanged")]
    assert "IsDangerousProgramDir(Dir)" in prep, (
        "ISS 预检未拒绝危险程序目录（静默 /DIR= 绕过）")
    assert prep.index("IsDangerousProgramDir(Dir)") < prep.index(
        "src.desktop stop"), "ISS 程序目录护栏不在停服之前"
    assert "程序目录不能是盘根、系统目录或用户目录根" in prep, (
        "ISS 程序目录危险根未点名告知")
    # Zip PS1: the 24C guard stays the mirror, called before
    # stop/clear/copy; 125C registers the three-face rule.
    assert "第一百二十五批 C" in PS1, "PS1 程序目录护栏处未登记三面口径"
    assert PS1.index("Assert-SafeInstallDir $InstallDir") < PS1.index(
        "-m src.desktop stop"), "PS1 程序目录护栏不在停服之前"
    # NSI: guard macro keeps the same tree/exact set and runs
    # in the install section before extraction.
    assert "第一百二十五批 C" in NSI, "NSI 程序目录护栏处未登记三面口径"
    macro = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    macro = macro[:macro.index("!macroend")]
    for needle in ("D:\\JarvisData", "$WINDIR", "$SYSDIR",
                   "$PROGRAMFILES", "$PROFILE", "$DOCUMENTS",
                   "$DESKTOP", "$LOCALAPPDATA", "$APPDATA",
                   "$TEMP"):
        assert needle in macro, f"NSI 程序目录护栏集缺 {needle}"
    section = NSI[NSI.index('Section "Jarvis'):]
    assert section.index("!insertmacro JarvisGuardInstDir") < \
        section.index('File /r "../dist/Jarvis-${VERSION}/*.*"'), (
            "NSI 程序目录护栏不在解压之前")


def test_relative_and_drive_relative_dirs_rejected_all_faces() -> None:
    """126C: relative / drive-relative dirs rejected all faces.

    Program dir: ISS rejects relative, drive-relative and UNC
    (125C), but NSI JarvisGuardInstDir only checked the colon
    at position 2 (so /D=D:Jarvis passed) and zip PS1
    Assert-SafeInstallDir ran GetFullPath first, masking
    -InstallDir Jarvis / D:Jarvis into the install cwd.
    Data dir: ISS rejects plain relative but passed
    drive-relative /DATA=D:JarvisData; PS1
    Assert-SafeDedicatedDir GetFullPath-masked both forms
    (NSI /DATA= shares that preflight).  Backup root: PS1/NSI
    already reject both forms, ISS passed
    /BACKUPS=D:JarvisBackups.  Every face registers the
    verbatim value (InstallDir/DataDir marker/registry,
    backup HKCU Environment), so a relative value later
    resolves against a different cwd (app launch, upgrader,
    uninstaller): split installs, data that looks lost, and
    uninstall deleting a different tree than was installed.
    All three dirs must be drive-absolute on every face
    (data/backup UNC subdirs stay allowed, as before)."""
    # ISS: dedicated predicate (wizard data page,
    # PrepareToInstall data+backup, uninstall candidate skip
    # all share it) rejects drive-relative, not only plain
    # relative via empty ExtractFileDrive.
    assert "第一百二十六批 C" in ISS, "ISS 相对路径处未登记三面口径"
    pred = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    pred = pred[:pred.index("function IsDangerousProgramDir")]
    assert "(Copy(Full, 2, 1) = ':')" in pred, (
        "ISS 数据/备份盘符相对路径未拒绝，原样登记按 cwd 解析")
    assert "(Copy(Full, 3, 1) <> '\\')" in pred, (
        "ISS 数据/备份盘符相对路径未拒绝，原样登记按 cwd 解析")
    # Zip PS1: both asserts check the ORIGINAL path form
    # before GetFullPath can mask it against the install cwd.
    assert "第一百二十六批 C" in PS1, "PS1 相对路径处未登记三面口径"
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index("function Assert-DirNameUsable")]
    assert "$Path -notmatch '^[A-Za-z]:\\\\'" in install, (
        "PS1 程序目录相对/盘符相对未拒绝，GetFullPath 掩盖后装成")
    assert install.index("$Path -notmatch") < install.index(
        "GetFullPath"), "PS1 程序目录原始路径检查不在 GetFullPath 之前"
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert "$Path -notmatch '^[A-Za-z]:\\\\'" in dedicated, (
        "PS1 数据/备份相对/盘符相对未拒绝，GetFullPath 掩盖后装成")
    assert dedicated.index("$Path -notmatch") < dedicated.index(
        "GetFullPath"), "PS1 数据/备份原始路径检查不在 GetFullPath 之前"
    # Data/backup UNC subdirs stay allowed (network-drive data
    # is a warned-but-supported choice on the ISS face).
    assert "$Path -notmatch '^\\\\\\\\'" in dedicated, (
        "PS1 数据/备份 UNC 子目录被误拒，与 ISS 口径不一致")
    # NSI: guard macro checks the backslash at position 3, so
    # drive-relative /D=D:Jarvis aborts like ISS/PS1; /DATA=
    # and /BACKUPS= reach the shared PS1 preflight.
    assert "第一百二十六批 C" in NSI, "NSI 相对路径处未登记三面口径"
    macro = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    macro = macro[:macro.index("!macroend")]
    assert "StrCpy $R2 $JarvisGuardDir 1 2" in macro, (
        "NSI 程序目录盘符相对未拒绝，只查冒号放行 D:Jarvis")
    assert '$R2 != "\\"' in macro, (
        "NSI 程序目录盘符相对未拒绝，只查冒号放行 D:Jarvis")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，相对数据目录被绕过")
    assert "$JarvisBackupArg" in preflight[:200], (
        "NSI /BACKUPS= 未进 PS1 预检，相对备份目录被绕过")


def test_wildcard_chars_in_dirs_literal_all_faces() -> None:
    """127C: [ ] / backtick in dir names stay literal all faces.

    Brackets and backtick are legal NTFS name characters, so
    D:\\Jarvis[1] (program), a bracketed data/backup root, or a
    bracketed user profile (start-menu group dir) installs fine
    on the ISS/NSI faces, whose Win32 calls treat [ ] literally
    (only * ? are wildcards there, and those cannot appear in a
    real name).  PowerShell -Path is different: [1] is a
    character class and backtick is the escape character, so
    every zip-PS1 filesystem -Path built from those dirs
    resolved as a pattern -- overlay-clear
    Get-ChildItem -Path "$InstallDir\\config\\*.lock" matched a
    SIBLING tree (D:\\Jarvis1\\config\\*.lock, production.yaml,
    docker.env) and deleted its files while this tree's stale
    locks survived the clear, New-Item directory/probe creation
    and Push-Location for the stop step resolved to the sibling
    or failed, and the install still reported success.  The NSI
    face reaches the same PS1 for its finishing steps, so it
    shared the defect.  Root fix on the PS1 face: escape every
    filesystem -Path derived from a user dir with
    WildcardPattern::Escape (the intended *.lock wildcard in
    the clear set stays a wildcard), Push-Location/Split-Path
    go -LiteralPath; ISS/NSI register the same literal-name
    contract and must not start rejecting legal bracket names
    that existing installs already use."""
    assert "第一百二十七批 C" in PS1, "PS1 通配字符处未登记三面口径"
    assert "[System.Management.Automation.WildcardPattern]::Escape" in PS1, (
        "PS1 无通配转义助手，[ ]/反引号目录仍按模式解析")
    # Every filesystem New-Item -Path (program/data/backup/group
    # dirs, probe files, copy destinations' parents) must route
    # through the escape helper; the HKCU registry New-Item is a
    # fixed key path and stays untouched.
    fs_new = [ln for ln in PS1.splitlines()
              if "New-Item" in ln and "-Path " in ln and "HKCU:" not in ln]
    assert len(fs_new) >= 11, f"PS1 文件系统 New-Item 盘点异常：{fs_new}"
    for ln in fs_new:
        assert "ConvertTo-EscapedPath" in ln, (
            f"PS1 New-Item 未转义通配字符，括号目录建错树：{ln.strip()}")
    # Overlay-clear: escape the install-dir part only, the
    # clear set's own *.lock must remain a wildcard.
    assert ("Get-ChildItem -Path (Join-Path "
            "(ConvertTo-EscapedPath $InstallDir) $clearFile)") in PS1, (
        "PS1 清根 Get-ChildItem 未转义程序目录，误删兄弟树 config")
    assert '"config\\*.lock"' in PS1, "PS1 清根 *.lock 通配被误转义"
    # Stop step runs from the install dir; source/probe/dest
    # parents are split from user-derived paths.
    assert "Push-Location -LiteralPath $InstallDir" in PS1, (
        "PS1 停服 Push-Location 未字面化，括号目录解析到兄弟树")
    for ln in PS1.splitlines():
        if "Split-Path" in ln and not ln.strip().startswith("#"):
            assert "-LiteralPath" in ln, (
                f"PS1 Split-Path 未字面化：{ln.strip()}")
    # ISS/NSI: legal bracket names stay accepted and literal;
    # both faces register the contract so a future guard does
    # not reject existing bracketed installs on upgrade.
    assert "第一百二十七批 C" in ISS, "ISS 通配字符处未登记三面口径"
    assert "第一百二十七批 C" in NSI, "NSI 通配字符处未登记三面口径"
    assert 'Delete "$INSTDIR\\config\\*.lock"' in NSI, (
        "NSI 清根 *.lock 被改动，Win32 通配只有 * ?、[ ] 本是字面")


def test_illegal_chars_in_dirs_rejected_all_faces() -> None:
    """128C: NTFS-illegal chars in dir segments rejected preflight.

    The three faces' dir-name preflight (ISS DirNameIssue, PS1
    Assert-DirNameUsable, NSI JarvisCheckDirName) checked only
    reserved device names and trailing dot/space, and the
    writable probe only touches the nearest existing ancestor,
    so a program/data/backup dir whose segment contains a
    character Windows forbids in names (* ? " < > |) or a
    segment colon (alternate-data-stream syntax) sailed through
    preflight and failed mid-install from the OS -- after the
    running copy was stopped and the overlay clear had run --
    or, for a colon, could create a stream instead of the
    directory.  All three faces must reject the same illegal
    set in the same preflight, zero-change, with a clear
    message; legal [ ] / backtick names (127C) stay accepted.
    NSI checks the program dir itself; its data/backup dirs go
    through the PS1 preflight, ISS/PS1 check all three dirs.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百二十八批 C" in text, f"{face} 非法字符处未登记三面口径"
    # PS1: segment check inside Assert-DirNameUsable, which all
    # three dirs already pass through.
    ps1_fn = PS1[PS1.index("function Assert-DirNameUsable"):]
    ps1_fn = ps1_fn[:ps1_fn.index("\nfunction ")]
    assert "'[*?\"<>|:]" in ps1_fn or '"[*?\\"<>|:]"' in ps1_fn, (
        "PS1 Assert-DirNameUsable 未查非法字符集 * ? \" < > | :")
    for label in ("程序目录", "数据目录", "备份目录"):
        assert label in ps1_fn or label in PS1
    assert PS1.count("Assert-DirNameUsable $") >= 3, (
        "PS1 三目录未全过目录名预检")
    # ISS: DirNameIssue (program/data/backup callers) scans each
    # segment for the same set.
    iss_fn = ISS[ISS.index("function DirNameIssue"):]
    iss_fn = iss_fn[:iss_fn.index("\nfunction IsSameOrChildDir")]
    assert "'*?\"<>|:'" in iss_fn, (
        "ISS DirNameIssue 未查非法字符集 * ? \" < > | :")
    assert ISS.count("DirNameIssue(") >= 4, "ISS 三目录未全过 DirNameIssue"
    # NSI: JarvisCheckDirName compares each scanned char (scan
    # starts past the drive colon) against the same set.
    nsi_fn = NSI[NSI.index("Function JarvisCheckDirName"):]
    nsi_fn = nsi_fn[:nsi_fn.index("FunctionEnd")]
    for ch in ("*", "?", "<", ">", "|", ":"):
        assert f'== "{ch}"' in nsi_fn, f"NSI JarvisCheckDirName 未查 {ch}"
    assert "== '\"'" in nsi_fn, 'NSI JarvisCheckDirName 未查双引号'
    # Legal bracket/backtick names must not be rejected (127C).
    for bad in ("[", "]", "`"):
        assert f'== "{bad}"' not in nsi_fn, f"NSI 误拒合法字符 {bad}"


def test_duplicate_separator_dirs_rejected_all_faces() -> None:
    """129C: duplicate-separator (empty-segment) dirs rejected.

    The zip PS1 guards judge the GetFullPath-collapsed path, so
    a double-slash system-tree path collapses into the system
    tree and is rejected, and nesting/second-copy compare
    normalized.  The ISS dangerous-root/nesting checks
    (IsDangerousProgramDir, IsDangerousDedicatedDir,
    IsSameOrChildDir) and the NSI JarvisGuardInstDir /
    JarvisRejectDirUnder prefix checks judge the raw string,
    and DirNameIssue/JarvisCheckDirName skip empty segments,
    so a program dir under a double-slash Windows or
    JarvisData tree, a double-slash data dir in the system
    tree, and a data dir nested in the program dir behind a
    double slash all sail past the dangerous-root and nesting
    guards and install into the real tree (Win32 collapses
    empty segments when creating dirs); the raw double-slash
    registration then blocks cross-face upgrade at the PS1
    guard, and at uninstall a double-slash registration
    bypasses the ISS/NSI recursive-delete guards.  All three
    faces must reject an empty segment in the same preflight,
    zero-change; the UNC leading double slash stays accepted
    and no legitimate existing dir name contains an empty
    segment.  NSI checks the program dir itself (name check
    plus guard macro, which also covers uninstall); its
    data/backup dirs go through the PS1 preflight, ISS/PS1
    check all three dirs.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百二十九批 C" in text, f"{face} 连续反斜杠处未登记三面口径"
        assert "连续反斜杠" in text, f"{face} 未点名连续反斜杠拒绝"
    ps1_fn = PS1[PS1.index("function Assert-DirNameUsable"):]
    ps1_fn = ps1_fn[:ps1_fn.index("\nfunction ")]
    assert "Substring(2)" in ps1_fn, (
        "PS1 Assert-DirNameUsable 未查连续反斜杠（或误伤 UNC 首双斜杠）")
    assert PS1.count("Assert-DirNameUsable $") >= 3, (
        "PS1 三目录未全过目录名预检")
    iss_fn = ISS[ISS.index("function DirNameIssue"):]
    iss_fn = iss_fn[:iss_fn.index("\nfunction IsSameOrChildDir")]
    assert "Pos('\\\\', Copy(Dir, 3" in iss_fn, (
        "ISS DirNameIssue 未查连续反斜杠（或误伤 UNC 首双斜杠）")
    assert ISS.count("DirNameIssue(") >= 4, "ISS 三目录未全过 DirNameIssue"
    iss_danger = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    iss_danger = iss_danger[:iss_danger.index("\nfunction DriveKindHint")]
    assert iss_danger.count("Pos('\\\\', Copy(Full, 3") >= 2, (
        "ISS 数据/程序危险根判定未拒连续反斜杠，卸载删树护栏可绕")
    nsi_fn = NSI[NSI.index("Function JarvisCheckDirName"):]
    nsi_fn = nsi_fn[:nsi_fn.index("FunctionEnd")]
    assert "连续反斜杠" in nsi_fn, (
        "NSI JarvisCheckDirName 未拒空段（连续反斜杠）")
    nsi_guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    nsi_guard = nsi_guard[:nsi_guard.index("!macroend")]
    assert "连续反斜杠" in nsi_guard, (
        "NSI JarvisGuardInstDir 未拒连续反斜杠，卸载删树护栏可绕")



def test_forward_slash_dirs_rejected_all_faces() -> None:
    """130C: forward-slash separator dirs rejected on all faces.

    The zip PS1 guards judge the GetFullPath-normalized path,
    which rewrites '/' to '\\', so a mixed-separator system-tree
    path is rejected and nesting compares normalized.  The ISS
    dangerous-root/nesting checks (IsDangerousProgramDir,
    IsDangerousDedicatedDir, IsSameOrChildDir) and the NSI
    JarvisGuardInstDir / JarvisRejectDirUnder prefix checks
    judge the raw string and only treat '\\' as a segment
    boundary, and DirNameIssue/JarvisCheckDirName split only
    on '\\' with '/' absent from the illegal-char set, so a
    program dir at C:\\Windows/Jarvis or D:\\JarvisData/Jarvis,
    a data dir at C:\\Windows/JarvisData, and a data dir nested
    in the program dir as D:\\Jarvis/data all sail past the
    dangerous-root and nesting guards and install into the
    real tree (Win32 treats '/' as a separator when creating
    dirs); the raw mixed-separator registration then blocks
    cross-face upgrade at the PS1 normalized guard, and at
    uninstall a mixed-separator registration bypasses the
    ISS/NSI recursive-delete guards.  All three faces must
    reject '/' in the same preflight, zero-change; no
    legitimate dir name contains '/' (it is a separator, not
    a name character), so canonical existing registrations
    are unaffected.  NSI checks the program dir itself (name
    check plus guard macro, which also covers uninstall); its
    data/backup dirs go through the PS1 preflight, ISS/PS1
    check all three dirs.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十批 C" in text, f"{face} 正斜杠处未登记三面口径"
        assert "正斜杠" in text, f"{face} 未点名正斜杠拒绝"
    ps1_fn = PS1[PS1.index("function Assert-DirNameUsable"):]
    ps1_fn = ps1_fn[:ps1_fn.index("\nfunction ")]
    assert "-match '/'" in ps1_fn, (
        "PS1 Assert-DirNameUsable 未查正斜杠分隔符")
    assert PS1.count("Assert-DirNameUsable $") >= 3, (
        "PS1 三目录未全过目录名预检")
    iss_fn = ISS[ISS.index("function DirNameIssue"):]
    iss_fn = iss_fn[:iss_fn.index("\nfunction IsSameOrChildDir")]
    assert "Pos('/', Dir)" in iss_fn, (
        "ISS DirNameIssue 未查正斜杠分隔符")
    assert ISS.count("DirNameIssue(") >= 4, "ISS 三目录未全过 DirNameIssue"
    iss_danger = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    iss_danger = iss_danger[:iss_danger.index("\nfunction DriveKindHint")]
    assert iss_danger.count("Pos('/', Full)") >= 2, (
        "ISS 数据/程序危险根判定未拒正斜杠，卸载删树护栏可绕")
    nsi_fn = NSI[NSI.index("Function JarvisCheckDirName"):]
    nsi_fn = nsi_fn[:nsi_fn.index("FunctionEnd")]
    assert "正斜杠" in nsi_fn, (
        "NSI JarvisCheckDirName 未拒正斜杠分隔符")
    nsi_guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    nsi_guard = nsi_guard[:nsi_guard.index("!macroend")]
    assert "正斜杠" in nsi_guard, (
        "NSI JarvisGuardInstDir 未拒正斜杠，卸载删树护栏可绕")


def test_dot_segment_dirs_rejected_all_faces() -> None:
    """131C: '.' / '..' dot-segment dirs rejected on all faces.

    ISS DirNameIssue and NSI JarvisCheckDirName reject a dot
    segment via their trailing-dot segment check, but the zip
    PS1 Assert-DirNameUsable explicitly skips '.' and '..'
    segments, so -InstallDir D:\\Foo\\..\\Jarvis (and the same
    for -DataDir / -BackupRoot, which NSI also routes through
    the PS1 preflight) installs into the resolved tree while
    the raw dot-segment path is registered in the marker,
    registry and HKCU Environment; a later ISS/NSI cross-face
    upgrade then dies at the name preflight with no supported
    upgrade path.  At uninstall a dot-segment registration
    also bypasses the ISS IsDangerousProgramDir /
    IsDangerousDedicatedDir and NSI JarvisGuardInstDir raw
    prefix delete guards, since the resolved tree can be a
    system or user root the raw string never prefix-matches.
    All three faces must reject dot segments in the same
    preflight, zero-change; no legitimate dir name is exactly
    '.' or '..', so canonical existing registrations are
    unaffected.  NSI checks the program dir itself (name
    check plus guard macro, which also covers uninstall);
    its data/backup dirs go through the PS1 preflight,
    ISS/PS1 check all three dirs.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十一批 C" in text, f"{face} 点段处未登记三面口径"
        assert "点段" in text, f"{face} 未点名点段拒绝"
    ps1_fn = PS1[PS1.index("function Assert-DirNameUsable"):]
    ps1_fn = ps1_fn[:ps1_fn.index("\nfunction ")]
    assert '$segment -eq "." -or $segment -eq ".."' in ps1_fn, (
        "PS1 Assert-DirNameUsable 未显式查 . / .. 点段")
    assert "点段" in ps1_fn, "PS1 点段拒绝未点名"
    assert 'if (-not $segment -or $segment -eq "."' not in ps1_fn, (
        "PS1 仍跳过 . / .. 点段放行")
    assert PS1.count("Assert-DirNameUsable $") >= 3, (
        "PS1 三目录未全过目录名预检")
    iss_fn = ISS[ISS.index("function DirNameIssue"):]
    iss_fn = iss_fn[:iss_fn.index("\nfunction IsSameOrChildDir")]
    assert "(Part = '.') or (Part = '..')" in iss_fn, (
        "ISS DirNameIssue 未显式查 . / .. 点段")
    assert ISS.count("DirNameIssue(") >= 4, "ISS 三目录未全过 DirNameIssue"
    iss_danger = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    iss_danger = iss_danger[:iss_danger.index("\nfunction DriveKindHint")]
    assert iss_danger.count("HasDotSegment(Full)") >= 2, (
        "ISS 数据/程序危险根判定未拒点段，卸载删树护栏可绕")
    nsi_fn = NSI[NSI.index("Function JarvisCheckDirName"):]
    nsi_fn = nsi_fn[:nsi_fn.index("FunctionEnd")]
    assert '$R5 == "."' in nsi_fn, (
        "NSI JarvisCheckDirName 未显式查 . 点段")
    assert '$R5 == ".."' in nsi_fn, (
        "NSI JarvisCheckDirName 未显式查 .. 点段")
    nsi_guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    nsi_guard = nsi_guard[:nsi_guard.index("!macroend")]
    assert "点段" in nsi_guard, (
        "NSI JarvisGuardInstDir 未拒点段，卸载删树护栏可绕")


def test_reserved_device_names_complete_all_faces() -> None:
    """132C: CONIN$/CONOUT$ + superscript COM/LPT reserved names.

    The three faces' dir-name preflight reserved-name lists
    (ISS DirNameIssue, PS1 Assert-DirNameUsable, NSI
    JarvisCheckDirName) stop at CON/PRN/AUX/NUL + COM1-9 /
    LPT1-9, but Windows also reserves the console device
    names CONIN$ / CONOUT$ (RtlIsDosDeviceName_U) and the
    superscript-digit forms COM\\u00b9/COM\\u00b2/COM\\u00b3 /
    LPT\\u00b9/LPT\\u00b2/LPT\\u00b3 (Microsoft naming rules read
    the superscript digits as numbers), with or without an
    extension.  A program/data/backup dir with such a segment
    (D:\\CONOUT$\\Jarvis, D:\\Jarvis\\COM\\u00b9, the same for
    -DataDir / -BackupRoot, which NSI routes through the PS1
    preflight) sails through preflight -- the writable probe
    only touches the nearest existing ancestor -- and fails
    mid-install from the OS after the running copy was
    stopped and the overlay clear had run, instead of a
    clear zero-change preflight rejection.  All three faces
    must reject the same complete reserved set in the same
    preflight; COM0/LPT0 stay accepted (creatable via Win32,
    only OneDrive/SharePoint block them), so no legitimate
    existing dir is rejected.  NSI checks the program dir
    itself; its data/backup dirs go through the PS1
    preflight, ISS/PS1 check all three dirs.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十二批 C" in text, f"{face} 保留设备名处未登记三面口径"
        assert "CONIN" in text, f"{face} 未点名 CONIN$ 保留设备名"
        assert "CONOUT" in text, f"{face} 未点名 CONOUT$ 保留设备名"
    # PS1: complete set in the reserved array Assert-DirNameUsable
    # checks every segment stem against (all three dirs).
    ps1_fn = PS1[PS1.index("function Assert-DirNameUsable"):]
    ps1_fn = ps1_fn[:ps1_fn.index("\nfunction ")]
    for name in ("CONIN$", "CONOUT$",
                 "COM\u00b9", "COM\u00b2", "COM\u00b3",
                 "LPT\u00b9", "LPT\u00b2", "LPT\u00b3"):
        assert name in ps1_fn, f"PS1 保留名集缺 {name}"
    assert PS1.count("Assert-DirNameUsable $") >= 3, (
        "PS1 三目录未全过目录名预检")
    # ISS: DirNameIssue compares the stem against the same set;
    # superscript digits via Chr() so the script encoding
    # cannot mangle the literals.
    iss_fn = ISS[ISS.index("function DirNameIssue"):]
    iss_fn = iss_fn[:iss_fn.index("\nfunction IsSameOrChildDir")]
    assert "'CONIN$'" in iss_fn, "ISS DirNameIssue 未查 CONIN$"
    assert "'CONOUT$'" in iss_fn, "ISS DirNameIssue 未查 CONOUT$"
    for code in ("Chr(185)", "Chr(178)", "Chr(179)"):
        assert iss_fn.count(code) >= 2, (
            f"ISS DirNameIssue 上标保留名缺 {code}（COM/LPT 两组）")
    assert ISS.count("DirNameIssue(") >= 4, "ISS 三目录未全过 DirNameIssue"
    # NSI: JarvisCheckDirName stem comparisons; a literal $ in
    # NSIS strings is written $$.
    nsi_fn = NSI[NSI.index("Function JarvisCheckDirName"):]
    nsi_fn = nsi_fn[:nsi_fn.index("FunctionEnd")]
    assert '$R3 == "CONIN$$"' in nsi_fn, "NSI JarvisCheckDirName 未查 CONIN$"
    assert '$R3 == "CONOUT$$"' in nsi_fn, "NSI JarvisCheckDirName 未查 CONOUT$"
    for name in ("COM\u00b9", "COM\u00b2", "COM\u00b3",
                 "LPT\u00b9", "LPT\u00b2", "LPT\u00b3"):
        assert f'$R3 == "{name}"' in nsi_fn, (
            f"NSI JarvisCheckDirName 未查 {name}")
    # COM0/LPT0 are creatable Win32 names; rejecting them
    # would break legitimate existing dirs.
    for name in ("COM0", "LPT0"):
        assert f'"{name}"' not in ps1_fn, f"PS1 误拒可建目录名 {name}"
        assert f"'{name}'" not in iss_fn, f"ISS 误拒可建目录名 {name}"
        assert f'$R3 == "{name}"' not in nsi_fn, f"NSI 误拒可建目录名 {name}"


def test_unc_share_root_dedicated_dirs_rejected_all_faces() -> None:
    """133C: UNC share root itself rejected as data/backup dir.

    124C rejects the drive root (D:\\) as a data/backup dir and
    126C deliberately keeps UNC subdirs allowed (warned network
    data), but the UNC share root itself -- \\\\nas\\share, the
    exact analogue of a drive root -- passes every face: ISS
    IsDangerousDedicatedDir only checks length > 3 and a
    non-empty ExtractFileDrive (which returns \\\\nas\\share),
    PS1 Assert-SafeDedicatedDir accepts any ^\\\\\\\\ path longer
    than 3 (NSI /DATA= shares that preflight), so
    /DATA=\\\\nas\\share with an explicit backup root elsewhere
    installs with the account DB, keys and skeleton dirs
    scattered over the whole shared folder.  Worse, uninstall
    then offers that same share root for recursive deletion
    (ISS DelTree candidate passes IsDangerousDedicatedDir, NSI
    un.JarvisOfferDeleteData exact-root set has no UNC entry):
    two confirmations delete every unrelated file on the
    share, not just Jarvis data.  A dedicated data/backup dir
    must sit at least one segment below the share root
    (\\\\nas\\share\\JarvisData stays allowed); the share root
    and bare \\\\nas are rejected zero-change at preflight on
    all faces, and never offered for deletion at uninstall.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十三批 C" in text, f"{face} UNC 共享根处未登记三面口径"
    # ISS: share-root helper wired into the dedicated-dir
    # predicate shared by wizard data page, PrepareToInstall
    # data+backup and the uninstall deletion candidate skip.
    helper = ISS[ISS.index("function IsUncShareRoot"):]
    helper = helper[:helper.index("function IsDangerousDedicatedDir")]
    assert "Copy(Full, 1, 2) <> '\\\\'" in helper, (
        "ISS IsUncShareRoot 未认 UNC 前缀")
    assert "<= 3" in helper, (
        "ISS IsUncShareRoot 未以段数判共享根（\\\\nas 与 \\\\nas\\share）")
    pred = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    pred = pred[:pred.index("function IsDangerousProgramDir")]
    assert "IsUncShareRoot(Full)" in pred, (
        "ISS 数据/备份 UNC 共享根未拒绝，卸载 DelTree 整共享")
    # PS1: Assert-SafeDedicatedDir (data+backup, NSI /DATA=
    # and /BACKUPS= share it via -PreflightOnly) rejects a UNC
    # path with no segment below the share, while a subdir
    # below the share still passes the pattern.
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert r"'^\\\\[^\\]+(\\[^\\]+)?$'" in dedicated, (
        "PS1 数据/备份 UNC 共享根未拒绝，账号库散落整个共享")
    pattern = re.compile(r"^\\\\[^\\]+(\\[^\\]+)?$")
    assert pattern.match("\\\\nas")
    assert pattern.match("\\\\nas\\share")
    assert not pattern.match("\\\\nas\\share\\JarvisData")
    assert not pattern.match("D:\\JarvisData")
    # NSI: install side routes /DATA= /BACKUPS= through the
    # PS1 preflight above; uninstall offer-delete must skip a
    # share-root candidate itself (95C exact set is local
    # roots only), counting separators like ISS.
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "第一百三十三批 C" in offer, "NSI 卸载删数据未登记 UNC 共享根口径"
    assert '$R5 == "\\"' in offer, (
        "NSI 卸载双斜杠共享根绕计数护栏，整共享被删")
    assert '${If} $R2 <= 3' in offer, (
        "NSI 卸载把 UNC 共享根摆到 RMDir /r 确认前，整共享被删")
    assert offer.index("$R2 <= 3") < offer.index('RMDir /r "$JarvisDataDir"'), (
        "NSI UNC 共享根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，UNC 共享根数据目录被绕过")


def test_unc_admin_share_dedicated_dirs_rejected_all_faces() -> None:
    """134C: UNC administrative share rejected as data/backup dir.

    133C rejects the UNC share root itself and 124C rejects
    local system/user roots, but an administrative share is a
    whole-drive alias that reopens both: with the host being
    this machine (localhost / computer name / own IP),
    \\\\localhost\\C$\\Windows\\JarvisData is the local system
    tree, \\\\localhost\\C$\\Users\\<user> is the user root and
    \\\\localhost\\D$\\Jarvis\\data nests inside the program dir
    -- none of the string guards (system-tree prefix, exact
    roots, program/data nesting) recognise the alias, so all
    faces install the account DB and keys there and uninstall
    offers that tree for recursive deletion.  ADMIN$ is the
    same alias for the Windows directory itself.  A drive$ /
    ADMIN$ share is never a dedicated data share on any host
    (it exposes the whole drive / system root and needs admin
    credentials), so data/backup dirs under one are rejected
    zero-change at preflight on all faces and never offered
    for deletion at uninstall; a dedicated share subdir
    (\\\\nas\\share\\JarvisData, 126C/133C) stays allowed, and
    the program dir already rejects every UNC path.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十四批 C" in text, f"{face} UNC 管理共享处未登记三面口径"
    # ISS: admin-share helper wired into the dedicated-dir
    # predicate shared by wizard data page, PrepareToInstall
    # data+backup and the uninstall deletion candidate skip.
    helper = ISS[ISS.index("function IsUncAdminShare"):]
    helper = helper[:helper.index("function IsDangerousDedicatedDir")]
    assert "'ADMIN$'" in helper, "ISS IsUncAdminShare 未查 ADMIN$ 系统根别名"
    assert "ABCDEFGHIJKLMNOPQRSTUVWXYZ" in helper, (
        "ISS IsUncAdminShare 未查盘符$ 整盘别名")
    pred = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    pred = pred[:pred.index("function IsDangerousProgramDir")]
    assert "IsUncAdminShare(Full)" in pred, (
        "ISS 数据/备份 UNC 管理共享未拒绝，系统树别名被装成数据目录")
    # PS1: Assert-SafeDedicatedDir (data+backup, NSI /DATA=
    # and /BACKUPS= share it via -PreflightOnly) rejects a
    # drive$ / ADMIN$ share segment, while a dedicated share
    # subdir and a local path still pass the pattern.
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert r"'^\\\\[^\\]+\\([A-Za-z]\$|ADMIN\$)(\\|$)'" in dedicated, (
        "PS1 数据/备份 UNC 管理共享未拒绝，账号库落进系统树别名")
    pattern = re.compile(r"^\\\\[^\\]+\\([A-Za-z]\$|ADMIN\$)(\\|$)",
                         re.IGNORECASE)
    assert pattern.match("\\\\localhost\\C$\\Windows\\JarvisData")
    assert pattern.match("\\\\localhost\\D$\\Jarvis\\data")
    assert pattern.match("\\\\nas\\ADMIN$\\JarvisData")
    assert pattern.match("\\\\nas\\c$")
    assert not pattern.match("\\\\nas\\share\\JarvisData")
    assert not pattern.match("\\\\nas\\share$\\JarvisData")
    assert not pattern.match("D:\\JarvisData")
    # NSI: install side routes /DATA= /BACKUPS= through the
    # PS1 preflight above; uninstall offer-delete must skip
    # an admin-share candidate itself before the recursive
    # delete, extracting the share segment like ISS.
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "第一百三十四批 C" in offer, "NSI 卸载删数据未登记 UNC 管理共享口径"
    assert '"ADMIN$$"' in offer, "NSI 卸载未查 ADMIN$ 系统根别名"
    assert "ABCDEFGHIJKLMNOPQRSTUVWXYZ" in offer, (
        "NSI 卸载未查盘符$ 整盘别名，系统树别名被递归删")
    assert offer.index("ADMIN$$") < offer.index('RMDir /r "$JarvisDataDir"'), (
        "NSI UNC 管理共享护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，UNC 管理共享数据目录被绕过")


def test_device_namespace_dedicated_dirs_rejected_all_faces() -> None:
    """135C: device-namespace alias rejected as data/backup dir.

    133C/134C reject the UNC share root and admin shares, but
    the Win32 device-namespace prefixes are the same alias in
    another spelling: \\\\?\\C:\\Users\\<user>,
    \\\\?\\UNC\\localhost\\C$\\Windows\\JarvisData and
    \\\\.\\UNC\\localhost\\D$\\Jarvis\\data all resolve to the
    local user/system/program trees, yet no string guard
    recognises them -- ISS IsDangerousDedicatedDir sees a
    non-empty ExtractFileDrive, a share segment of '?' / '.'
    (never ADMIN$ / drive$) and no system-tree prefix or
    exact-root match; NSI un.JarvisOfferDeleteData counts
    more than 3 separators and extracts the same non-admin
    share segment.  Install faces reject these only as a
    side effect of the name check ('?' is an illegal segment
    character, '.' a dot segment), but the dedicated-dir
    predicate itself -- the one the uninstall deletion
    candidate relies on -- does not: a registered/marker
    data dir spelled with a device prefix is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of the
    aliased tree.  A device-namespace prefix is never a
    dedicated data/backup dir (\\\\?\\Volume{...} included),
    so it is rejected explicitly zero-change at preflight
    on all faces and never offered for deletion at
    uninstall; ordinary drive and dedicated-share subdirs
    stay allowed, and the program dir already rejects every
    \\\\ path.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十五批 C" in text, f"{face} 设备命名空间处未登记三面口径"
    # ISS: device-namespace helper wired into the dedicated-dir
    # predicate shared by wizard data page, PrepareToInstall
    # data+backup and the uninstall deletion candidate skip.
    helper = ISS[ISS.index("function IsDeviceNamespaceDir"):]
    helper = helper[:helper.index("function IsDangerousDedicatedDir")]
    assert "'\\\\?\\'" in helper, "ISS IsDeviceNamespaceDir 未查 \\\\?\\ 前缀"
    assert "'\\\\.\\'" in helper, "ISS IsDeviceNamespaceDir 未查 \\\\.\\ 前缀"
    pred = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    pred = pred[:pred.index("function IsDangerousProgramDir")]
    assert "IsDeviceNamespaceDir(Full)" in pred, (
        "ISS 数据/备份设备命名空间别名未拒绝，卸载 DelTree 系统/用户树")
    # PS1: Assert-SafeDedicatedDir (data+backup, NSI /DATA=
    # and /BACKUPS= share it via -PreflightOnly) rejects a
    # device-namespace prefix explicitly, while ordinary
    # drive / dedicated-share paths still pass the pattern.
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert r"'^\\\\[?.]\\'" in dedicated, (
        "PS1 数据/备份设备命名空间别名未拒绝，账号库落进系统树别名")
    pattern = re.compile(r"^\\\\[?.]\\")
    assert pattern.match("\\\\?\\C:\\Users\\user")
    assert pattern.match("\\\\?\\UNC\\localhost\\C$\\Windows\\JarvisData")
    assert pattern.match("\\\\.\\UNC\\localhost\\D$\\Jarvis\\data")
    assert pattern.match("\\\\?\\Volume{12345678-1234-1234-1234-1234567890ab}\\JarvisData")
    assert not pattern.match("\\\\nas\\share\\JarvisData")
    assert not pattern.match("D:\\JarvisData")
    # NSI: install side routes /DATA= /BACKUPS= through the
    # PS1 preflight above; uninstall offer-delete must skip
    # a device-namespace candidate itself before the
    # recursive delete.
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "第一百三十五批 C" in offer, "NSI 卸载删数据未登记设备命名空间口径"
    assert '"\\\\?\\"' in offer, "NSI 卸载未查 \\\\?\\ 设备命名空间别名"
    assert '"\\\\.\\"' in offer, "NSI 卸载未查 \\\\.\\ 设备命名空间别名"
    assert offer.index('"\\\\?\\"') < offer.index('RMDir /r "$JarvisDataDir"'), (
        "NSI 设备命名空间护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，设备命名空间数据目录被绕过")


def test_trailing_dot_or_space_segment_dirs_rejected_all_faces() -> None:
    """136C: trailing-dot / trailing-space segment alias rejected.

    129C/130C/131C wired the empty-segment, forward-slash and
    dot-segment spellings into the ISS dangerous-root predicates
    and the NSI delete guards, but a segment ending in a dot or
    a space -- which Win32 normalisation silently strips, so
    C:\\Users\\<user>. and C:\\Windows<space> are the user root
    and the Windows tree in another spelling -- is rejected at
    install only as a side effect of the name preflight.  The
    predicates the uninstall deletion candidate relies on do
    not recognise it: ISS IsDangerousDedicatedDir sees no
    system-tree prefix and no exact-root match, NSI
    un.JarvisOfferDeleteData's exact set never matches, and
    JarvisGuardInstDir likewise lets a trailing-dot program
    dir past the recursive-delete guard.  A registered/marker
    data dir spelled that way is offered for recursive
    deletion (ISS DelTree / NSI RMDir /r) of the whole
    aliased user/system tree.  Reject the spelling explicitly
    zero-change on all faces and never offer it for deletion;
    legitimate names with an interior dot or space (My.Data,
    Jarvis Data) and dedicated-share subdirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十六批 C" in text, f"{face} 尾点尾空格段处未登记三面口径"
    # ISS: helper wired into both dangerous-root predicates
    # (data/backup dedicated + program), shared by the wizard,
    # PrepareToInstall and the uninstall deletion candidate.
    helper = ISS[ISS.index("function HasTrailingDotOrSpaceSegment"):]
    helper = helper[:helper.index("function DirNameIssue")]
    assert "Pos('.\\', Dir)" in helper, "ISS 未查尾点段"
    assert "Pos(' \\', Dir)" in helper, "ISS 未查尾空格段"
    danger = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    danger = danger[:danger.index("function DriveKindHint")]
    assert danger.count("HasTrailingDotOrSpaceSegment(Full)") >= 2, (
        "ISS 数据/程序危险根判定未拒尾点尾空格段，卸载删树护栏可绕")
    # PS1: Assert-SafeDedicatedDir (data+backup, NSI /DATA=
    # and /BACKUPS= share it via -PreflightOnly) rejects the
    # raw spelling explicitly, while interior dot/space names
    # and dedicated-share subdirs still pass the pattern.
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert r"'[. ]\\|[. ]$'" in dedicated, (
        "PS1 数据/备份尾点尾空格段别名未拒绝，账号库落进系统树别名")
    assert "尾点" in dedicated, "PS1 尾点尾空格拒绝未点名"
    pattern = re.compile(r"[. ]\\|[. ]$")
    assert pattern.search("C:\\Users\\user.")
    assert pattern.search("C:\\Windows ")
    assert pattern.search("C:\\Windows.\\JarvisData")
    assert pattern.search("C:\\Users\\user \\JarvisData")
    assert pattern.search("\\\\nas\\share.\\JarvisData")
    assert not pattern.search("D:\\JarvisData")
    assert not pattern.search("D:\\My.Data\\Jarvis Data")
    assert not pattern.search("\\\\nas\\share\\JarvisData")
    assert not pattern.search("C:\\Users\\user\\Desktop\\JarvisData")
    # NSI: install side routes /DATA= /BACKUPS= through the
    # PS1 preflight above; the program-dir guard and the
    # uninstall offer-delete must reject the spelling
    # themselves before any recursive delete.
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "第一百三十六批 C" in guard, "NSI JarvisGuardInstDir 未登记尾点尾空格口径"
    assert '".\\"' in guard, "NSI 程序目录护栏未查尾点段"
    assert '" \\"' in guard, "NSI 程序目录护栏未查尾空格段"
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "第一百三十六批 C" in offer, "NSI 卸载删数据未登记尾点尾空格口径"
    assert '".\\"' in offer, "NSI 卸载未查尾点段别名"
    assert '" \\"' in offer, "NSI 卸载未查尾空格段别名"
    assert offer.index('".\\"') < offer.index('RMDir /r "$JarvisDataDir"'), (
        "NSI 尾点尾空格护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，尾点尾空格数据目录被绕过")



def test_short_name_alias_segment_dirs_rejected_all_faces() -> None:
    """137C: 8.3 short-name alias segment rejected on all faces.

    129C-136C wired the empty-segment, forward-slash, dot-segment,
    share-root, admin-share, device-namespace and trailing-dot /
    trailing-space spellings into the guards, but the NTFS 8.3
    short name is the same alias in another spelling and no face
    mentions it: PROGRA~1 is Program Files itself, a profile
    short name is the user root, DOCUME~1 is Documents.  The raw
    string prefix / exact-root predicates recognise none of them,
    so a program dir of C:\\PROGRA~1 or a data/backup dir spelled
    as the profile short name installs into the shared root
    (InstallDelete clears its subdirs), a data dir nested under
    the program tree's short name bypasses the nesting guard,
    and a registered/marker dir spelled that way is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of the whole
    aliased tree, JarvisGuardInstDir likewise.  Reject the 8.3
    alias shape (1-6 chars + ~ + digits, stem at most 8, optional
    extension at most 3) zero-change on all faces and never offer
    it for deletion; a longer stem containing ~digit
    (MyBackup~1), ~ not followed by digits, a long extension,
    interior dot/space names and dedicated-share subdirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十七批 C" in text, f"{face} 8.3短名别名段处未登记三面口径"
    # ISS: helper wired into both dangerous-root predicates
    # (data/backup dedicated + program, shared by the wizard,
    # PrepareToInstall and the uninstall deletion candidate)
    # and named in the install name preflight.
    helper = ISS[ISS.index("路径是否含 8.3 短名别名段"):]
    helper = helper[:helper.index("function DirNameIssue")]
    assert "'~'" in helper, "ISS 未查 8.3 短名波浪号段"
    assert "短名" in helper, "ISS 8.3 短名判定未登记口径"
    danger = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    danger = danger[:danger.index("function DriveKindHint")]
    assert danger.count("HasShortNameSegment(Full)") >= 2, (
        "ISS 数据/程序危险根判定未拒 8.3 短名别名段，卸载删树护栏可绕")
    issue = ISS[ISS.index("function DirNameIssue"):]
    issue = issue[:issue.index("function IsSameOrChildDir")]
    assert "HasShortNameSegment(Dir)" in issue, (
        "ISS 名字预检未点名拒绝 8.3 短名别名段")
    assert "短名" in issue, "ISS 8.3 短名拒绝未点名"
    # PS1: one helper, shared by the name preflight (program /
    # data / backup) and the dedicated-dir assert (data+backup,
    # NSI /DATA= and /BACKUPS= share it via -PreflightOnly).
    ps_helper = PS1[PS1.index("8.3 短名别名段判定（第一百三十七批"):]
    ps_helper = ps_helper[:ps_helper.index("function Assert-DirNameUsable")]
    assert r"'^[^. ~]{1,6}~[0-9]+(\.[^. ]{1,3})?$'" in ps_helper, (
        "PS1 8.3 短名别名段判定形状不对")
    assert "短名" in ps_helper, "PS1 8.3 短名判定未登记口径"
    usable = PS1[PS1.index("function Assert-DirNameUsable"):]
    usable = usable[:usable.index("function Assert-SafeDataDir")]
    assert "Test-HasShortNameSegment $Path" in usable, (
        "PS1 名字预检未拒绝 8.3 短名别名段")
    assert "短名" in usable, "PS1 8.3 短名拒绝未点名"
    dedicated = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated = dedicated[:dedicated.index("function Assert-FreeSpaceMB")]
    assert "Test-HasShortNameSegment $Path" in dedicated, (
        "PS1 数据/备份专用目录判定未拒绝 8.3 短名别名段，账号库落进别名根")
    assert "短名" in dedicated, "PS1 数据/备份 8.3 短名拒绝未点名"
    # The shared shape: alias-shaped segments match, legitimate
    # stock names do not.
    seg = re.compile(r"^[^. ~]{1,6}~[0-9]+(\.[^. ]{1,3})?$")

    def has_short(path: str) -> bool:
        for part in path.split("\\"):
            if not part:
                continue
            stem = part.split(".")[0]
            if len(stem) <= 8 and seg.match(part):
                return True
        return False

    assert has_short("C:\\PROGRA~1")
    assert has_short("C:\\PROGRA~1\\Jarvis")
    assert has_short("C:\\Users\\HUGHES~1")
    assert has_short("C:\\Users\\HUGHES~1\\DOCUME~1")
    assert has_short("D:\\JARVIS~1\\data")
    assert has_short("D:\\ABCDE~12\\JarvisData")
    assert has_short("\\\\nas\\share\\JARVIS~1")
    assert not has_short("D:\\Jarvis")
    assert not has_short("D:\\JarvisData")
    assert not has_short("D:\\MyBackup~1\\JarvisData")
    assert not has_short("D:\\Jarvis~Data")
    assert not has_short("D:\\~1\\JarvisData")
    assert not has_short("D:\\Backup~1.longext\\JarvisData")
    assert not has_short("D:\\My.Data\\Jarvis Data")
    assert not has_short("\\\\nas\\share\\JarvisData")
    assert not has_short("C:\\Users\\user\\Desktop\\JarvisData")
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the program-dir guard, the name preflight
    # and the uninstall offer-delete must reject the spelling
    # themselves before any recursive delete.
    scan = NSI[NSI.index("8.3 短名别名段扫描（第一百三十七批"):]
    scan = scan[:scan.index("!macroend")]
    assert "第一百三十七批 C" in scan, "NSI 8.3 短名扫描宏未登记三面口径"
    assert '"~"' in scan, "NSI 8.3 短名扫描未查波浪号段"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectShortNameSegment $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒 8.3 短名别名段，卸载删树护栏可绕")
    check = NSI[NSI.index("Function JarvisCheckDirName"):]
    check = check[:check.index("FunctionEnd")]
    assert "JarvisRejectShortNameSegment $INSTDIR" in check, (
        "NSI 名字预检未点名拒绝 8.3 短名别名段")
    assert "短名" in check, "NSI 8.3 短名拒绝未点名"
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectShortNameSegment $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒 8.3 短名别名段")
    assert offer.index(
        "JarvisRejectShortNameSegment $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 8.3 短名护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，8.3 短名数据目录被绕过")


def test_shared_system_roots_rejected_all_faces() -> None:
    """138C: shared system roots rejected as program/data/backup.

    124C/125C wired the drive root, Windows tree and exact user
    roots (profile/Documents/Desktop/LOCALAPPDATA/APPDATA/TEMP)
    into every face, but the shared system roots themselves --
    %ProgramData%, the profiles root (parent of %USERPROFILE%,
    usually C:\\\\Users) and %PUBLIC% (C:\\\\Users\\\\Public) -- are
    in no exact set on any face.  A program, data or backup dir
    chosen as one of those roots installs into the shared root
    (account DB and keys readable by every local user under
    ProgramData/Public), InstallDelete clears its subdirs, and
    a registered/marker dir pointing at the root is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of the whole
    shared tree.  Reject the three roots exactly, zero-change,
    on all faces and never offer them for deletion; dedicated
    subdirs (ProgramData\\\\Jarvis, Public\\\\JarvisData,
    Desktop\\\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十八批 C" in text, f"{face} 共享系统根处未登记三面口径"
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the three exact
    # shared roots.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'{commonappdata}'", "'{%PUBLIC}'",
                       "ExtractFileDir(ExpandConstant("
                       "'{%USERPROFILE}'))"):
            assert needle in pred, (
                f"ISS {label}危险根集缺共享系统根 {needle}，"
                "卸载删树护栏可绕")
        assert "共享" in pred, f"ISS {label}共享系统根未登记口径"
    # The shared exact set: the roots match, dedicated subdirs
    # and ordinary dirs do not.
    shared = {"c:\\programdata", "c:\\users", "c:\\users\\public"}

    def is_shared_root(path: str) -> bool:
        return path.rstrip("\\").lower() in shared

    assert is_shared_root("C:\\ProgramData")
    assert is_shared_root("c:\\users")
    assert is_shared_root("C:\\Users\\Public\\")
    assert not is_shared_root("C:\\ProgramData\\Jarvis")
    assert not is_shared_root("C:\\Users\\Public\\JarvisData")
    assert not is_shared_root("C:\\Users\\user\\Desktop\\JarvisData")
    assert not is_shared_root("D:\\JarvisData")
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same three exact roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ("$env:ProgramData", "$env:PUBLIC",
                       "Split-Path -LiteralPath $env:USERPROFILE -Parent"):
            assert needle in pred, (
                f"PS1 {label}危险根集缺共享系统根 {needle}，"
                "账号库落进共享根")
        assert "共享" in pred, f"PS1 {label}共享系统根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the program-dir guard (install + uninstall
    # recursive delete) and the uninstall offer-delete must
    # reject the roots themselves before any recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百三十八批 C" in macro, "NSI 共享系统根宏未登记三面口径"
    for needle in ('ReadEnvStr', '"ProgramData"', '"PUBLIC"',
                   "$PROFILE"):
        assert needle in macro, f"NSI 共享系统根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒共享系统根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒共享系统根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 共享系统根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，共享系统根数据目录被绕过")


def test_legacy_profile_alias_roots_rejected_all_faces() -> None:
    """139C: legacy profile alias roots rejected as program/data/backup.

    138C rejected the shared roots themselves (ProgramData, the
    profiles root, Public) and 124C/125C the exact user roots
    (profile/Documents/Desktop/LOCALAPPDATA/APPDATA/TEMP), but the
    Windows compatibility junction aliases of those same roots are
    in no exact set on any face: <system drive>\\Documents and
    Settings is the profiles root, Documents and Settings\\<leaf>
    is %USERPROFILE% itself, <profiles root>\\Default is the
    template profile (an account DB and keys written there are
    inherited by every newly created user) with Default User its
    junction alias, and %USERPROFILE%\\Application Data /
    Local Settings (+ its Application Data) / My Documents are
    APPDATA / LOCALAPPDATA / Documents.  Chosen as program, data
    or backup dir they install into the aliased shared/user tree,
    and a registered/marker dir pointing at an alias root is
    offered for recursive deletion (ISS DelTree / NSI RMDir /r)
    of the whole tree.  Reject the alias roots exactly,
    zero-change, on all faces and never offer them for deletion;
    dedicated subdirs (Application Data\\JarvisData,
    Documents and Settings\\<leaf>\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百三十九批 C" in text, f"{face} 旧式别名根处未登记三面口径"
    # The alias exact set (profile C:\\Users\\user): alias roots
    # match, dedicated subdirs and ordinary dirs do not.
    aliases = {
        "c:\\documents and settings",
        "c:\\documents and settings\\user",
        "c:\\users\\default",
        "c:\\users\\default user",
        "c:\\users\\user\\application data",
        "c:\\users\\user\\local settings",
        "c:\\users\\user\\local settings\\application data",
        "c:\\users\\user\\my documents",
    }

    def is_alias_root(path: str) -> bool:
        return path.rstrip("\\").lower() in aliases

    assert is_alias_root("C:\\Documents and Settings")
    assert is_alias_root("c:\\documents and settings\\user\\")
    assert is_alias_root("C:\\Users\\Default")
    assert is_alias_root("C:\\Users\\Default User")
    assert is_alias_root("C:\\Users\\user\\Application Data")
    assert is_alias_root("C:\\Users\\user\\Local Settings")
    assert is_alias_root(
        "C:\\Users\\user\\Local Settings\\Application Data")
    assert is_alias_root("C:\\Users\\user\\My Documents")
    assert not is_alias_root(
        "C:\\Users\\user\\Application Data\\JarvisData")
    assert not is_alias_root(
        "C:\\Documents and Settings\\user\\JarvisData")
    assert not is_alias_root("C:\\Users\\user\\Documents\\JarvisData")
    assert not is_alias_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the alias roots,
    # derived from %USERPROFILE%, its parent and the system drive.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'\\Documents and Settings'",
                       "ExtractFileName(ExpandConstant("
                       "'{%USERPROFILE}'))",
                       "'\\Default'", "'\\Default User'",
                       "'\\Application Data'", "'\\Local Settings'",
                       "'\\Local Settings\\Application Data'",
                       "'\\My Documents'"):
            assert needle in pred, (
                f"ISS {label}危险根集缺旧式别名根 {needle}，"
                "卸载删树护栏可绕")
        assert "别名" in pred, f"ISS {label}旧式别名根未登记口径"
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same alias roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ('"Documents and Settings"', '"Default"',
                       '"Default User"', '"Application Data"',
                       '"Local Settings"', '"My Documents"'):
            assert needle in pred, (
                f"PS1 {label}危险根集缺旧式别名根 {needle}，"
                "账号库落进别名根")
        assert "别名" in pred, f"PS1 {label}旧式别名根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the shared-root exact macro (program-dir
    # guard for install + uninstall recursive delete, and the
    # uninstall offer-delete) gains the alias roots before any
    # recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百三十九批 C" in macro, "NSI 旧式别名根宏未登记三面口径"
    for needle in ("Documents and Settings", "Default User",
                   "Application Data", "Local Settings",
                   "My Documents"):
        assert needle in macro, f"NSI 旧式别名根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒旧式别名根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒旧式别名根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 旧式别名根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，旧式别名根数据目录被绕过")


def test_user_content_folder_roots_rejected_all_faces() -> None:
    """140C: user content folder roots rejected as program/data/backup.

    124C/125C rejected the exact user roots (profile/Documents/
    Desktop/LOCALAPPDATA/APPDATA/TEMP), 138C the shared roots and
    139C the legacy junction aliases, but the other Windows known
    user-content folders %USERPROFILE%\\Downloads, Pictures, Music
    and Videos are in no exact set on any face.  Chosen as program,
    data or backup dir they scatter program files / the account DB
    and keys through the whole downloads/media tree, and a
    registered/marker dir pointing at a content root is offered
    for recursive deletion (ISS DelTree / NSI RMDir /r) of every
    download and media file in it.  Reject the content roots
    exactly, zero-change, on all faces and never offer them for
    deletion; dedicated subdirs (Downloads\\JarvisData,
    Pictures\\Jarvis) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十批 C" in text, f"{face} 内容根处未登记三面口径"
    # The content-root exact set (profile C:\\Users\\user): roots
    # match, dedicated subdirs and ordinary dirs do not.
    roots = {
        "c:\\users\\user\\downloads",
        "c:\\users\\user\\pictures",
        "c:\\users\\user\\music",
        "c:\\users\\user\\videos",
    }

    def is_content_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_content_root("C:\\Users\\user\\Downloads")
    assert is_content_root("c:\\users\\user\\pictures\\")
    assert is_content_root("C:\\Users\\user\\Music")
    assert is_content_root("C:\\Users\\user\\Videos")
    assert not is_content_root("C:\\Users\\user\\Downloads\\JarvisData")
    assert not is_content_root("C:\\Users\\user\\Pictures\\Jarvis")
    assert not is_content_root("C:\\Users\\user\\Documents\\JarvisData")
    assert not is_content_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the content roots,
    # derived from %USERPROFILE%.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'\\Downloads'", "'\\Pictures'",
                       "'\\Music'", "'\\Videos'"):
            assert needle in pred, (
                f"ISS {label}危险根集缺用户内容根 {needle}，"
                "卸载删树护栏可绕")
        assert "内容根" in pred, f"ISS {label}用户内容根未登记口径"
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same content roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ('"Downloads"', '"Pictures"',
                       '"Music"', '"Videos"'):
            assert needle in pred, (
                f"PS1 {label}危险根集缺用户内容根 {needle}，"
                "账号库落进内容根")
        assert "内容根" in pred, f"PS1 {label}用户内容根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the shared-root exact macro (program-dir
    # guard for install + uninstall recursive delete, and the
    # uninstall offer-delete) gains the content roots before any
    # recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十批 C" in macro, "NSI 用户内容根宏未登记三面口径"
    for needle in ("Downloads", "Pictures", "Music", "Videos"):
        assert needle in macro, f"NSI 用户内容根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒用户内容根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒用户内容根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 用户内容根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，用户内容根数据目录被绕过")


def test_appdata_container_roots_rejected_all_faces() -> None:
    """141C: AppData container + LocalLow roots rejected everywhere.

    124C/125C rejected APPDATA (Roaming) and LOCALAPPDATA (Local)
    themselves, 138C the shared roots, 139C the legacy aliases and
    140C the user content folders, but their parent container
    %USERPROFILE%\\AppData and its LocalLow child
    (FOLDERID_LocalAppDataLow) are in no exact set on any face.
    Chosen as program, data or backup dir they scatter files /
    the account DB and keys through the container holding every
    application's settings, and a registered/marker dir pointing
    at the container root is offered for recursive deletion
    (ISS DelTree / NSI RMDir /r) of the whole AppData tree --
    every application's data with it.  Reject both roots exactly,
    zero-change, on all faces and never offer them for deletion;
    dedicated subdirs (AppData\\JarvisData,
    AppData\\LocalLow\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十一批 C" in text, f"{face} AppData 容器根处未登记三面口径"
    # The container-root exact set (profile C:\\Users\\user): roots
    # match, dedicated subdirs and ordinary dirs do not.
    roots = {
        "c:\\users\\user\\appdata",
        "c:\\users\\user\\appdata\\locallow",
    }

    def is_container_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_container_root("C:\\Users\\user\\AppData")
    assert is_container_root("c:\\users\\user\\appdata\\locallow\\")
    assert not is_container_root("C:\\Users\\user\\AppData\\JarvisData")
    assert not is_container_root(
        "C:\\Users\\user\\AppData\\LocalLow\\JarvisData")
    assert not is_container_root("C:\\Users\\user\\AppData\\Local\\Jarvis")
    assert not is_container_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the container
    # roots, derived from %USERPROFILE%.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'\\AppData'", "'\\AppData\\LocalLow'"):
            assert needle in pred, (
                f"ISS {label}危险根集缺 AppData 容器根 {needle}，"
                "卸载删树护栏可绕")
        assert "容器根" in pred, f"ISS {label}AppData 容器根未登记口径"
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same container roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ('"AppData"', '"AppData\\LocalLow"'):
            assert needle in pred, (
                f"PS1 {label}危险根集缺 AppData 容器根 {needle}，"
                "账号库落进容器根")
        assert "容器根" in pred, f"PS1 {label}AppData 容器根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the shared-root exact macro (program-dir
    # guard for install + uninstall recursive delete, and the
    # uninstall offer-delete) gains the container roots before
    # any recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十一批 C" in macro, "NSI AppData 容器根宏未登记三面口径"
    for needle in ("AppData", "LocalLow"):
        assert needle in macro, f"NSI AppData 容器根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒 AppData 容器根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒 AppData 容器根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI AppData 容器根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，AppData 容器根数据目录被绕过")



def test_onedrive_sync_roots_rejected_all_faces() -> None:
    """142C: OneDrive sync roots rejected as program/data/backup.

    124C/125C rejected the exact user roots (profile/Documents/
    Desktop/LOCALAPPDATA/APPDATA/TEMP), 138C the shared roots,
    139C the legacy aliases, 140C the user content folders and
    141C the AppData container + LocalLow, but the OneDrive
    sync roots -- %OneDrive%, %OneDriveConsumer%,
    %OneDriveCommercial% and %USERPROFILE%\\OneDrive -- are in
    no exact set on any face.  Chosen as program, data or
    backup dir they scatter files through the sync root, the
    account DB and keys sync to the cloud, on-demand
    placeholders and sync conflicts mix into the running tree,
    and a registered/marker dir pointing at a sync root is
    offered for recursive deletion (ISS DelTree / NSI RMDir /r)
    of the whole synced tree, the deletion propagating through
    sync to the cloud and every other device.  Reject the sync
    roots exactly, zero-change, on all faces and never offer
    them for deletion; an absent env root expands empty and
    must not false-reject; dedicated subdirs
    (OneDrive\\JarvisData, knowingly synced) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十二批 C" in text, f"{face} 同步根处未登记三面口径"
    # The sync-root exact set: roots match, dedicated subdirs
    # and ordinary dirs do not.
    roots = {
        "c:\\users\\user\\onedrive",
        "c:\\users\\user\\onedrive - contoso",
        "d:\\onedrive",
    }

    def is_sync_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_sync_root("C:\\Users\\user\\OneDrive")
    assert is_sync_root("c:\\users\\user\\onedrive - contoso\\")
    assert is_sync_root("D:\\OneDrive")
    assert not is_sync_root("C:\\Users\\user\\OneDrive\\JarvisData")
    assert not is_sync_root("C:\\Users\\user\\Documents\\JarvisData")
    assert not is_sync_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the sync roots
    # from the env roots plus the profile fallback.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'{%OneDrive}'", "'{%OneDriveConsumer}'",
                       "'{%OneDriveCommercial}'", "'\\OneDrive'"):
            assert needle in pred, (
                f"ISS {label}危险根集缺同步根 {needle}，"
                "卸载删树护栏可绕")
        assert "同步根" in pred, f"ISS {label}同步根未登记口径"
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same sync roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ("$env:OneDrive", "$env:OneDriveConsumer",
                       "$env:OneDriveCommercial", '"OneDrive"'):
            assert needle in pred, (
                f"PS1 {label}危险根集缺同步根 {needle}，"
                "账号库落进同步根")
        assert "同步根" in pred, f"PS1 {label}同步根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the shared-root exact macro (program-dir
    # guard for install + uninstall recursive delete, and the
    # uninstall offer-delete) gains the sync roots before any
    # recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十二批 C" in macro, "NSI 同步根宏未登记三面口径"
    for needle in ('"OneDrive"', '"OneDriveConsumer"',
                   '"OneDriveCommercial"', "$PROFILE\\OneDrive"):
        assert needle in macro, f"NSI 同步根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒同步根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒同步根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 同步根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，同步根数据目录被绕过")


def test_shell_start_menu_and_all_users_roots_rejected_all_faces() -> None:
    """143C: Start Menu/Startup shell roots + All Users alias.

    138C rejected %ProgramData% itself and 139C the legacy
    junction aliases (Default/Default User/Documents and
    Settings), but profiles\\All Users -- the junction that IS
    ProgramData -- and Documents and Settings\\All Users are
    in no exact set on any face, so the very tree 138C rejects
    under its real name installs fine under its alias spelling.
    The per-user and all-users Start Menu, Start Menu\\Programs
    and Programs\\Startup known-folder roots are likewise in no
    exact set: chosen as program, data or backup dir they
    scatter files through the shell tree, executables dropped
    in Startup auto-run at every logon, the account DB and
    keys mix into the shell tree, and a registered/marker dir
    pointing at a shell root is offered for recursive deletion
    (ISS DelTree / NSI RMDir /r) of every Start Menu shortcut
    and startup entry.  Reject the shell roots and the All
    Users alias exactly, zero-change, on all faces and never
    offer them for deletion; dedicated subdirs
    (Programs\\Jarvis, All Users\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十三批 C" in text, f"{face} shell 根处未登记三面口径"
    # The shell-root exact set: roots match, dedicated subdirs
    # and ordinary dirs do not.
    roots = {
        "c:\\users\\all users",
        "c:\\documents and settings\\all users",
        "c:\\users\\user\\appdata\\roaming\\microsoft\\windows\\start menu",
        "c:\\users\\user\\appdata\\roaming\\microsoft\\windows"
        "\\start menu\\programs",
        "c:\\users\\user\\appdata\\roaming\\microsoft\\windows"
        "\\start menu\\programs\\startup",
        "c:\\programdata\\microsoft\\windows\\start menu",
        "c:\\programdata\\microsoft\\windows\\start menu\\programs",
        "c:\\programdata\\microsoft\\windows\\start menu\\programs\\startup",
    }

    def is_shell_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_shell_root("C:\\Users\\All Users")
    assert is_shell_root("c:\\documents and settings\\all users\\")
    assert is_shell_root(
        "C:\\Users\\user\\AppData\\Roaming\\Microsoft\\Windows"
        "\\Start Menu\\Programs\\Startup")
    assert is_shell_root(
        "C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs")
    assert not is_shell_root(
        "C:\\Users\\All Users\\JarvisData")
    assert not is_shell_root(
        "C:\\Users\\user\\AppData\\Roaming\\Microsoft\\Windows"
        "\\Start Menu\\Programs\\Jarvis")
    assert not is_shell_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates (data/backup dedicated
    # + program, shared by the wizard, PrepareToInstall and the
    # uninstall deletion candidate filter) gain the shell roots
    # via the known-folder constants plus the All Users alias.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'{userprograms}'", "'{commonprograms}'",
                       "'{userstartup}'", "'{commonstartup}'",
                       "'\\All Users'", "'\\Documents and Settings\\All Users'",
                       "Start Menu"):
            assert needle in pred, (
                f"ISS {label}危险根集缺 shell 根 {needle}，"
                "卸载删树护栏可绕")
        assert "开始菜单" in pred, f"ISS {label}shell 根未登记口径"
    # PS1: both asserts (program + data/backup dedicated, NSI
    # /DATA= and /BACKUPS= share the latter via -PreflightOnly)
    # gain the same shell roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ('"All Users"', "Start Menu",
                       "Start Menu\\Programs",
                       "Start Menu\\Programs\\Startup",
                       "$env:APPDATA", "$env:ProgramData"):
            assert needle in pred, (
                f"PS1 {label}危险根集缺 shell 根 {needle}，"
                "账号库落进开始菜单/启动树")
        assert "开始菜单" in pred, f"PS1 {label}shell 根未登记口径"
    # NSI: install side routes /DATA= /BACKUPS= through the PS1
    # preflight above; the shared-root exact macro (program-dir
    # guard for install + uninstall recursive delete, and the
    # uninstall offer-delete) gains the shell roots before any
    # recursive delete.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十三批 C" in macro, "NSI shell 根宏未登记三面口径"
    for needle in ('"APPDATA"', "\\All Users",
                   "Start Menu\\Programs\\Startup",
                   "Start Menu\\Programs", "Start Menu"):
        assert needle in macro, f"NSI shell 根宏缺 {needle}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒 shell 根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒 shell 根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI shell 根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，shell 根数据目录被绕过")


def test_public_content_folder_roots_rejected_all_faces() -> None:
    """144C: Public (all-users) content folder roots rejected.

    138C rejected %PUBLIC% itself, 140C the per-user content
    roots (Downloads/Pictures/Music/Videos) and 143C the common
    Start Menu roots, but the known folders under %PUBLIC% --
    Desktop (the all-users desktop), Documents, Downloads,
    Pictures, Music and Videos -- are in no exact set on any
    face.  Chosen as program, data or backup dir they scatter
    files through the shared content tree, the account DB and
    keys sit readable/writable by every local user, and a
    registered/marker dir pointing at a public content root is
    offered for recursive deletion (ISS DelTree / NSI RMDir /r)
    of the shared desktop and media for everyone.  Reject the
    public content roots exactly, zero-change, on all faces and
    never offer them for deletion; dedicated subdirs
    (Public\\Documents\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十四批 C" in text, f"{face} 公共内容根处未登记三面口径"
    # The public-content exact set: roots match, dedicated
    # subdirs and ordinary dirs do not.
    roots = {
        "c:\\users\\public\\desktop",
        "c:\\users\\public\\documents",
        "c:\\users\\public\\downloads",
        "c:\\users\\public\\pictures",
        "c:\\users\\public\\music",
        "c:\\users\\public\\videos",
    }

    def is_public_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_public_root("C:\\Users\\Public\\Desktop")
    assert is_public_root("c:\\users\\public\\documents\\")
    assert is_public_root("C:\\Users\\Public\\Downloads")
    assert is_public_root("C:\\Users\\Public\\Videos")
    assert not is_public_root("C:\\Users\\Public\\Documents\\JarvisData")
    assert not is_public_root("C:\\Users\\Public\\JarvisData")
    assert not is_public_root("D:\\JarvisData")
    # ISS: both dangerous-root predicates gain the public
    # content roots derived from {%PUBLIC}.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for needle in ("'\\Desktop'", "'\\Documents'",
                       "'\\Downloads'", "'\\Pictures'",
                       "'\\Music'", "'\\Videos'"):
            # user-content entries already carry the last four
            # leaf spellings; the public block must add its own
            # {%PUBLIC}-derived entries for all six.
            assert pred.count(needle) >= 1, (
                f"ISS {label}危险根集缺公共内容根 {needle}")
        assert pred.count("ExpandConstant('{%PUBLIC}')") >= 7, (
            f"ISS {label}危险根集公共内容根未由 %PUBLIC% 派生，"
            "卸载删树护栏可绕")
        assert "公共内容根" in pred, f"ISS {label}公共内容根未登记口径"
    # PS1: both asserts gain the same public content roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for leaf in ("Desktop", "Documents", "Downloads",
                     "Pictures", "Music", "Videos"):
            assert f'Join-Path $env:PUBLIC "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺公共内容根 {leaf}，"
                "账号库落进全用户共享内容树")
        assert "公共内容根" in pred, f"PS1 {label}公共内容根未登记口径"
    # NSI: shared-root exact macro gains the public content
    # roots ($R8 is %PUBLIC%) before any recursive delete;
    # /DATA= /BACKUPS= share the PS1 preflight above.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十四批 C" in macro, "NSI 公共内容根宏未登记三面口径"
    for leaf in ("Desktop", "Documents", "Downloads",
                 "Pictures", "Music", "Videos"):
        assert f'"$R8\\{leaf}"' in macro, f"NSI 公共内容根宏缺 {leaf}"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒公共内容根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒公共内容根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 公共内容根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，公共内容根数据目录被绕过")


def test_user_known_folder_remaining_roots_rejected_all_faces() -> None:
    """145C: remaining per-user known folder roots rejected.

    124C/125C rejected profile/Documents/Desktop/AppData roots,
    140C Downloads/Pictures/Music/Videos and 144C the Public
    content roots, but the remaining per-user known folders --
    Contacts, Favorites, Links, Saved Games, Searches and
    3D Objects -- are in no exact set on any face.  Chosen as
    program, data or backup dir they scatter files through the
    user's contacts/favorites/saved-games tree, the account DB
    and keys mix into user content, and a registered/marker
    dir pointing at one is offered for recursive deletion
    (ISS DelTree / NSI RMDir /r) of all contacts, favorites
    and saved games.  Reject exactly, zero-change, on all
    faces and never offer for deletion; dedicated subdirs
    (Favorites\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十五批 C" in text, f"{face} 用户已知文件夹剩余根处未登记三面口径"
    roots = {
        "c:\\users\\alice\\contacts",
        "c:\\users\\alice\\favorites",
        "c:\\users\\alice\\links",
        "c:\\users\\alice\\saved games",
        "c:\\users\\alice\\searches",
        "c:\\users\\alice\\3d objects",
    }

    def is_known_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_known_root("C:\\Users\\alice\\Contacts")
    assert is_known_root("c:\\users\\alice\\favorites\\")
    assert is_known_root("C:\\Users\\alice\\Saved Games")
    assert is_known_root("C:\\Users\\alice\\3D Objects")
    assert not is_known_root("C:\\Users\\alice\\Favorites\\JarvisData")
    assert not is_known_root("C:\\Users\\alice\\JarvisData")
    assert not is_known_root("D:\\JarvisData")
    leaves = ("Contacts", "Favorites", "Links", "Saved Games",
              "Searches", "3D Objects")
    # ISS: both dangerous-root predicates gain the roots
    # derived from {%USERPROFILE}.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for leaf in leaves:
            assert f"'\\{leaf}'" in pred, (
                f"ISS {label}危险根集缺用户已知文件夹根 {leaf}")
        assert "用户已知文件夹剩余根" in pred, (
            f"ISS {label}用户已知文件夹剩余根未登记口径")
    # PS1: both asserts gain the same roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for leaf in leaves:
            assert f'Join-Path $env:USERPROFILE "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺用户已知文件夹根 {leaf}，"
                "账号库落进用户内容树")
        assert "用户已知文件夹剩余根" in pred, (
            f"PS1 {label}用户已知文件夹剩余根未登记口径")
    # NSI: shared-root exact macro gains the roots ($PROFILE)
    # before any recursive delete; /DATA= /BACKUPS= share the
    # PS1 preflight above.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十五批 C" in macro, "NSI 用户已知文件夹剩余根宏未登记三面口径"
    for leaf in leaves:
        assert f'"$PROFILE\\{leaf}"' in macro, (
            f"NSI 用户已知文件夹剩余根宏缺 {leaf}")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒用户已知文件夹剩余根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒用户已知文件夹剩余根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 用户已知文件夹剩余根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，用户已知文件夹剩余根数据目录被绕过")


def test_shell_state_folder_roots_rejected_all_faces() -> None:
    """146C: roaming/common shell-state folder roots rejected.

    143C rejected the per-user/common Start Menu, Programs and
    Startup roots and 145C the remaining per-user known folders,
    but the roaming shell-state known folders -- SendTo, Recent,
    Templates, Network Shortcuts and Printer Shortcuts under
    APPDATA\\Microsoft\\Windows, Quick Launch under
    APPDATA\\Microsoft\\Internet Explorer, and the common
    Templates root under ProgramData\\Microsoft\\Windows -- are
    in no exact set on any face.  Chosen as program, data or
    backup dir they scatter files through the send-to / recent
    documents / templates / pinned-taskbar tree, the account DB
    and keys mix into roaming shell state, and a
    registered/marker dir pointing at one is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of all
    recent-document shortcuts, templates, send-to targets and
    pinned items.  Reject exactly, zero-change, on all faces
    and never offer for deletion; dedicated subdirs
    (SendTo\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十六批 C" in text, f"{face} shell状态根处未登记三面口径"
    base = "c:\\users\\alice\\appdata\\roaming\\microsoft\\"
    roots = {
        base + "windows\\sendto",
        base + "windows\\recent",
        base + "windows\\templates",
        base + "windows\\network shortcuts",
        base + "windows\\printer shortcuts",
        base + "internet explorer\\quick launch",
        "c:\\programdata\\microsoft\\windows\\templates",
    }

    def is_shell_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_shell_root(
        "C:\\Users\\alice\\AppData\\Roaming\\Microsoft\\Windows\\SendTo")
    assert is_shell_root(
        "c:\\users\\alice\\appdata\\roaming\\microsoft\\windows\\recent\\")
    assert is_shell_root(
        "C:\\Users\\alice\\AppData\\Roaming\\Microsoft\\Internet Explorer"
        "\\Quick Launch")
    assert is_shell_root("C:\\ProgramData\\Microsoft\\Windows\\Templates")
    assert not is_shell_root(
        "C:\\Users\\alice\\AppData\\Roaming\\Microsoft\\Windows\\SendTo"
        "\\JarvisData")
    assert not is_shell_root("D:\\JarvisData")
    user_leaves = ("Microsoft\\Windows\\SendTo", "Microsoft\\Windows\\Recent",
                   "Microsoft\\Windows\\Templates",
                   "Microsoft\\Windows\\Network Shortcuts",
                   "Microsoft\\Windows\\Printer Shortcuts",
                   "Microsoft\\Internet Explorer\\Quick Launch")
    # ISS: both dangerous-root predicates gain the roots derived
    # from {userappdata} / {commonappdata}.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for leaf in user_leaves:
            assert f"'\\{leaf}'" in pred, (
                f"ISS {label}危险根集缺shell状态根 {leaf}")
        assert "'\\Microsoft\\Windows\\Templates'" in pred, (
            f"ISS {label}危险根集缺全用户Templates根")
        assert "shell状态根" in pred, (
            f"ISS {label}shell状态根未登记口径")
    # PS1: both asserts gain the same roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for leaf in user_leaves:
            assert f'Join-Path $env:APPDATA "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺shell状态根 {leaf}，"
                "账号库落进漫游shell状态树")
        assert ('Join-Path $env:ProgramData '
                '"Microsoft\\Windows\\Templates"') in pred, (
            f"PS1 {label}危险根集缺全用户Templates根")
        assert "shell状态根" in pred, (
            f"PS1 {label}shell状态根未登记口径")
    # NSI: shared-root exact macro gains the roots ($R3=APPDATA,
    # $R7=ProgramData) before any recursive delete; /DATA=
    # /BACKUPS= share the PS1 preflight above.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十六批 C" in macro, "NSI shell状态根宏未登记三面口径"
    for leaf in user_leaves:
        assert f'"$R3\\{leaf}"' in macro, (
            f"NSI shell状态根宏缺 {leaf}")
    assert '"$R7\\Microsoft\\Windows\\Templates"' in macro, (
        "NSI shell状态根宏缺全用户Templates根")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒shell状态根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒shell状态根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI shell状态根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，shell状态根数据目录被绕过")


def test_local_shell_cache_folder_roots_rejected_all_faces() -> None:
    """147C: local shell/browser cache folder roots rejected.

    146C rejected the roaming shell-state roots and 143C the
    Start Menu roots, but the local shell/browser cache known
    folders -- INetCache, INetCookies, History, WebCache,
    Explorer and Temporary Internet Files under
    LOCALAPPDATA\\Microsoft\\Windows, plus the roaming Cookies
    root under APPDATA\\Microsoft\\Windows -- are in no exact
    set on any face.  Chosen as program, data or backup dir
    they scatter files through the browser cache / history /
    cookies / thumbnail-cache tree, the account DB and keys
    sit in a tree Disk Cleanup and cache purges routinely
    empty, and a registered/marker dir pointing at one is
    offered for recursive deletion (ISS DelTree / NSI
    RMDir /r) of all browsing history, cookies and caches.
    Reject exactly, zero-change, on all faces and never offer
    for deletion; dedicated subdirs (INetCache\\JarvisData)
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十七批 C" in text, f"{face} 本地shell缓存根处未登记三面口径"
    base = "c:\\users\\alice\\appdata\\local\\microsoft\\windows\\"
    roots = {
        base + "inetcache",
        base + "inetcookies",
        base + "history",
        base + "webcache",
        base + "explorer",
        base + "temporary internet files",
        "c:\\users\\alice\\appdata\\roaming\\microsoft\\windows\\cookies",
    }

    def is_cache_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_cache_root(
        "C:\\Users\\alice\\AppData\\Local\\Microsoft\\Windows\\INetCache")
    assert is_cache_root(
        "c:\\users\\alice\\appdata\\local\\microsoft\\windows\\history\\")
    assert is_cache_root(
        "C:\\Users\\alice\\AppData\\Roaming\\Microsoft\\Windows\\Cookies")
    assert not is_cache_root(
        "C:\\Users\\alice\\AppData\\Local\\Microsoft\\Windows\\INetCache"
        "\\JarvisData")
    assert not is_cache_root("D:\\JarvisData")
    local_leaves = ("Microsoft\\Windows\\INetCache",
                    "Microsoft\\Windows\\INetCookies",
                    "Microsoft\\Windows\\History",
                    "Microsoft\\Windows\\WebCache",
                    "Microsoft\\Windows\\Explorer",
                    "Microsoft\\Windows\\Temporary Internet Files")
    # ISS: both dangerous-root predicates gain the roots derived
    # from {localappdata} / {userappdata}.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for leaf in local_leaves:
            assert f"'\\{leaf}'" in pred, (
                f"ISS {label}危险根集缺本地shell缓存根 {leaf}")
        assert "'\\Microsoft\\Windows\\Cookies'" in pred, (
            f"ISS {label}危险根集缺漫游Cookies根")
        assert "本地shell缓存根" in pred, (
            f"ISS {label}本地shell缓存根未登记口径")
    # PS1: both asserts gain the same roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for leaf in local_leaves:
            assert f'Join-Path $env:LOCALAPPDATA "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺本地shell缓存根 {leaf}，"
                "账号库落进可被磁盘清理清空的缓存树")
        assert ('Join-Path $env:APPDATA '
                '"Microsoft\\Windows\\Cookies"') in pred, (
            f"PS1 {label}危险根集缺漫游Cookies根")
        assert "本地shell缓存根" in pred, (
            f"PS1 {label}本地shell缓存根未登记口径")
    # NSI: shared-root exact macro gains the roots
    # ($R4=LOCALAPPDATA, $R3=APPDATA) before any recursive
    # delete; /DATA= /BACKUPS= share the PS1 preflight above.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十七批 C" in macro, "NSI 本地shell缓存根宏未登记三面口径"
    assert 'ReadEnvStr $R4 "LOCALAPPDATA"' in macro, (
        "NSI 本地shell缓存根未读LOCALAPPDATA环境根")
    for leaf in local_leaves:
        assert f'"$R4\\{leaf}"' in macro, (
            f"NSI 本地shell缓存根宏缺 {leaf}")
    assert '"$R3\\Microsoft\\Windows\\Cookies"' in macro, (
        "NSI 本地shell缓存根宏缺漫游Cookies根")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒本地shell缓存根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒本地shell缓存根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 本地shell缓存根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，本地shell缓存根数据目录被绕过")


def test_drive_root_system_managed_roots_rejected_all_faces() -> None:
    """148C: drive-root OS-managed folder roots rejected.

    147C rejected the local shell-cache roots and 138C-146C the
    shared/alias/content/container/sync/shell roots, but the
    OS-managed drive-root folders are in no exact set on any
    face: $Recycle.Bin, System Volume Information, Config.Msi
    and MSOCache as a direct child of any drive root, plus
    PerfLogs, Recovery, Boot and EFI as a direct child of the
    system drive root.  Chosen as program, data or backup dir
    the account DB and keys sit in the recycle bin / restore
    point / MSI cache / recovery and boot trees that empty-bin,
    Disk Cleanup and System Restore routinely purge, and a
    registered/marker dir pointing at one is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of the
    whole managed tree.  Reject exactly, zero-change, on all
    faces and never offer for deletion; dedicated subdirs
    ($Recycle.Bin\\JarvisData) and same-named ordinary folders
    off the system drive (D:\\Recovery, D:\\Boot) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十八批 C" in text, f"{face} 盘根系统托管根处未登记三面口径"
    any_drive = ("$Recycle.Bin", "System Volume Information",
                 "Config.Msi", "MSOCache")
    system_only = ("PerfLogs", "Recovery", "Boot", "EFI")

    def is_managed_root(path: str, system_drive: str = "c") -> bool:
        p = path.rstrip("\\").lower()
        if len(p) < 4 or p[1] != ":" or p[2] != "\\":
            return False
        leaf = p[3:]
        if "\\" in leaf:
            return False
        if leaf in {n.lower() for n in any_drive}:
            return True
        return p[0] == system_drive and leaf in {
            n.lower() for n in system_only}

    assert is_managed_root("D:\\$Recycle.Bin")
    assert is_managed_root("e:\\system volume information\\")
    assert is_managed_root("C:\\Recovery")
    assert is_managed_root("C:\\PerfLogs")
    assert not is_managed_root("D:\\Recovery")
    assert not is_managed_root("D:\\Boot")
    assert not is_managed_root("D:\\$Recycle.Bin\\JarvisData")
    assert not is_managed_root("D:\\JarvisData")
    assert not is_managed_root("D:\\MyRecovery")
    # ISS: shared helper recognises the roots, both dangerous-
    # root predicates call it.
    helper = ISS[ISS.index("盘根系统托管根判定（第一百四十八批"):]
    helper = helper[:helper.index("function IsDangerousDedicatedDir")]
    for name in any_drive + system_only:
        assert f"'{name}'" in helper, (
            f"ISS 盘根系统托管根判定缺 {name}")
    assert "盘根系统托管根" in helper, "ISS 盘根系统托管根未登记口径"
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        assert "IsDriveRootSystemDir(Full)" in pred, (
            f"ISS {label}危险根集未拒盘根系统托管根")
        assert "盘根系统托管根" in pred, (
            f"ISS {label}盘根系统托管根未登记口径")
    # PS1: both asserts reject the same roots.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for name in any_drive:
            assert name in pred, (
                f"PS1 {label}危险根集缺任意盘托管根 {name}，"
                "账号库落进回收站/还原点树")
        for name in system_only:
            assert f'"{name}"' in pred, (
                f"PS1 {label}危险根集缺系统盘托管根 {name}")
        assert "盘根系统托管根" in pred, (
            f"PS1 {label}盘根系统托管根未登记口径")
    # NSI: shared-root exact macro gains the roots before any
    # recursive delete; /DATA= /BACKUPS= share PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十八批 C" in macro, "NSI 盘根系统托管根宏未登记三面口径"
    for name in any_drive:
        assert f'== "{name}"' in macro, (
            f"NSI 盘根系统托管根宏缺任意盘托管根 {name}")
    for name in system_only:
        assert f'"$R1\\{name}"' in macro, (
            f"NSI 盘根系统托管根宏缺系统盘托管根 {name}")
    assert "盘根系统托管根" in macro, "NSI 盘根系统托管根未登记口径"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒盘根系统托管根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒盘根系统托管根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 盘根系统托管根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，盘根系统托管根数据目录被绕过")


def test_system_drive_setup_staging_roots_rejected_all_faces() -> None:
    """149C: system-drive Windows Setup staging roots rejected.

    148C rejected the OS-managed drive-root folders, but the
    Windows Setup upgrade-staging / previous-OS roots that sit
    as direct children of the system drive root are in no exact
    set on any face: Windows.old, $WINDOWS.~BT, $WINDOWS.~WS,
    $WinREAgent, $GetCurrent, $SysReset, ESD and
    Windows10Upgrade.  Chosen as program, data or backup dir
    the account DB and keys sit in the previous-OS rollback
    tree / upgrade staging trees that Disk Cleanup, Storage
    Sense and setup completion routinely delete wholesale
    (Windows.old is auto-removed days after upgrade), and a
    registered/marker dir pointing at one is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of the
    whole rollback/staging tree.  Reject exactly, zero-change,
    on all faces and never offer for deletion; dedicated
    subdirs (Windows.old\\JarvisData) and same-named ordinary
    folders off the system drive (D:\\Windows.old, D:\\ESD)
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百四十九批 C" in text, f"{face} 系统盘升级暂存根处未登记三面口径"
    staging = ("Windows.old", "$WINDOWS.~BT", "$WINDOWS.~WS",
               "$WinREAgent", "$GetCurrent", "$SysReset", "ESD",
               "Windows10Upgrade")

    def is_staging_root(path: str, system_drive: str = "c") -> bool:
        p = path.rstrip("\\").lower()
        if len(p) < 4 or p[1] != ":" or p[2] != "\\":
            return False
        leaf = p[3:]
        if "\\" in leaf:
            return False
        return p[0] == system_drive and leaf in {
            n.lower() for n in staging}

    assert is_staging_root("C:\\Windows.old")
    assert is_staging_root("c:\\$windows.~bt\\")
    assert is_staging_root("C:\\ESD")
    assert not is_staging_root("D:\\Windows.old")
    assert not is_staging_root("D:\\ESD")
    assert not is_staging_root("C:\\Windows.old\\JarvisData")
    assert not is_staging_root("C:\\JarvisData")
    assert not is_staging_root("C:\\MyWindows.old")
    # ISS: shared drive-root helper gains the staging roots in
    # its system-drive branch, both predicates call it.
    helper = ISS[ISS.index("盘根系统托管根判定（第一百四十八批"):]
    helper = helper[:helper.index("function IsDangerousDedicatedDir")]
    for name in staging:
        assert f"'{name}'" in helper, (
            f"ISS 系统盘升级暂存根判定缺 {name}")
    assert "系统盘升级暂存根" in helper, "ISS 系统盘升级暂存根未登记口径"
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        assert "IsDriveRootSystemDir(Full)" in pred, (
            f"ISS {label}危险根集未拒系统盘升级暂存根")
        assert "系统盘升级暂存根" in pred, (
            f"ISS {label}系统盘升级暂存根未登记口径")
    # PS1: both asserts reject the same roots (single-quoted
    # $-names so PowerShell never interpolates them).
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for name in staging:
            assert name in pred, (
                f"PS1 {label}危险根集缺系统盘升级暂存根 {name}，"
                "账号库落进旧系统回滚/升级暂存树")
        assert "系统盘升级暂存根" in pred, (
            f"PS1 {label}系统盘升级暂存根未登记口径")
    # NSI: shared-root exact macro gains the roots ($$ escapes
    # the literal $ so makensis never reads a variable) before
    # any recursive delete; /DATA= /BACKUPS= share PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百四十九批 C" in macro, "NSI 系统盘升级暂存根宏未登记三面口径"
    for name in staging:
        literal = "$$" + name[1:] if name.startswith("$") else name
        assert f'"$R1\\{literal}"' in macro, (
            f"NSI 系统盘升级暂存根宏缺系统盘暂存根 {name}")
    assert "系统盘升级暂存根" in macro, "NSI 系统盘升级暂存根未登记口径"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒系统盘升级暂存根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒系统盘升级暂存根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 系统盘升级暂存根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，系统盘升级暂存根数据目录被绕过")


def test_per_user_app_container_roots_rejected_all_faces() -> None:
    """150C: per-user app container roots rejected on all faces.

    147C rejected the local shell cache roots and the exact sets
    cover LOCALAPPDATA itself, but the per-user application
    container roots under it are in no exact set on any face:
    Programs (the per-user Program Files equivalent and parent
    of the default fallback install dir), Packages (the
    MSIX/UWP per-user package-data container) and
    Microsoft\\WindowsApps (the app-execution-alias root).
    Chosen as program, data or backup dir the files scatter
    across every per-user app / Store-app data tree, and a
    registered/marker dir pointing at one is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of all
    per-user programs and package data.  Reject exactly,
    zero-change, on all faces and never offer for deletion;
    dedicated subdirs (Programs\\Jarvis, the default fallback,
    Packages\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十批 C" in text, f"{face} per-user应用容器根处未登记三面口径"
    containers = ("Programs", "Packages", "Microsoft\\WindowsApps")
    local = "c:\\users\\u\\appdata\\local"

    def is_container_root(path: str) -> bool:
        p = path.rstrip("\\").lower()
        return p in {local + "\\" + c.lower() for c in containers}

    assert is_container_root("C:\\Users\\u\\AppData\\Local\\Programs")
    assert is_container_root("c:\\users\\u\\appdata\\local\\packages\\")
    assert is_container_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\WindowsApps")
    assert not is_container_root(
        "C:\\Users\\u\\AppData\\Local\\Programs\\Jarvis")
    assert not is_container_root(
        "C:\\Users\\u\\AppData\\Local\\Packages\\JarvisData")
    assert not is_container_root("C:\\Users\\u\\AppData\\Local\\JarvisData")
    assert not is_container_root("D:\\Programs")
    # ISS: both predicates gain the container roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for name in containers:
            assert ("ExpandConstant('{localappdata}') +\n"
                    f"      '\\{name}')") in pred, (
                f"ISS {label}危险根集缺per-user应用容器根 {name}")
        assert "per-user应用容器根" in pred, (
            f"ISS {label}per-user应用容器根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for name in containers:
            assert (f'Join-Path $env:LOCALAPPDATA "{name}"'
                    in pred), (
                f"PS1 {label}危险根集缺per-user应用容器根 {name}，"
                "文件散落全部per-user应用/Store包数据树")
        assert "per-user应用容器根" in pred, (
            f"PS1 {label}per-user应用容器根未登记口径")
    # NSI: shared-root exact macro gains the roots ($R4 is
    # LOCALAPPDATA, read in the 147C block) before any
    # recursive delete; /DATA= /BACKUPS= share PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十批 C" in macro, "NSI per-user应用容器根宏未登记三面口径"
    for name in containers:
        assert f'"$R4\\{name}"' in macro, (
            f"NSI per-user应用容器根宏缺容器根 {name}")
    assert "per-user应用容器根" in macro, "NSI per-user应用容器根未登记口径"
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒per-user应用容器根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒per-user应用容器根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI per-user应用容器根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，per-user应用容器根数据目录被绕过")


def test_microsoft_vendor_container_roots_rejected_all_faces() -> None:
    """151C: Microsoft vendor container roots rejected all faces.

    Earlier batches rejected the shell roots *under* the vendor
    container (Start Menu/Startup 143C, shell state 146C, local
    shell cache 147C, WindowsApps 150C) and the AppData /
    ProgramData containers themselves, but the Microsoft vendor
    container root itself -- %APPDATA%\\Microsoft (roaming),
    %LOCALAPPDATA%\\Microsoft (local) and
    %ProgramData%\\Microsoft (all users) -- is in no exact set
    on any face.  Chosen as program, data or backup dir the
    files scatter across every Microsoft app's data tree
    (Office, Teams, Edge, shell state), and a registered/marker
    dir pointing at one is offered for recursive deletion (ISS
    DelTree / NSI RMDir /r) of all of it.  Reject exactly,
    zero-change, on all faces and never offer for deletion;
    dedicated subdirs (Microsoft\\JarvisData) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十一批 C" in text, (
            f"{face} Microsoft厂商容器根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft",
        "c:\\users\\u\\appdata\\local\\microsoft",
        "c:\\programdata\\microsoft",
    )

    def is_vendor_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_vendor_root("C:\\Users\\u\\AppData\\Roaming\\Microsoft")
    assert is_vendor_root("c:\\users\\u\\appdata\\local\\microsoft\\")
    assert is_vendor_root("C:\\ProgramData\\Microsoft")
    assert not is_vendor_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\JarvisData")
    assert not is_vendor_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\JarvisData")
    assert not is_vendor_root("C:\\ProgramData\\Microsoft\\JarvisData")
    assert not is_vendor_root("D:\\Microsoft")
    # ISS: both predicates gain the vendor roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const in ("{userappdata}", "{localappdata}",
                      "{commonappdata}"):
            assert (f"ExpandConstant('{const}') +\n"
                    "      '\\Microsoft')") in pred, (
                f"ISS {label}危险根集缺Microsoft厂商容器根 {const}")
        assert "Microsoft厂商容器根" in pred, (
            f"ISS {label}Microsoft厂商容器根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env in ("APPDATA", "LOCALAPPDATA", "ProgramData"):
            assert (f'Join-Path $env:{env} "Microsoft"' in pred), (
                f"PS1 {label}危险根集缺Microsoft厂商容器根 {env}，"
                "文件散落全部Microsoft应用数据树")
        assert "Microsoft厂商容器根" in pred, (
            f"PS1 {label}Microsoft厂商容器根未登记口径")
    # NSI: shared-root exact macro gains the roots ($R3=APPDATA,
    # $R4=LOCALAPPDATA, $R7=ProgramData, read in earlier blocks)
    # before any recursive delete; /DATA= /BACKUPS= share the
    # PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十一批 C" in macro, (
        "NSI Microsoft厂商容器根宏未登记三面口径")
    for reg in ("$R3", "$R4", "$R7"):
        assert f'"{reg}\\Microsoft"' in macro, (
            f"NSI Microsoft厂商容器根宏缺容器根 {reg}")
    assert "Microsoft厂商容器根" in macro, (
        "NSI Microsoft厂商容器根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒Microsoft厂商容器根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒Microsoft厂商容器根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI Microsoft厂商容器根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，Microsoft厂商容器根数据目录被绕过")


def test_windows_credential_key_store_roots_rejected_all_faces() -> None:
    """152C: Windows credential/key store roots rejected all faces.

    151C rejected the Microsoft vendor container itself, but the
    credential and key stores under it are in no exact set on any
    face: %APPDATA%\\Microsoft\\Credentials and
    %LOCALAPPDATA%\\Microsoft\\Credentials (Credential Manager),
    %APPDATA%\\Microsoft\\Protect (DPAPI master keys),
    %APPDATA%\\Microsoft\\Crypto and
    %ProgramData%\\Microsoft\\Crypto (RSA/DSS user and machine
    keys), %LOCALAPPDATA%\\Microsoft\\Vault and
    %ProgramData%\\Microsoft\\Vault (Windows Vault).  Chosen as
    program, data or backup dir the files scatter into the
    credential/key store, and a registered/marker dir pointing
    at one is offered for recursive deletion (ISS DelTree / NSI
    RMDir /r) of every saved credential, DPAPI master key and
    machine key -- encrypted data then has no recovery path.
    Reject exactly, zero-change, on all faces and never offer
    for deletion; dedicated subdirs (Credentials\\JarvisData)
    and ordinary same-name dirs (D:\\Microsoft\\Credentials)
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十二批 C" in text, (
            f"{face} 凭据密钥库根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft\\credentials",
        "c:\\users\\u\\appdata\\local\\microsoft\\credentials",
        "c:\\users\\u\\appdata\\roaming\\microsoft\\protect",
        "c:\\users\\u\\appdata\\roaming\\microsoft\\crypto",
        "c:\\users\\u\\appdata\\local\\microsoft\\vault",
        "c:\\programdata\\microsoft\\vault",
        "c:\\programdata\\microsoft\\crypto",
    )

    def is_store_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Credentials")
    assert is_store_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\credentials\\")
    assert is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Protect")
    assert is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Crypto")
    assert is_store_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Vault")
    assert is_store_root("C:\\ProgramData\\Microsoft\\Vault")
    assert is_store_root("C:\\ProgramData\\Microsoft\\Crypto")
    assert not is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Credentials"
        "\\JarvisData")
    assert not is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Protect"
        "\\JarvisData")
    assert not is_store_root("C:\\ProgramData\\Microsoft\\Vault"
                             "\\JarvisData")
    assert not is_store_root("D:\\Microsoft\\Credentials")
    # ISS: both predicates gain the store roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Credentials"),
        ("{localappdata}", "Credentials"),
        ("{userappdata}", "Protect"),
        ("{userappdata}", "Crypto"),
        ("{localappdata}", "Vault"),
        ("{commonappdata}", "Vault"),
        ("{commonappdata}", "Crypto"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\Microsoft\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺凭据密钥库根 {const} {leaf}")
        assert "凭据密钥库根" in pred, (
            f"ISS {label}凭据密钥库根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Credentials"),
        ("LOCALAPPDATA", "Credentials"),
        ("APPDATA", "Protect"),
        ("APPDATA", "Crypto"),
        ("LOCALAPPDATA", "Vault"),
        ("ProgramData", "Vault"),
        ("ProgramData", "Crypto"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert (f'Join-Path $env:{env} "Microsoft\\{leaf}"'
                    in pred), (
                f"PS1 {label}危险根集缺凭据密钥库根 {env} {leaf}，"
                "文件散落凭据/密钥库")
        assert "凭据密钥库根" in pred, (
            f"PS1 {label}凭据密钥库根未登记口径")
    # NSI: shared-root exact macro gains the roots ($R3=APPDATA,
    # $R4=LOCALAPPDATA, $R7=ProgramData, read in earlier blocks)
    # before any recursive delete; /DATA= /BACKUPS= share the
    # PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十二批 C" in macro, (
        "NSI 凭据密钥库根宏未登记三面口径")
    nsi_roots = (
        ("$R3", "Credentials"),
        ("$R4", "Credentials"),
        ("$R3", "Protect"),
        ("$R3", "Crypto"),
        ("$R4", "Vault"),
        ("$R7", "Vault"),
        ("$R7", "Crypto"),
    )
    for reg, leaf in nsi_roots:
        assert f'"{reg}\\Microsoft\\{leaf}"' in macro, (
            f"NSI 凭据密钥库根宏缺库根 {reg} {leaf}")
    assert "凭据密钥库根" in macro, (
        "NSI 凭据密钥库根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒凭据密钥库根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒凭据密钥库根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 凭据密钥库根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，凭据密钥库根数据目录被绕过")


def test_certificate_cng_key_store_roots_rejected_all_faces() -> None:
    """153C: certificate/CNG key store roots rejected all faces.

    152C rejected seven credential/key store roots, but the
    certificate stores %APPDATA%\\Microsoft\\SystemCertificates,
    %LOCALAPPDATA%\\Microsoft\\SystemCertificates and
    %ProgramData%\\Microsoft\\SystemCertificates, plus the CNG
    user key root %LOCALAPPDATA%\\Microsoft\\Crypto (152C only
    covered the Roaming/ProgramData Crypto variants), are in no
    exact set on any face.  Chosen as program, data or backup
    dir the files scatter into the certificate/CNG key store,
    and a registered/marker dir pointing at one is offered for
    recursive deletion (ISS DelTree / NSI RMDir /r) of user and
    machine certificates and CNG private keys -- signed and
    encrypted data then has no recovery path.  Reject exactly,
    zero-change, on all faces and never offer for deletion;
    dedicated subdirs (SystemCertificates\\JarvisData) and
    ordinary same-name dirs (D:\\Microsoft\\SystemCertificates)
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十三批 C" in text, (
            f"{face} 证书/CNG密钥库根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft\\systemcertificates",
        "c:\\users\\u\\appdata\\local\\microsoft\\systemcertificates",
        "c:\\programdata\\microsoft\\systemcertificates",
        "c:\\users\\u\\appdata\\local\\microsoft\\crypto",
    )

    def is_store_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\SystemCertificates")
    assert is_store_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\systemcertificates\\")
    assert is_store_root(
        "C:\\ProgramData\\Microsoft\\SystemCertificates")
    assert is_store_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Crypto")
    assert not is_store_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\SystemCertificates"
        "\\JarvisData")
    assert not is_store_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Crypto\\JarvisData")
    assert not is_store_root("D:\\Microsoft\\SystemCertificates")
    assert not is_store_root("D:\\Microsoft\\Crypto")
    # ISS: both predicates gain the store roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "SystemCertificates"),
        ("{localappdata}", "SystemCertificates"),
        ("{commonappdata}", "SystemCertificates"),
        ("{localappdata}", "Crypto"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\Microsoft\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺证书/CNG密钥库根 {const} {leaf}")
        assert "证书/CNG密钥库根" in pred, (
            f"ISS {label}证书/CNG密钥库根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "SystemCertificates"),
        ("LOCALAPPDATA", "SystemCertificates"),
        ("ProgramData", "SystemCertificates"),
        ("LOCALAPPDATA", "Crypto"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert (f'Join-Path $env:{env} "Microsoft\\{leaf}"'
                    in pred), (
                f"PS1 {label}危险根集缺证书/CNG密钥库根 {env} {leaf}，"
                "文件散落证书/CNG密钥库")
        assert "证书/CNG密钥库根" in pred, (
            f"PS1 {label}证书/CNG密钥库根未登记口径")
    # NSI: shared-root exact macro gains the roots ($R3=APPDATA,
    # $R4=LOCALAPPDATA, $R7=ProgramData, read in earlier blocks)
    # before any recursive delete; /DATA= /BACKUPS= share the
    # PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十三批 C" in macro, (
        "NSI 证书/CNG密钥库根宏未登记三面口径")
    nsi_roots = (
        ("$R3", "SystemCertificates"),
        ("$R4", "SystemCertificates"),
        ("$R7", "SystemCertificates"),
        ("$R4", "Crypto"),
    )
    for reg, leaf in nsi_roots:
        assert f'"{reg}\\Microsoft\\{leaf}"' in macro, (
            f"NSI 证书/CNG密钥库根宏缺库根 {reg} {leaf}")
    assert "证书/CNG密钥库根" in macro, (
        "NSI 证书/CNG密钥库根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒证书/CNG密钥库根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒证书/CNG密钥库根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 证书/CNG密钥库根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，证书/CNG密钥库根数据目录被绕过")


def test_package_cache_roots_rejected_all_faces() -> None:
    """154C: installer package cache roots rejected all faces.

    153C rejected the certificate/CNG key store roots, but the
    Burn/WiX package cache roots %ProgramData%\\Package Cache
    (per-machine) and %LOCALAPPDATA%\\Package Cache (per-user)
    are in no exact set on any face.  Chosen as program, data
    or backup dir the files scatter into the cache holding the
    cached installer bundles every Burn-installed app needs for
    repair, modify and uninstall, and a registered/marker dir
    pointing at one is offered for recursive deletion (ISS
    DelTree / NSI RMDir /r) of all those cached bundles --
    repair/uninstall of unrelated apps then breaks.  Reject
    exactly, zero-change, on all faces and never offer for
    deletion; dedicated subdirs (Package Cache\\JarvisData) and
    ordinary same-name dirs (D:\\Package Cache) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十四批 C" in text, (
            f"{face} 安装包缓存根处未登记三面口径")
    roots = (
        "c:\\programdata\\package cache",
        "c:\\users\\u\\appdata\\local\\package cache",
    )

    def is_cache_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_cache_root("C:\\ProgramData\\Package Cache")
    assert is_cache_root(
        "c:\\users\\u\\appdata\\local\\package cache\\")
    assert not is_cache_root(
        "C:\\ProgramData\\Package Cache\\JarvisData")
    assert not is_cache_root(
        "C:\\Users\\u\\AppData\\Local\\Package Cache\\JarvisData")
    assert not is_cache_root("D:\\Package Cache")
    # ISS: both predicates gain the cache roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Package Cache"),
        ("{localappdata}", "Package Cache"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺安装包缓存根 {const} {leaf}")
        assert "安装包缓存根" in pred, (
            f"ISS {label}安装包缓存根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Package Cache"),
        ("LOCALAPPDATA", "Package Cache"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert (f'Join-Path $env:{env} "{leaf}"'
                    in pred), (
                f"PS1 {label}危险根集缺安装包缓存根 {env} {leaf}，"
                "文件散落安装包缓存")
        assert "安装包缓存根" in pred, (
            f"PS1 {label}安装包缓存根未登记口径")
    # NSI: shared-root exact macro gains the roots
    # ($R4=LOCALAPPDATA, $R7=ProgramData, read in earlier
    # blocks) before any recursive delete; /DATA= /BACKUPS=
    # share the PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十四批 C" in macro, (
        "NSI 安装包缓存根宏未登记三面口径")
    nsi_roots = (
        ("$R7", "Package Cache"),
        ("$R4", "Package Cache"),
    )
    for reg, leaf in nsi_roots:
        assert f'"{reg}\\{leaf}"' in macro, (
            f"NSI 安装包缓存根宏缺缓存根 {reg} {leaf}")
    assert "安装包缓存根" in macro, (
        "NSI 安装包缓存根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒安装包缓存根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒安装包缓存根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 安装包缓存根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，安装包缓存根数据目录被绕过")


def test_crash_dump_wer_roots_rejected_all_faces() -> None:
    """155C: crash dump / error reporting roots rejected all faces.

    154C rejected the package cache roots, but the crash dump and
    Windows Error Reporting roots %LOCALAPPDATA%\\CrashDumps
    (per-user app crash dumps), %LOCALAPPDATA%\\Microsoft\\Windows
    \\WER (per-user error reports) and %ProgramData%\\Microsoft
    \\Windows\\WER (per-machine error reports) are in no exact
    set on any face.  Chosen as program, data or backup dir the
    files scatter into trees holding process-memory dumps and
    error reports that Disk Cleanup / WER cleanup routinely
    purge, and a registered/marker dir pointing at one is
    offered for recursive deletion (ISS DelTree / NSI RMDir /r)
    of every dump and report.  Reject exactly, zero-change, on
    all faces and never offer for deletion; dedicated subdirs
    (CrashDumps\\JarvisData, WER\\JarvisData) and ordinary
    same-name dirs (D:\\CrashDumps, D:\\WER) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十五批 C" in text, (
            f"{face} 崩溃转储根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\crashdumps",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\wer",
        "c:\\programdata\\microsoft\\windows\\wer",
    )

    def is_dump_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_dump_root("C:\\Users\\u\\AppData\\Local\\CrashDumps")
    assert is_dump_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\wer\\")
    assert is_dump_root("C:\\ProgramData\\Microsoft\\Windows\\WER")
    assert not is_dump_root(
        "C:\\Users\\u\\AppData\\Local\\CrashDumps\\JarvisData")
    assert not is_dump_root(
        "C:\\ProgramData\\Microsoft\\Windows\\WER\\JarvisData")
    assert not is_dump_root("D:\\CrashDumps")
    assert not is_dump_root("D:\\WER")
    # ISS: both predicates gain the dump roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "CrashDumps"),
        ("{localappdata}", "Microsoft\\Windows\\WER"),
        ("{commonappdata}", "Microsoft\\Windows\\WER"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺崩溃转储根 {const} {leaf}")
        assert "崩溃转储根" in pred, (
            f"ISS {label}崩溃转储根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "CrashDumps"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\WER"),
        ("ProgramData", "Microsoft\\Windows\\WER"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert (f'Join-Path $env:{env} "{leaf}"'
                    in pred), (
                f"PS1 {label}危险根集缺崩溃转储根 {env} {leaf}，"
                "文件散落崩溃转储树")
        assert "崩溃转储根" in pred, (
            f"PS1 {label}崩溃转储根未登记口径")
    # NSI: shared-root exact macro gains the roots
    # ($R4=LOCALAPPDATA, $R7=ProgramData, read in earlier
    # blocks) before any recursive delete; /DATA= /BACKUPS=
    # share the PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十五批 C" in macro, (
        "NSI 崩溃转储根宏未登记三面口径")
    nsi_roots = (
        ("$R4", "CrashDumps"),
        ("$R4", "Microsoft\\Windows\\WER"),
        ("$R7", "Microsoft\\Windows\\WER"),
    )
    for reg, leaf in nsi_roots:
        assert f'"{reg}\\{leaf}"' in macro, (
            f"NSI 崩溃转储根宏缺转储根 {reg} {leaf}")
    assert "崩溃转储根" in macro, (
        "NSI 崩溃转储根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒崩溃转储根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒崩溃转储根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 崩溃转储根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，崩溃转储根数据目录被绕过")



def test_identity_token_cache_roots_rejected_all_faces() -> None:
    """156C: identity token cache roots rejected all faces.

    155C rejected the crash dump roots and 152C/153C the
    credential/certificate/CNG key store roots, but the identity
    token cache roots %LOCALAPPDATA%\\Microsoft\\TokenBroker
    (WAM token broker cache), %LOCALAPPDATA%\\Microsoft
    \\IdentityCache (Azure AD identity cache) and
    %LOCALAPPDATA%\\Microsoft\\OneAuth (OneAuth account cache)
    are in no exact set on any face.  Chosen as program, data
    or backup dir the files scatter into trees holding sign-in
    tokens for every Microsoft/work account, and a registered/
    marker dir pointing at one is offered for recursive
    deletion (ISS DelTree / NSI RMDir /r) of every token and
    identity cache, forcing re-login everywhere.  Reject
    exactly, zero-change, on all faces and never offer for
    deletion; dedicated subdirs (TokenBroker\\JarvisData,
    OneAuth\\JarvisData) and ordinary same-name dirs
    (D:\\TokenBroker, D:\\OneAuth) stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十六批 C" in text, (
            f"{face} 身份令牌缓存根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\microsoft\\tokenbroker",
        "c:\\users\\u\\appdata\\local\\microsoft\\identitycache",
        "c:\\users\\u\\appdata\\local\\microsoft\\oneauth",
    )

    def is_token_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_token_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\TokenBroker")
    assert is_token_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\identitycache\\")
    assert is_token_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\OneAuth")
    assert not is_token_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\TokenBroker"
        "\\JarvisData")
    assert not is_token_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\OneAuth\\JarvisData")
    assert not is_token_root("D:\\TokenBroker")
    assert not is_token_root("D:\\OneAuth")
    # ISS: both predicates gain the token cache roots exact.
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Microsoft\\TokenBroker"),
        ("{localappdata}", "Microsoft\\IdentityCache"),
        ("{localappdata}", "Microsoft\\OneAuth"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺身份令牌缓存根 {const} {leaf}")
        assert "身份令牌缓存根" in pred, (
            f"ISS {label}身份令牌缓存根未登记口径")
    # PS1: both asserts reject the same roots exact.
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Microsoft\\TokenBroker"),
        ("LOCALAPPDATA", "Microsoft\\IdentityCache"),
        ("LOCALAPPDATA", "Microsoft\\OneAuth"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert (f'Join-Path $env:{env} "{leaf}"'
                    in pred), (
                f"PS1 {label}危险根集缺身份令牌缓存根 {env} {leaf}，"
                "文件散落登录令牌缓存树")
        assert "身份令牌缓存根" in pred, (
            f"PS1 {label}身份令牌缓存根未登记口径")
    # NSI: shared-root exact macro gains the roots
    # ($R4=LOCALAPPDATA, read in earlier blocks) before any
    # recursive delete; /DATA= /BACKUPS= share PS1 preflight.
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十六批 C" in macro, (
        "NSI 身份令牌缓存根宏未登记三面口径")
    nsi_roots = (
        ("$R4", "Microsoft\\TokenBroker"),
        ("$R4", "Microsoft\\IdentityCache"),
        ("$R4", "Microsoft\\OneAuth"),
    )
    for reg, leaf in nsi_roots:
        assert f'"{reg}\\{leaf}"' in macro, (
            f"NSI 身份令牌缓存根宏缺缓存根 {reg} {leaf}")
    assert "身份令牌缓存根" in macro, (
        "NSI 身份令牌缓存根未登记口径")
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard, (
        "NSI 程序目录护栏未拒身份令牌缓存根，卸载删树护栏可绕")
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer, (
        "NSI 卸载删数据未拒身份令牌缓存根")
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"'), (
        "NSI 身份令牌缓存根护栏不在递归删之前")
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，身份令牌缓存根数据目录被绕过")



def test_shared_service_data_roots_rejected_all_faces() -> None:
    """157C: shared service data roots rejected all faces.

    %ProgramData%\\Microsoft\\Ngc (Hello PIN container),
    %ProgramData%\\Microsoft\\Windows Defender (definitions/
    quarantine) and %ProgramData%\\Microsoft\\Search (search
    index) are in no exact set on any face.  Chosen as program,
    data or backup dir, recursive deletion removes the PIN
    container, quarantine samples and search index.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十七批 C" in text, (
            f"{face} 全用户系统服务数据根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\ngc",
        "c:\\programdata\\microsoft\\windows defender",
        "c:\\programdata\\microsoft\\search",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Microsoft\\Ngc")
    assert is_root("c:\\programdata\\microsoft\\windows defender\\")
    assert is_root("C:\\ProgramData\\Microsoft\\Search")
    assert not is_root("C:\\ProgramData\\Microsoft\\Ngc\\JarvisData")
    assert not is_root("C:\\ProgramData\\Microsoft\\Search\\JarvisData")
    assert not is_root("D:\\Ngc")
    assert not is_root("D:\\Search")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Ngc"),
        ("{commonappdata}", "Microsoft\\Windows Defender"),
        ("{commonappdata}", "Microsoft\\Search"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺服务数据根 {const} {leaf}")
        assert "全用户系统服务数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Ngc"),
        ("ProgramData", "Microsoft\\Windows Defender"),
        ("ProgramData", "Microsoft\\Search"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺服务数据根 {env} {leaf}")
        assert "全用户系统服务数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十七批 C" in macro
    for leaf in ("Microsoft\\Ngc", "Microsoft\\Windows Defender",
                 "Microsoft\\Search"):
        assert f'"$R7\\{leaf}"' in macro, (
            f"NSI 服务数据根宏缺 {leaf}")
    assert "全用户系统服务数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200]



def test_windows_update_orchestration_roots_rejected_all_faces() -> None:
    """158C: Windows Update orchestration roots rejected all faces.

    %ProgramData%\\USOShared (update orchestration shared state),
    %ProgramData%\\USOPrivate (update store) and
    %ProgramData%\\Microsoft\\Network\\Downloader (BITS transfer
    queue) are in no exact set on any face.  Chosen as program,
    data or backup dir, recursive deletion removes update
    orchestration state, downloaded update store and the BITS
    queue, breaking Windows Update and background downloads.
    Reject exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十八批 C" in text, (
            f"{face} Windows更新编排/下载队列根处未登记三面口径")
    roots = (
        "c:\\programdata\\usoshared",
        "c:\\programdata\\usoprivate",
        "c:\\programdata\\microsoft\\network\\downloader",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\USOShared")
    assert is_root("c:\\programdata\\usoprivate\\")
    assert is_root("C:\\ProgramData\\Microsoft\\Network\\Downloader")
    assert not is_root("C:\\ProgramData\\USOShared\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Network\\Downloader\\JarvisData")
    assert not is_root("D:\\USOShared")
    assert not is_root("D:\\Downloader")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "USOShared"),
        ("{commonappdata}", "USOPrivate"),
        ("{commonappdata}", "Microsoft\\Network\\Downloader"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺更新编排根 {const} {leaf}")
        assert "Windows更新编排/下载队列根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "USOShared"),
        ("ProgramData", "USOPrivate"),
        ("ProgramData", "Microsoft\\Network\\Downloader"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺更新编排根 {env} {leaf}")
        assert "Windows更新编排/下载队列根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十八批 C" in macro
    for leaf in ("USOShared", "USOPrivate",
                 "Microsoft\\Network\\Downloader"):
        assert f'"$R7\\{leaf}"' in macro, (
            f"NSI 更新编排根宏缺 {leaf}")
    assert "Windows更新编排/下载队列根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，更新编排根数据目录被绕过")


def test_network_profile_roots_rejected_all_faces() -> None:
    """159C: network connectivity profile roots rejected all faces.

    %ProgramData%\\Microsoft\\Wlansvc (WLAN AutoConfig profiles),
    %ProgramData%\\Microsoft\\WwanSvc (WWAN mobile broadband
    profiles), %ProgramData%\\Microsoft\\Network\\Connections
    (all-users RAS/VPN phonebook) and
    %APPDATA%\\Microsoft\\Network\\Connections (per-user RAS/VPN
    phonebook) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes saved
    Wi-Fi/mobile-broadband profiles and RAS/VPN phonebooks,
    breaking network connectivity.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百五十九批 C" in text, (
            f"{face} 网络连接配置文件根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\wlansvc",
        "c:\\programdata\\microsoft\\wwansvc",
        "c:\\programdata\\microsoft\\network\\connections",
        "c:\\users\\u\\appdata\\roaming\\microsoft\\network\\connections",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Microsoft\\Wlansvc")
    assert is_root("c:\\programdata\\microsoft\\wwansvc\\")
    assert is_root("C:\\ProgramData\\Microsoft\\Network\\Connections")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Network\\Connections")
    assert not is_root("C:\\ProgramData\\Microsoft\\Wlansvc\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Network\\Connections\\JarvisData")
    assert not is_root("D:\\Wlansvc")
    assert not is_root("D:\\Connections")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Wlansvc"),
        ("{commonappdata}", "Microsoft\\WwanSvc"),
        ("{commonappdata}", "Microsoft\\Network\\Connections"),
        ("{userappdata}", "Microsoft\\Network\\Connections"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺网络连接配置文件根 {const} {leaf}")
        assert "网络连接配置文件根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Wlansvc"),
        ("ProgramData", "Microsoft\\WwanSvc"),
        ("ProgramData", "Microsoft\\Network\\Connections"),
        ("APPDATA", "Microsoft\\Network\\Connections"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺网络连接配置文件根 {env} {leaf}")
        assert "网络连接配置文件根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百五十九批 C" in macro
    for var, leaf in (("$R7", "Microsoft\\Wlansvc"),
                      ("$R7", "Microsoft\\WwanSvc"),
                      ("$R7", "Microsoft\\Network\\Connections"),
                      ("$R3", "Microsoft\\Network\\Connections")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 网络连接配置文件根宏缺 {var} {leaf}")
    assert "网络连接配置文件根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，网络连接配置文件根数据目录被绕过")


def test_system_state_database_roots_rejected_all_faces() -> None:
    """160C: Windows system state database roots rejected all faces.

    %ProgramData%\\Microsoft\\Windows\\AppRepository (app
    deployment StateRepository), %ProgramData%\\Microsoft\\
    Windows\\CapabilityAccessManager (privacy capability consent
    database), %LOCALAPPDATA%\\Microsoft\\Windows\\CloudStore
    (shell/settings CloudStore) and
    %LOCALAPPDATA%\\ConnectedDevicesPlatform (activity history /
    Connected Devices Platform cache) are in no exact set on any
    face.  Chosen as program, data or backup dir, recursive
    deletion removes app deployment state, capability consent
    records, shell settings state and activity history, breaking
    Store/app deployment and privacy consent state.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十批 C" in text, (
            f"{face} 系统状态数据库根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\windows\\apprepository",
        "c:\\programdata\\microsoft\\windows\\capabilityaccessmanager",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\cloudstore",
        "c:\\users\\u\\appdata\\local\\connecteddevicesplatform",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Microsoft\\Windows\\AppRepository")
    assert is_root(
        "c:\\programdata\\microsoft\\windows\\capabilityaccessmanager\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\CloudStore")
    assert is_root("C:\\Users\\u\\AppData\\Local\\ConnectedDevicesPlatform")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\AppRepository\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\ConnectedDevicesPlatform\\JarvisData")
    assert not is_root("D:\\AppRepository")
    assert not is_root("D:\\CloudStore")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Windows\\AppRepository"),
        ("{commonappdata}", "Microsoft\\Windows\\CapabilityAccessManager"),
        ("{localappdata}", "Microsoft\\Windows\\CloudStore"),
        ("{localappdata}", "ConnectedDevicesPlatform"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺系统状态数据库根 {const} {leaf}")
        assert "系统状态数据库根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Windows\\AppRepository"),
        ("ProgramData", "Microsoft\\Windows\\CapabilityAccessManager"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\CloudStore"),
        ("LOCALAPPDATA", "ConnectedDevicesPlatform"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺系统状态数据库根 {env} {leaf}")
        assert "系统状态数据库根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十批 C" in macro
    for var, leaf in (("$R7", "Microsoft\\Windows\\AppRepository"),
                      ("$R7",
                       "Microsoft\\Windows\\CapabilityAccessManager"),
                      ("$R4", "Microsoft\\Windows\\CloudStore"),
                      ("$R4", "ConnectedDevicesPlatform")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 系统状态数据库根宏缺 {var} {leaf}")
    assert "系统状态数据库根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，系统状态数据库根数据目录被绕过")


def test_system_delivery_security_roots_rejected_all_faces() -> None:
    """161C: Windows delivery/security state roots rejected all faces.

    %ProgramData%\\Microsoft\\Windows\\DeliveryOptimization
    (Delivery Optimization update cache),
    %ProgramData%\\Microsoft\\Provisioning (provisioning
    packages), %ProgramData%\\Microsoft\\Diagnosis (diagnostic
    data / DiagTrack ETL logs) and
    %ProgramData%\\Microsoft\\Windows Security (Windows Security
    centre state) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes the
    update delivery cache, applied provisioning packages,
    diagnostic data and security-centre state, breaking update
    delivery, device provisioning and security status.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十一批 C" in text, (
            f"{face} 系统交付与安全状态根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\windows\\deliveryoptimization",
        "c:\\programdata\\microsoft\\provisioning",
        "c:\\programdata\\microsoft\\diagnosis",
        "c:\\programdata\\microsoft\\windows security",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\DeliveryOptimization")
    assert is_root("c:\\programdata\\microsoft\\provisioning\\")
    assert is_root("C:\\ProgramData\\Microsoft\\Diagnosis")
    assert is_root("C:\\ProgramData\\Microsoft\\Windows Security")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\DeliveryOptimization"
        "\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows Security\\JarvisData")
    assert not is_root("D:\\DeliveryOptimization")
    assert not is_root("D:\\Provisioning")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Windows\\DeliveryOptimization"),
        ("{commonappdata}", "Microsoft\\Provisioning"),
        ("{commonappdata}", "Microsoft\\Diagnosis"),
        ("{commonappdata}", "Microsoft\\Windows Security"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺系统交付与安全状态根 "
                f"{const} {leaf}")
        assert "系统交付与安全状态根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Windows\\DeliveryOptimization"),
        ("ProgramData", "Microsoft\\Provisioning"),
        ("ProgramData", "Microsoft\\Diagnosis"),
        ("ProgramData", "Microsoft\\Windows Security"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺系统交付与安全状态根 "
                f"{env} {leaf}")
        assert "系统交付与安全状态根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十一批 C" in macro
    for var, leaf in (
            ("$R7", "Microsoft\\Windows\\DeliveryOptimization"),
            ("$R7", "Microsoft\\Provisioning"),
            ("$R7", "Microsoft\\Diagnosis"),
            ("$R7", "Microsoft\\Windows Security")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 系统交付与安全状态根宏缺 {var} {leaf}")
    assert "系统交付与安全状态根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，系统交付与安全状态根数据目录被绕过")


def test_system_policy_device_roots_rejected_all_faces() -> None:
    """162C: Windows policy/device state roots rejected all faces.

    %ProgramData%\\Microsoft\\Group Policy (applied Group Policy
    cache), %ProgramData%\\Microsoft\\Windows\\Maps (offline maps),
    %ProgramData%\\Microsoft\\Windows\\DeviceMetadataStore (device
    metadata packages) and %ProgramData%\\Microsoft\\Windows\\
    Hyper-V (Hyper-V VM configuration) are in no exact set on any
    face.  Chosen as program, data or backup dir, recursive
    deletion removes applied policy, offline maps, device
    metadata and VM configuration, breaking policy application,
    maps, device presentation and virtualisation.  Reject exactly
    on all faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十二批 C" in text, (
            f"{face} 系统策略与设备状态根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\group policy",
        "c:\\programdata\\microsoft\\windows\\maps",
        "c:\\programdata\\microsoft\\windows\\devicemetadatastore",
        "c:\\programdata\\microsoft\\windows\\hyper-v",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Microsoft\\Group Policy")
    assert is_root("c:\\programdata\\microsoft\\windows\\maps\\")
    assert is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\DeviceMetadataStore")
    assert is_root("C:\\ProgramData\\Microsoft\\Windows\\Hyper-V")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Group Policy\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\Hyper-V\\JarvisData")
    assert not is_root("D:\\Group Policy")
    assert not is_root("D:\\Maps")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Group Policy"),
        ("{commonappdata}", "Microsoft\\Windows\\Maps"),
        ("{commonappdata}", "Microsoft\\Windows\\DeviceMetadataStore"),
        ("{commonappdata}", "Microsoft\\Windows\\Hyper-V"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺系统策略与设备状态根 "
                f"{const} {leaf}")
        assert "系统策略与设备状态根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Group Policy"),
        ("ProgramData", "Microsoft\\Windows\\Maps"),
        ("ProgramData", "Microsoft\\Windows\\DeviceMetadataStore"),
        ("ProgramData", "Microsoft\\Windows\\Hyper-V"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺系统策略与设备状态根 "
                f"{env} {leaf}")
        assert "系统策略与设备状态根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十二批 C" in macro
    for var, leaf in (
            ("$R7", "Microsoft\\Group Policy"),
            ("$R7", "Microsoft\\Windows\\Maps"),
            ("$R7", "Microsoft\\Windows\\DeviceMetadataStore"),
            ("$R7", "Microsoft\\Windows\\Hyper-V")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 系统策略与设备状态根宏缺 {var} {leaf}")
    assert "系统策略与设备状态根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，系统策略与设备状态根数据目录被绕过")


def test_system_container_shell_content_roots_rejected_all_faces() -> None:
    """163C: Windows container/shell content roots rejected all faces.

    %ProgramData%\\Microsoft\\Windows\\Containers (Windows container
    and Sandbox base images/state), %ProgramData%\\Microsoft\\
    Windows\\GameExplorer (Games Explorer metadata/art),
    %ProgramData%\\Microsoft\\Windows\\Ringtones (system ringtones)
    and %ProgramData%\\Microsoft\\Windows\\RetailDemo (retail demo
    content/state) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes
    container images/state, game metadata, system ringtones and
    retail demo content, breaking container/Sandbox, Games
    Explorer, ringtone and retail demo state.  Reject exactly on
    all faces; dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十三批 C" in text, (
            f"{face} 系统容器与外壳内容根处未登记三面口径")
    roots = (
        "c:\\programdata\\microsoft\\windows\\containers",
        "c:\\programdata\\microsoft\\windows\\gameexplorer",
        "c:\\programdata\\microsoft\\windows\\ringtones",
        "c:\\programdata\\microsoft\\windows\\retaildemo",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Microsoft\\Windows\\Containers")
    assert is_root("c:\\programdata\\microsoft\\windows\\gameexplorer\\")
    assert is_root("C:\\ProgramData\\Microsoft\\Windows\\Ringtones")
    assert is_root("C:\\ProgramData\\Microsoft\\Windows\\RetailDemo")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\Containers\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Microsoft\\Windows\\Ringtones\\JarvisData")
    assert not is_root("D:\\Containers")
    assert not is_root("D:\\Ringtones")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Microsoft\\Windows\\Containers"),
        ("{commonappdata}", "Microsoft\\Windows\\GameExplorer"),
        ("{commonappdata}", "Microsoft\\Windows\\Ringtones"),
        ("{commonappdata}", "Microsoft\\Windows\\RetailDemo"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺系统容器与外壳内容根 "
                f"{const} {leaf}")
        assert "系统容器与外壳内容根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Microsoft\\Windows\\Containers"),
        ("ProgramData", "Microsoft\\Windows\\GameExplorer"),
        ("ProgramData", "Microsoft\\Windows\\Ringtones"),
        ("ProgramData", "Microsoft\\Windows\\RetailDemo"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺系统容器与外壳内容根 "
                f"{env} {leaf}")
        assert "系统容器与外壳内容根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十三批 C" in macro
    for var, leaf in (
            ("$R7", "Microsoft\\Windows\\Containers"),
            ("$R7", "Microsoft\\Windows\\GameExplorer"),
            ("$R7", "Microsoft\\Windows\\Ringtones"),
            ("$R7", "Microsoft\\Windows\\RetailDemo")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 系统容器与外壳内容根宏缺 {var} {leaf}")
    assert "系统容器与外壳内容根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，系统容器与外壳内容根数据目录被绕过")


def test_per_user_shell_state_roots_rejected_all_faces() -> None:
    """164C: per-user shell state roots rejected all faces.

    %LOCALAPPDATA%\\Microsoft\\Windows\\Fonts (per-user fonts),
    %LOCALAPPDATA%\\Microsoft\\Windows\\Notifications (toast
    notification database), %LOCALAPPDATA%\\Microsoft\\Windows\\
    Clipboard (clipboard history) and %LOCALAPPDATA%\\Microsoft\\
    Windows\\Themes (per-user themes) are in no exact set on any
    face.  Chosen as program, data or backup dir, recursive
    deletion removes per-user fonts, notification history,
    clipboard history and themes, breaking font, notification,
    clipboard and theme state.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十四批 C" in text, (
            f"{face} 每用户外壳状态根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\fonts",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\notifications",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\clipboard",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\themes",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Fonts")
    assert is_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\notifications\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Clipboard")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Themes")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Fonts\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Themes\\JarvisData")
    assert not is_root("D:\\Fonts")
    assert not is_root("D:\\Themes")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Microsoft\\Windows\\Fonts"),
        ("{localappdata}", "Microsoft\\Windows\\Notifications"),
        ("{localappdata}", "Microsoft\\Windows\\Clipboard"),
        ("{localappdata}", "Microsoft\\Windows\\Themes"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺每用户外壳状态根 "
                f"{const} {leaf}")
        assert "每用户外壳状态根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Microsoft\\Windows\\Fonts"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\Notifications"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\Clipboard"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\Themes"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺每用户外壳状态根 "
                f"{env} {leaf}")
        assert "每用户外壳状态根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十四批 C" in macro
    for var, leaf in (
            ("$R4", "Microsoft\\Windows\\Fonts"),
            ("$R4", "Microsoft\\Windows\\Notifications"),
            ("$R4", "Microsoft\\Windows\\Clipboard"),
            ("$R4", "Microsoft\\Windows\\Themes")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 每用户外壳状态根宏缺 {var} {leaf}")
    assert "每用户外壳状态根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，每用户外壳状态根数据目录被绕过")


def test_per_user_shell_library_account_sync_roots_rejected_all_faces() -> None:
    """165C: per-user shell library/account/sync roots rejected all faces.

    %APPDATA%\\Microsoft\\Windows\\Libraries (library definitions),
    %APPDATA%\\Microsoft\\Windows\\AccountPictures (account
    pictures), %LOCALAPPDATA%\\Microsoft\\Windows\\SettingSync
    (settings sync state) and %LOCALAPPDATA%\\Microsoft\\Windows\\
    Application Shortcuts (application shortcuts) are in no exact
    set on any face.  Chosen as program, data or backup dir,
    recursive deletion removes library definitions, account
    pictures, settings sync state and application shortcuts,
    breaking library, account picture, sync and shortcut state.
    Reject exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十五批 C" in text, (
            f"{face} 每用户外壳库与账户同步根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft\\windows\\libraries",
        "c:\\users\\u\\appdata\\roaming\\microsoft\\windows\\accountpictures",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\settingsync",
        "c:\\users\\u\\appdata\\local\\microsoft\\windows\\application shortcuts",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Windows\\Libraries")
    assert is_root(
        "c:\\users\\u\\appdata\\roaming\\microsoft\\windows\\accountpictures\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\SettingSync")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\"
        "Application Shortcuts")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Windows\\"
        "Libraries\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\"
        "SettingSync\\JarvisData")
    assert not is_root("D:\\Libraries")
    assert not is_root("D:\\SettingSync")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Microsoft\\Windows\\Libraries"),
        ("{userappdata}", "Microsoft\\Windows\\AccountPictures"),
        ("{localappdata}", "Microsoft\\Windows\\SettingSync"),
        ("{localappdata}", "Microsoft\\Windows\\Application Shortcuts"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺每用户外壳库与账户同步根 "
                f"{const} {leaf}")
        assert "每用户外壳库与账户同步根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Microsoft\\Windows\\Libraries"),
        ("APPDATA", "Microsoft\\Windows\\AccountPictures"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\SettingSync"),
        ("LOCALAPPDATA", "Microsoft\\Windows\\Application Shortcuts"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺每用户外壳库与账户同步根 "
                f"{env} {leaf}")
        assert "每用户外壳库与账户同步根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十五批 C" in macro
    for var, leaf in (
            ("$R3", "Microsoft\\Windows\\Libraries"),
            ("$R3", "Microsoft\\Windows\\AccountPictures"),
            ("$R4", "Microsoft\\Windows\\SettingSync"),
            ("$R4", "Microsoft\\Windows\\Application Shortcuts")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 每用户外壳库与账户同步根宏缺 {var} {leaf}")
    assert "每用户外壳库与账户同步根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，每用户外壳库与账户同步根数据目录被绕过")


def test_browser_profile_roots_rejected_all_faces() -> None:
    """166C: browser profile roots rejected on all faces.

    %LOCALAPPDATA%\\Microsoft\\Edge\\User Data (all Edge
    profiles), %LOCALAPPDATA%\\Google\\Chrome\\User Data (all
    Chrome profiles), %APPDATA%\\Mozilla\\Firefox\\Profiles
    (Firefox roaming profiles) and %LOCALAPPDATA%\\Mozilla\\
    Firefox\\Profiles (Firefox local cache profiles) are in no
    exact set on any face.  Chosen as program, data or backup
    dir, recursive deletion removes every browser profile,
    saved passwords, history and sessions.  Reject exactly on
    all faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十六批 C" in text, (
            f"{face} 浏览器配置文件根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\microsoft\\edge\\user data",
        "c:\\users\\u\\appdata\\local\\google\\chrome\\user data",
        "c:\\users\\u\\appdata\\roaming\\mozilla\\firefox\\profiles",
        "c:\\users\\u\\appdata\\local\\mozilla\\firefox\\profiles",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Edge\\User Data")
    assert is_root(
        "c:\\users\\u\\appdata\\local\\google\\chrome\\user data\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Mozilla\\Firefox\\Profiles")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Mozilla\\Firefox\\Profiles")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Microsoft\\Edge\\"
        "User Data\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Mozilla\\Firefox\\"
        "Profiles\\JarvisData")
    assert not is_root("D:\\User Data")
    assert not is_root("D:\\Profiles")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Microsoft\\Edge\\User Data"),
        ("{localappdata}", "Google\\Chrome\\User Data"),
        ("{userappdata}", "Mozilla\\Firefox\\Profiles"),
        ("{localappdata}", "Mozilla\\Firefox\\Profiles"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺浏览器配置文件根 "
                f"{const} {leaf}")
        assert "浏览器配置文件根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Microsoft\\Edge\\User Data"),
        ("LOCALAPPDATA", "Google\\Chrome\\User Data"),
        ("APPDATA", "Mozilla\\Firefox\\Profiles"),
        ("LOCALAPPDATA", "Mozilla\\Firefox\\Profiles"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺浏览器配置文件根 "
                f"{env} {leaf}")
        assert "浏览器配置文件根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十六批 C" in macro
    for var, leaf in (
            ("$R4", "Microsoft\\Edge\\User Data"),
            ("$R4", "Google\\Chrome\\User Data"),
            ("$R3", "Mozilla\\Firefox\\Profiles"),
            ("$R4", "Mozilla\\Firefox\\Profiles")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 浏览器配置文件根宏缺 {var} {leaf}")
    assert "浏览器配置文件根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，浏览器配置文件根数据目录被绕过")


def test_mail_client_profile_roots_rejected_all_faces() -> None:
    """167C: mail client profile roots rejected on all faces.

    %APPDATA%\\Microsoft\\Outlook (Outlook roaming profile,
    signatures and rules), %LOCALAPPDATA%\\Microsoft\\Outlook
    (Outlook local OST/PST data files), %APPDATA%\\Thunderbird\\
    Profiles (Thunderbird roaming profiles) and
    %LOCALAPPDATA%\\Thunderbird\\Profiles (Thunderbird local
    cache profiles) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes
    every mail account profile, local mail data and address
    books.  Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十七批 C" in text, (
            f"{face} 邮件客户端配置文件根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft\\outlook",
        "c:\\users\\u\\appdata\\local\\microsoft\\outlook",
        "c:\\users\\u\\appdata\\roaming\\thunderbird\\profiles",
        "c:\\users\\u\\appdata\\local\\thunderbird\\profiles",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Outlook")
    assert is_root(
        "c:\\users\\u\\appdata\\local\\microsoft\\outlook\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Thunderbird\\Profiles")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Thunderbird\\Profiles")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Outlook\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Thunderbird\\Profiles\\"
        "JarvisData")
    assert not is_root("D:\\Outlook")
    assert not is_root("D:\\Profiles")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Microsoft\\Outlook"),
        ("{localappdata}", "Microsoft\\Outlook"),
        ("{userappdata}", "Thunderbird\\Profiles"),
        ("{localappdata}", "Thunderbird\\Profiles"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺邮件客户端配置文件根 "
                f"{const} {leaf}")
        assert "邮件客户端配置文件根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Microsoft\\Outlook"),
        ("LOCALAPPDATA", "Microsoft\\Outlook"),
        ("APPDATA", "Thunderbird\\Profiles"),
        ("LOCALAPPDATA", "Thunderbird\\Profiles"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺邮件客户端配置文件根 "
                f"{env} {leaf}")
        assert "邮件客户端配置文件根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十七批 C" in macro
    for var, leaf in (
            ("$R3", "Microsoft\\Outlook"),
            ("$R4", "Microsoft\\Outlook"),
            ("$R3", "Thunderbird\\Profiles"),
            ("$R4", "Thunderbird\\Profiles")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 邮件客户端配置文件根宏缺 {var} {leaf}")
    assert "邮件客户端配置文件根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，邮件客户端配置文件根数据目录被绕过")



def test_chat_client_profile_roots_rejected_all_faces() -> None:
    """168C: chat/collaboration client profile roots rejected.

    %APPDATA%\\Microsoft\\Teams (classic Teams roaming profile
    and local cache), %APPDATA%\\Slack (Slack workspace config
    and cache), %APPDATA%\\discord (Discord account config and
    cache) and %APPDATA%\\Zoom (Zoom meeting config and
    recording settings) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive deletion
    removes every collaboration account profile, chat cache
    and meeting setting.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十八批 C" in text, (
            f"{face} 即时通讯/协作客户端配置文件根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\microsoft\\teams",
        "c:\\users\\u\\appdata\\roaming\\slack",
        "c:\\users\\u\\appdata\\roaming\\discord",
        "c:\\users\\u\\appdata\\roaming\\zoom",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Teams")
    assert is_root(
        "c:\\users\\u\\appdata\\roaming\\slack\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\discord")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Zoom")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Microsoft\\Teams\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Slack\\JarvisData")
    assert not is_root("D:\\Teams")
    assert not is_root("D:\\Slack")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Microsoft\\Teams"),
        ("{userappdata}", "Slack"),
        ("{userappdata}", "discord"),
        ("{userappdata}", "Zoom"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺即时通讯/协作客户端配置文件根 "
                f"{const} {leaf}")
        assert "即时通讯/协作客户端配置文件根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Microsoft\\Teams"),
        ("APPDATA", "Slack"),
        ("APPDATA", "discord"),
        ("APPDATA", "Zoom"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺即时通讯/协作客户端配置文件根 "
                f"{env} {leaf}")
        assert "即时通讯/协作客户端配置文件根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十八批 C" in macro
    for var, leaf in (
            ("$R3", "Microsoft\\Teams"),
            ("$R3", "Slack"),
            ("$R3", "discord"),
            ("$R3", "Zoom")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 即时通讯/协作客户端配置文件根宏缺 {var} {leaf}")
    assert "即时通讯/协作客户端配置文件根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，即时通讯/协作客户端配置文件根"
        "数据目录被绕过")



def test_dev_tool_profile_roots_rejected_all_faces() -> None:
    """169C: developer IDE/editor profile roots rejected.

    %APPDATA%\\Code (VS Code user settings, workspace storage
    and extension state), %APPDATA%\\Cursor (Cursor editor
    profile and workspace state), %APPDATA%\\JetBrains
    (JetBrains IDE roaming configuration) and
    %LOCALAPPDATA%\\JetBrains (JetBrains local caches and
    indexes) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes
    every editor/IDE profile, workspace state and index.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百六十九批 C" in text, (
            f"{face} 开发工具/IDE 配置文件根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\code",
        "c:\\users\\u\\appdata\\roaming\\cursor",
        "c:\\users\\u\\appdata\\roaming\\jetbrains",
        "c:\\users\\u\\appdata\\local\\jetbrains",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Code")
    assert is_root("c:\\users\\u\\appdata\\roaming\\cursor\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\JetBrains")
    assert is_root("C:\\Users\\u\\AppData\\Local\\JetBrains")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Code\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\JetBrains\\JarvisData")
    assert not is_root("D:\\Code")
    assert not is_root("D:\\JetBrains")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Code"),
        ("{userappdata}", "Cursor"),
        ("{userappdata}", "JetBrains"),
        ("{localappdata}", "JetBrains"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺开发工具/IDE 配置文件根 "
                f"{const} {leaf}")
        assert "开发工具/IDE 配置文件根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Code"),
        ("APPDATA", "Cursor"),
        ("APPDATA", "JetBrains"),
        ("LOCALAPPDATA", "JetBrains"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺开发工具/IDE 配置文件根 "
                f"{env} {leaf}")
        assert "开发工具/IDE 配置文件根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百六十九批 C" in macro
    for var, leaf in (
            ("$R3", "Code"),
            ("$R3", "Cursor"),
            ("$R3", "JetBrains"),
            ("$R4", "JetBrains")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 开发工具/IDE 配置文件根宏缺 {var} {leaf}")
    assert "开发工具/IDE 配置文件根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，开发工具/IDE 配置文件根"
        "数据目录被绕过")


def test_password_manager_vault_roots_rejected_all_faces() -> None:
    """170C: password manager vault roots rejected all faces.

    %LOCALAPPDATA%\\1Password (local vault database),
    %APPDATA%\\1Password (app settings), %APPDATA%\\Bitwarden
    (data.json vault) and %APPDATA%\\KeePassXC (keepassxc.ini
    configuration with recent database and key file
    references) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion removes
    the local password vault and unlock configuration, with
    no credential recovery.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十批 C" in text, (
            f"{face} 密码管理器保险库根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\1password",
        "c:\\users\\u\\appdata\\roaming\\1password",
        "c:\\users\\u\\appdata\\roaming\\bitwarden",
        "c:\\users\\u\\appdata\\roaming\\keepassxc",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Local\\1Password")
    assert is_root("c:\\users\\u\\appdata\\roaming\\1password\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Bitwarden")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\KeePassXC")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\1Password\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Bitwarden\\JarvisData")
    assert not is_root("D:\\1Password")
    assert not is_root("D:\\KeePassXC")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "1Password"),
        ("{userappdata}", "1Password"),
        ("{userappdata}", "Bitwarden"),
        ("{userappdata}", "KeePassXC"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺密码管理器保险库根 "
                f"{const} {leaf}")
        assert "密码管理器保险库根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "1Password"),
        ("APPDATA", "1Password"),
        ("APPDATA", "Bitwarden"),
        ("APPDATA", "KeePassXC"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺密码管理器保险库根 "
                f"{env} {leaf}")
        assert "密码管理器保险库根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十批 C" in macro
    for var, leaf in (
            ("$R4", "1Password"),
            ("$R3", "1Password"),
            ("$R3", "Bitwarden"),
            ("$R3", "KeePassXC")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 密码管理器保险库根宏缺 {var} {leaf}")
    assert "密码管理器保险库根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，密码管理器保险库根"
        "数据目录被绕过")


def test_dev_credential_roots_rejected_all_faces() -> None:
    """171C: developer credential roots rejected all faces.

    %USERPROFILE%\\.ssh (OpenSSH private keys, config and
    known_hosts), %APPDATA%\\gnupg (GnuPG/Gpg4win private
    keys and trust database), %USERPROFILE%\\.aws (AWS
    config and credentials) and %USERPROFILE%\\.kube
    (kubeconfig cluster credentials and tokens) are in no
    exact set on any face.  Chosen as program, data or
    backup dir, recursive deletion removes SSH/GPG private
    keys and cloud/cluster credentials, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十一批 C" in text, (
            f"{face} 开发凭证根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.ssh",
        "c:\\users\\u\\appdata\\roaming\\gnupg",
        "c:\\users\\u\\.aws",
        "c:\\users\\u\\.kube",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.ssh")
    assert is_root("c:\\users\\u\\appdata\\roaming\\gnupg\\")
    assert is_root("C:\\Users\\u\\.aws")
    assert is_root("C:\\Users\\u\\.kube")
    assert not is_root("C:\\Users\\u\\.ssh\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\gnupg\\JarvisData")
    assert not is_root("D:\\.ssh")
    assert not is_root("D:\\.kube")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".ssh"),
        ("{userappdata}", "gnupg"),
        ("{%USERPROFILE}", ".aws"),
        ("{%USERPROFILE}", ".kube"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺开发凭证根 "
                f"{const} {leaf}")
        assert "开发凭证根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".ssh"),
        ("APPDATA", "gnupg"),
        ("USERPROFILE", ".aws"),
        ("USERPROFILE", ".kube"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺开发凭证根 "
                f"{env} {leaf}")
        assert "开发凭证根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十一批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".ssh"),
            ("$R3", "gnupg"),
            ("$PROFILE", ".aws"),
            ("$PROFILE", ".kube")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 开发凭证根宏缺 {var} {leaf}")
    assert "开发凭证根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，开发凭证根"
        "数据目录被绕过")


def test_cloud_container_credential_roots_rejected_all_faces() -> None:
    """172C: cloud/container credential roots rejected all faces.

    %USERPROFILE%\\.azure (Azure CLI profile, MSAL token
    cache and service-principal entries), %APPDATA%\\gcloud
    (Google Cloud CLI configurations, credentials and ADC),
    %USERPROFILE%\\.docker (Docker config.json registry auth
    and credential-helper settings) and
    %APPDATA%\\terraform.d (Terraform credentials.tfrc.json
    HCP/Terraform Enterprise tokens and plugins) are in no
    exact set on any face.  Chosen as program, data or
    backup dir, recursive deletion removes cloud, registry
    and infrastructure tokens, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十二批 C" in text, (
            f"{face} 云/容器凭证根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.azure",
        "c:\\users\\u\\appdata\\roaming\\gcloud",
        "c:\\users\\u\\.docker",
        "c:\\users\\u\\appdata\\roaming\\terraform.d",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.azure")
    assert is_root("c:\\users\\u\\appdata\\roaming\\gcloud\\")
    assert is_root("C:\\Users\\u\\.docker")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\terraform.d")
    assert not is_root("C:\\Users\\u\\.azure\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\gcloud\\JarvisData")
    assert not is_root("D:\\.docker")
    assert not is_root("D:\\terraform.d")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".azure"),
        ("{userappdata}", "gcloud"),
        ("{%USERPROFILE}", ".docker"),
        ("{userappdata}", "terraform.d"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺云/容器凭证根 "
                f"{const} {leaf}")
        assert "云/容器凭证根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".azure"),
        ("APPDATA", "gcloud"),
        ("USERPROFILE", ".docker"),
        ("APPDATA", "terraform.d"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺云/容器凭证根 "
                f"{env} {leaf}")
        assert "云/容器凭证根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十二批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".azure"),
            ("$R3", "gcloud"),
            ("$PROFILE", ".docker"),
            ("$R3", "terraform.d")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 云/容器凭证根宏缺 {var} {leaf}")
    assert "云/容器凭证根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，云/容器凭证根"
        "数据目录被绕过")


def test_package_registry_credential_roots_rejected_all_faces() -> None:
    """173C: package-registry credential roots rejected all faces.

    %APPDATA%\\GitHub CLI (gh hosts.yml/config.yml),
    %USERPROFILE%\\.cargo (Cargo credentials.toml registry
    tokens and bin), %USERPROFILE%\\.m2 (Maven settings.xml
    server credentials, settings-security.xml master
    password and local repository) and %APPDATA%\\NuGet
    (NuGet.Config package-source credentials) are in no
    exact set on any face.  Chosen as program, data or
    backup dir, recursive deletion removes registry and
    GitHub tokens, with no recovery.  Reject exactly on
    all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十三批 C" in text, (
            f"{face} 包注册表凭证根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\github cli",
        "c:\\users\\u\\.cargo",
        "c:\\users\\u\\.m2",
        "c:\\users\\u\\appdata\\roaming\\nuget",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GitHub CLI")
    assert is_root("C:\\Users\\u\\.cargo\\")
    assert is_root("C:\\Users\\u\\.m2")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\NuGet")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GitHub CLI\\JarvisData")
    assert not is_root("C:\\Users\\u\\.cargo\\JarvisData")
    assert not is_root("D:\\.m2")
    assert not is_root("D:\\NuGet")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "GitHub CLI"),
        ("{%USERPROFILE}", ".cargo"),
        ("{%USERPROFILE}", ".m2"),
        ("{userappdata}", "NuGet"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺包注册表凭证根 "
                f"{const} {leaf}")
        assert "包注册表凭证根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "GitHub CLI"),
        ("USERPROFILE", ".cargo"),
        ("USERPROFILE", ".m2"),
        ("APPDATA", "NuGet"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺包注册表凭证根 "
                f"{env} {leaf}")
        assert "包注册表凭证根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十三批 C" in macro
    for var, leaf in (
            ("$R3", "GitHub CLI"),
            ("$PROFILE", ".cargo"),
            ("$PROFILE", ".m2"),
            ("$R3", "NuGet")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 包注册表凭证根宏缺 {var} {leaf}")
    assert "包注册表凭证根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，包注册表凭证根"
        "数据目录被绕过")


def test_dev_toolchain_home_roots_rejected_all_faces() -> None:
    """174C: dev-toolchain home roots rejected on all faces.

    %USERPROFILE%\\.gradle (Gradle gradle.properties
    credentials/signing properties, wrapper distributions,
    caches and daemon state), %USERPROFILE%\\.nuget (NuGet
    global-packages folder and http-cache, distinct from the
    %APPDATA%\\NuGet config root rejected in 173C),
    %USERPROFILE%\\.rustup (rustup toolchains and
    settings.toml, distinct from .cargo) and
    %USERPROFILE%\\.android (adbkey private key,
    debug.keystore and AVDs) are in no exact set on any
    face.  Chosen as program, data or backup dir, recursive
    deletion removes toolchains, signing/adb keys and
    credential properties, with no recovery.  Reject exactly
    on all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十四批 C" in text, (
            f"{face} 开发工具链家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.gradle",
        "c:\\users\\u\\.nuget",
        "c:\\users\\u\\.rustup",
        "c:\\users\\u\\.android",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.gradle")
    assert is_root("C:\\Users\\u\\.nuget\\")
    assert is_root("C:\\Users\\u\\.rustup")
    assert is_root("C:\\Users\\u\\.android")
    assert not is_root("C:\\Users\\u\\.gradle\\JarvisData")
    assert not is_root("C:\\Users\\u\\.android\\JarvisData")
    assert not is_root("D:\\.nuget")
    assert not is_root("D:\\.rustup")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".gradle"),
        ("{%USERPROFILE}", ".nuget"),
        ("{%USERPROFILE}", ".rustup"),
        ("{%USERPROFILE}", ".android"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺开发工具链家目录根 "
                f"{const} {leaf}")
        assert "开发工具链家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".gradle"),
        ("USERPROFILE", ".nuget"),
        ("USERPROFILE", ".rustup"),
        ("USERPROFILE", ".android"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺开发工具链家目录根 "
                f"{env} {leaf}")
        assert "开发工具链家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十四批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".gradle"),
            ("$PROFILE", ".nuget"),
            ("$PROFILE", ".rustup"),
            ("$PROFILE", ".android")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 开发工具链家目录根宏缺 {var} {leaf}")
    assert "开发工具链家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，开发工具链家目录根"
        "数据目录被绕过")


def test_runtime_version_manager_roots_rejected_all_faces() -> None:
    """175C: runtime version-manager roots rejected on all faces.

    %USERPROFILE%\\.bun (Bun bin and install/cache global
    packages), %LOCALAPPDATA%\\Volta (Volta Windows home:
    tools/image Node/npm/yarn toolchains, bin shims and
    user default toolchain, distinct from the Unix ~/.volta),
    %USERPROFILE%\\.pyenv (pyenv-win pyenv-win/versions
    Python installs with bin/shims) and
    %USERPROFILE%\\.dotnet (.NET global tools under tools/
    and user-level .NET state) are in no exact set on any
    face.  Chosen as program, data or backup dir, recursive
    deletion removes runtimes, shims and global tools, with
    no recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十五批 C" in text, (
            f"{face} 运行时版本管理根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.bun",
        "c:\\users\\u\\appdata\\local\\volta",
        "c:\\users\\u\\.pyenv",
        "c:\\users\\u\\.dotnet",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.bun")
    assert is_root("C:\\Users\\u\\AppData\\Local\\Volta\\")
    assert is_root("C:\\Users\\u\\.pyenv")
    assert is_root("C:\\Users\\u\\.dotnet")
    assert not is_root("C:\\Users\\u\\.bun\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Volta\\JarvisData")
    assert not is_root("D:\\.pyenv")
    assert not is_root("D:\\.dotnet")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".bun"),
        ("{localappdata}", "Volta"),
        ("{%USERPROFILE}", ".pyenv"),
        ("{%USERPROFILE}", ".dotnet"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺运行时版本管理根 "
                f"{const} {leaf}")
        assert "运行时版本管理根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".bun"),
        ("LOCALAPPDATA", "Volta"),
        ("USERPROFILE", ".pyenv"),
        ("USERPROFILE", ".dotnet"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺运行时版本管理根 "
                f"{env} {leaf}")
        assert "运行时版本管理根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十五批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".bun"),
            ("$R4", "Volta"),
            ("$PROFILE", ".pyenv"),
            ("$PROFILE", ".dotnet")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 运行时版本管理根宏缺 {var} {leaf}")
    assert "运行时版本管理根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，运行时版本管理根"
        "数据目录被绕过")


def test_package_manager_global_home_roots_rejected_all_faces() -> None:
    """176C: package-manager global home roots rejected on all faces.

    %APPDATA%\\Composer (Composer home on Windows: auth.json
    repository credentials, global config and vendor/bin),
    %APPDATA%\\npm (npm Windows global prefix: node_modules
    global packages and command shims), %LOCALAPPDATA%\\pnpm
    (PNPM_HOME on Windows: pnpm itself, globally installed
    packages, shims and store) and %USERPROFILE%\\.gem
    (RubyGems credentials API keys and user gems) are in no
    exact set on any face.  Chosen as program, data or backup
    dir, recursive deletion removes global packages, shims
    and stored registry credentials, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十六批 C" in text, (
            f"{face} 包管理器全局家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\composer",
        "c:\\users\\u\\appdata\\roaming\\npm",
        "c:\\users\\u\\appdata\\local\\pnpm",
        "c:\\users\\u\\.gem",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Composer")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\npm\\")
    assert is_root("C:\\Users\\u\\AppData\\Local\\pnpm")
    assert is_root("C:\\Users\\u\\.gem")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Composer\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\pnpm\\JarvisData")
    assert not is_root("D:\\npm")
    assert not is_root("D:\\.gem")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Composer"),
        ("{userappdata}", "npm"),
        ("{localappdata}", "pnpm"),
        ("{%USERPROFILE}", ".gem"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺包管理器全局家目录根 "
                f"{const} {leaf}")
        assert "包管理器全局家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Composer"),
        ("APPDATA", "npm"),
        ("LOCALAPPDATA", "pnpm"),
        ("USERPROFILE", ".gem"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺包管理器全局家目录根 "
                f"{env} {leaf}")
        assert "包管理器全局家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十六批 C" in macro
    for var, leaf in (
            ("$R3", "Composer"),
            ("$R3", "npm"),
            ("$R4", "pnpm"),
            ("$PROFILE", ".gem")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 包管理器全局家目录根宏缺 {var} {leaf}")
    assert "包管理器全局家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，包管理器全局家目录根"
        "数据目录被绕过")


def test_ai_assistant_local_model_home_roots_rejected_all_faces() -> None:
    """177C: AI assistant / local model home roots rejected all faces.

    %USERPROFILE%\\.claude (Claude Code home: settings,
    session history, skills/plugins and sign-in state),
    %USERPROFILE%\\.codex (Codex home: config.toml,
    auth.json credentials, history and logs),
    %USERPROFILE%\\.cursor (Cursor user home: extensions
    and MCP config) and %USERPROFILE%\\.ollama (Ollama
    home: downloaded local model blobs and manifests) are
    in no exact set on any face.  Chosen as program, data
    or backup dir, recursive deletion removes sign-in
    state, session history, extensions and gigabytes of
    downloaded models, with no recovery.  Reject exactly
    on all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十七批 C" in text, (
            f"{face} AI助手与本地模型家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.claude",
        "c:\\users\\u\\.codex",
        "c:\\users\\u\\.cursor",
        "c:\\users\\u\\.ollama",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.claude")
    assert is_root("C:\\Users\\u\\.codex\\")
    assert is_root("C:\\Users\\u\\.cursor")
    assert is_root("C:\\Users\\u\\.ollama")
    assert not is_root("C:\\Users\\u\\.claude\\JarvisData")
    assert not is_root("C:\\Users\\u\\.ollama\\JarvisData")
    assert not is_root("D:\\.claude")
    assert not is_root("D:\\.ollama")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".claude"),
        ("{%USERPROFILE}", ".codex"),
        ("{%USERPROFILE}", ".cursor"),
        ("{%USERPROFILE}", ".ollama"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺AI助手与本地模型家目录根 "
                f"{const} {leaf}")
        assert "AI助手与本地模型家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".claude"),
        ("USERPROFILE", ".codex"),
        ("USERPROFILE", ".cursor"),
        ("USERPROFILE", ".ollama"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺AI助手与本地模型家目录根 "
                f"{env} {leaf}")
        assert "AI助手与本地模型家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十七批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".claude"),
            ("$PROFILE", ".codex"),
            ("$PROFILE", ".cursor"),
            ("$PROFILE", ".ollama")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI AI助手与本地模型家目录根宏缺 {var} {leaf}")
    assert "AI助手与本地模型家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，AI助手与本地模型家目录根"
        "数据目录被绕过")


def test_editor_extension_home_roots_rejected_all_faces() -> None:
    """178C: editor extension home roots rejected all faces.

    %USERPROFILE%\\.vscode (VS Code user home: installed
    extensions), %USERPROFILE%\\.windsurf (Windsurf user
    home: extensions), %USERPROFILE%\\.trae (Trae user
    home: extensions) and %USERPROFILE%\\.eclipse
    (Eclipse user home: p2 pool and plugins) are in no
    exact set on any face.  Chosen as program, data or
    backup dir, recursive deletion removes every
    installed extension and plugin, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十八批 C" in text, (
            f"{face} 编辑器扩展家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.vscode",
        "c:\\users\\u\\.windsurf",
        "c:\\users\\u\\.trae",
        "c:\\users\\u\\.eclipse",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.vscode")
    assert is_root("C:\\Users\\u\\.windsurf\\")
    assert is_root("C:\\Users\\u\\.trae")
    assert is_root("C:\\Users\\u\\.eclipse")
    assert not is_root("C:\\Users\\u\\.vscode\\JarvisData")
    assert not is_root("C:\\Users\\u\\.eclipse\\JarvisData")
    assert not is_root("D:\\.vscode")
    assert not is_root("D:\\.eclipse")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".vscode"),
        ("{%USERPROFILE}", ".windsurf"),
        ("{%USERPROFILE}", ".trae"),
        ("{%USERPROFILE}", ".eclipse"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺编辑器扩展家目录根 "
                f"{const} {leaf}")
        assert "编辑器扩展家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".vscode"),
        ("USERPROFILE", ".windsurf"),
        ("USERPROFILE", ".trae"),
        ("USERPROFILE", ".eclipse"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺编辑器扩展家目录根 "
                f"{env} {leaf}")
        assert "编辑器扩展家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十八批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".vscode"),
            ("$PROFILE", ".windsurf"),
            ("$PROFILE", ".trae"),
            ("$PROFILE", ".eclipse")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 编辑器扩展家目录根宏缺 {var} {leaf}")
    assert "编辑器扩展家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，编辑器扩展家目录根"
        "数据目录被绕过")


def test_cross_platform_tool_home_roots_rejected_all_faces() -> None:
    """179C: cross-platform tool home roots rejected all faces.

    %USERPROFILE%\\.config (cross-platform CLI and
    terminal tool config root), %USERPROFILE%\\.local
    (local data, state and bin root),
    %USERPROFILE%\\.cache (cross-platform tool
    cache root) and %USERPROFILE%\\.deno (Deno home:
    bin and module cache) are in no exact set on any
    face.  Chosen as program, data or backup dir,
    recursive deletion removes every cross-platform
    tool config, local data, cache and the Deno
    runtime/module cache, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百七十九批 C" in text, (
            f"{face} 跨平台工具家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.config",
        "c:\\users\\u\\.local",
        "c:\\users\\u\\.cache",
        "c:\\users\\u\\.deno",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.config")
    assert is_root("C:\\Users\\u\\.local\\")
    assert is_root("C:\\Users\\u\\.cache")
    assert is_root("C:\\Users\\u\\.deno")
    assert not is_root("C:\\Users\\u\\.config\\JarvisData")
    assert not is_root("C:\\Users\\u\\.deno\\JarvisData")
    assert not is_root("D:\\.config")
    assert not is_root("D:\\.deno")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".config"),
        ("{%USERPROFILE}", ".local"),
        ("{%USERPROFILE}", ".cache"),
        ("{%USERPROFILE}", ".deno"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺跨平台工具家目录根 "
                f"{const} {leaf}")
        assert "跨平台工具家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".config"),
        ("USERPROFILE", ".local"),
        ("USERPROFILE", ".cache"),
        ("USERPROFILE", ".deno"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺跨平台工具家目录根 "
                f"{env} {leaf}")
        assert "跨平台工具家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百七十九批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".config"),
            ("$PROFILE", ".local"),
            ("$PROFILE", ".cache"),
            ("$PROFILE", ".deno")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 跨平台工具家目录根宏缺 {var} {leaf}")
    assert "跨平台工具家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，跨平台工具家目录根"
        "数据目录被绕过")


def test_infrastructure_tool_home_roots_rejected_all_faces() -> None:
    """180C: infrastructure tool home roots rejected all faces.

    %USERPROFILE%\\.minikube (local Kubernetes clusters,
    certificates and config), %USERPROFILE%\\.vagrant.d
    (Vagrant boxes, keys and machine state),
    %USERPROFILE%\\.ansible (Ansible roles, collections
    and config) and %USERPROFILE%\\.terraform.d
    (Terraform plugin cache and credential files) are
    in no exact set on any face.  Chosen as program,
    data or backup dir, recursive deletion removes
    local clusters, VM images and state, automation
    assets, the plugin cache and credentials, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十批 C" in text, (
            f"{face} 基础设施工具家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.minikube",
        "c:\\users\\u\\.vagrant.d",
        "c:\\users\\u\\.ansible",
        "c:\\users\\u\\.terraform.d",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.minikube")
    assert is_root("C:\\Users\\u\\.vagrant.d\\")
    assert is_root("C:\\Users\\u\\.ansible")
    assert is_root("C:\\Users\\u\\.terraform.d")
    assert not is_root("C:\\Users\\u\\.minikube\\JarvisData")
    assert not is_root("C:\\Users\\u\\.terraform.d\\JarvisData")
    assert not is_root("D:\\.minikube")
    assert not is_root("D:\\.terraform.d")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".minikube"),
        ("{%USERPROFILE}", ".vagrant.d"),
        ("{%USERPROFILE}", ".ansible"),
        ("{%USERPROFILE}", ".terraform.d"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺基础设施工具家目录根 "
                f"{const} {leaf}")
        assert "基础设施工具家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".minikube"),
        ("USERPROFILE", ".vagrant.d"),
        ("USERPROFILE", ".ansible"),
        ("USERPROFILE", ".terraform.d"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺基础设施工具家目录根 "
                f"{env} {leaf}")
        assert "基础设施工具家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".minikube"),
            ("$PROFILE", ".vagrant.d"),
            ("$PROFILE", ".ansible"),
            ("$PROFILE", ".terraform.d")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 基础设施工具家目录根宏缺 {var} {leaf}")
    assert "基础设施工具家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，基础设施工具家目录根"
        "数据目录被绕过")


def test_deployment_platform_tool_home_roots_rejected_all_faces() -> None:
    """181C: deployment platform tool home roots rejected all faces.

    %USERPROFILE%\\.pulumi (Pulumi credentials, stack
    state and plugins), %USERPROFILE%\\.fly (Fly.io CLI
    config and auth), %USERPROFILE%\\.wrangler
    (Cloudflare Wrangler config, auth and cache) and
    %USERPROFILE%\\.supabase (Supabase CLI config and
    access tokens) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes deployment credentials, stack
    state, platform config and caches, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十一批 C" in text, (
            f"{face} 部署平台工具家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.pulumi",
        "c:\\users\\u\\.fly",
        "c:\\users\\u\\.wrangler",
        "c:\\users\\u\\.supabase",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.pulumi")
    assert is_root("C:\\Users\\u\\.fly\\")
    assert is_root("C:\\Users\\u\\.wrangler")
    assert is_root("C:\\Users\\u\\.supabase")
    assert not is_root("C:\\Users\\u\\.pulumi\\JarvisData")
    assert not is_root("C:\\Users\\u\\.supabase\\JarvisData")
    assert not is_root("D:\\.pulumi")
    assert not is_root("D:\\.supabase")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".pulumi"),
        ("{%USERPROFILE}", ".fly"),
        ("{%USERPROFILE}", ".wrangler"),
        ("{%USERPROFILE}", ".supabase"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺部署平台工具家目录根 "
                f"{const} {leaf}")
        assert "部署平台工具家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".pulumi"),
        ("USERPROFILE", ".fly"),
        ("USERPROFILE", ".wrangler"),
        ("USERPROFILE", ".supabase"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺部署平台工具家目录根 "
                f"{env} {leaf}")
        assert "部署平台工具家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十一批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".pulumi"),
            ("$PROFILE", ".fly"),
            ("$PROFILE", ".wrangler"),
            ("$PROFILE", ".supabase")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 部署平台工具家目录根宏缺 {var} {leaf}")
    assert "部署平台工具家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，部署平台工具家目录根"
        "数据目录被绕过")


def test_cloud_provider_cli_credential_roots_rejected_all_faces() -> None:
    """182C: cloud provider CLI credential roots rejected all faces.

    %USERPROFILE%\\.oci (Oracle Cloud CLI config and API
    signing private keys), %USERPROFILE%\\.aliyun
    (Alibaba Cloud CLI config.json access keys),
    %USERPROFILE%\\.tccli (Tencent Cloud CLI
    default.credential SecretId/SecretKey) and
    %USERPROFILE%\\.hcloud (Huawei Cloud KooCLI
    config.json encrypted AK/SK) are in no exact set on
    any face.  Chosen as program, data or backup dir,
    recursive deletion removes cloud provider credentials
    and CLI config, with no recovery.  Reject exactly on
    all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十二批 C" in text, (
            f"{face} 云厂商 CLI 凭证根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.oci",
        "c:\\users\\u\\.aliyun",
        "c:\\users\\u\\.tccli",
        "c:\\users\\u\\.hcloud",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.oci")
    assert is_root("C:\\Users\\u\\.aliyun\\")
    assert is_root("C:\\Users\\u\\.tccli")
    assert is_root("C:\\Users\\u\\.hcloud")
    assert not is_root("C:\\Users\\u\\.oci\\JarvisData")
    assert not is_root("C:\\Users\\u\\.hcloud\\JarvisData")
    assert not is_root("D:\\.oci")
    assert not is_root("D:\\.hcloud")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".oci"),
        ("{%USERPROFILE}", ".aliyun"),
        ("{%USERPROFILE}", ".tccli"),
        ("{%USERPROFILE}", ".hcloud"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺云厂商 CLI 凭证根 "
                f"{const} {leaf}")
        assert "云厂商 CLI 凭证根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".oci"),
        ("USERPROFILE", ".aliyun"),
        ("USERPROFILE", ".tccli"),
        ("USERPROFILE", ".hcloud"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺云厂商 CLI 凭证根 "
                f"{env} {leaf}")
        assert "云厂商 CLI 凭证根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十二批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".oci"),
            ("$PROFILE", ".aliyun"),
            ("$PROFILE", ".tccli"),
            ("$PROFILE", ".hcloud")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 云厂商 CLI 凭证根宏缺 {var} {leaf}")
    assert "云厂商 CLI 凭证根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，云厂商 CLI 凭证根"
        "数据目录被绕过")


def test_ai_coding_assistant_home_roots_rejected_all_faces() -> None:
    """183C: AI coding assistant home roots rejected all faces.

    %USERPROFILE%\\.gemini (Gemini CLI settings.json,
    oauth_creds.json and .env API keys),
    %USERPROFILE%\\.continue (Continue config.yaml and
    .env secrets), %USERPROFILE%\\.codeium (Codeium /
    Windsurf windsurf\\mcp_config.json and auth state)
    and %USERPROFILE%\\.augment (Augment Auggie CLI
    settings.json and session.json auth) are in no exact
    set on any face.  Chosen as program, data or backup
    dir, recursive deletion removes AI assistant
    credentials and config, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十三批 C" in text, (
            f"{face} AI 编程助手家目录根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.gemini",
        "c:\\users\\u\\.continue",
        "c:\\users\\u\\.codeium",
        "c:\\users\\u\\.augment",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\.gemini")
    assert is_root("C:\\Users\\u\\.continue\\")
    assert is_root("C:\\Users\\u\\.codeium")
    assert is_root("C:\\Users\\u\\.augment")
    assert not is_root("C:\\Users\\u\\.gemini\\JarvisData")
    assert not is_root("C:\\Users\\u\\.augment\\JarvisData")
    assert not is_root("D:\\.gemini")
    assert not is_root("D:\\.augment")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".gemini"),
        ("{%USERPROFILE}", ".continue"),
        ("{%USERPROFILE}", ".codeium"),
        ("{%USERPROFILE}", ".augment"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺 AI 编程助手家目录根 "
                f"{const} {leaf}")
        assert "AI 编程助手家目录根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".gemini"),
        ("USERPROFILE", ".continue"),
        ("USERPROFILE", ".codeium"),
        ("USERPROFILE", ".augment"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺 AI 编程助手家目录根 "
                f"{env} {leaf}")
        assert "AI 编程助手家目录根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十三批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".gemini"),
            ("$PROFILE", ".continue"),
            ("$PROFILE", ".codeium"),
            ("$PROFILE", ".augment")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI AI 编程助手家目录根宏缺 {var} {leaf}")
    assert "AI 编程助手家目录根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，AI 编程助手家目录根"
        "数据目录被绕过")


def test_sync_remote_access_config_roots_rejected_all_faces() -> None:
    """184C: sync and remote-access config roots, all faces.

    %USERPROFILE%\\OpenVPN (OpenVPN GUI per-user
    config\\*.ovpn with certificates and keys),
    %LOCALAPPDATA%\\Syncthing (config.xml plus cert.pem /
    key.pem device identity), %APPDATA%\\rclone
    (rclone.conf cloud tokens and passwords) and
    %APPDATA%\\kopia (repository.config backup repository
    connection config) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes VPN, sync, cloud-storage and backup
    credentials and config, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十四批 C" in text, (
            f"{face} 同步与远程接入配置根处未登记三面口径")
    roots = (
        "c:\\users\\u\\openvpn",
        "c:\\users\\u\\appdata\\local\\syncthing",
        "c:\\users\\u\\appdata\\roaming\\rclone",
        "c:\\users\\u\\appdata\\roaming\\kopia",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\OpenVPN")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Syncthing\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\rclone")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\kopia")
    assert not is_root("C:\\Users\\u\\OpenVPN\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\kopia\\JarvisData")
    assert not is_root("D:\\OpenVPN")
    assert not is_root("D:\\kopia")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", "OpenVPN"),
        ("{localappdata}", "Syncthing"),
        ("{userappdata}", "rclone"),
        ("{userappdata}", "kopia"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺同步与远程接入配置根 "
                f"{const} {leaf}")
        assert "同步与远程接入配置根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", "OpenVPN"),
        ("LOCALAPPDATA", "Syncthing"),
        ("APPDATA", "rclone"),
        ("APPDATA", "kopia"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺同步与远程接入配置根 "
                f"{env} {leaf}")
        assert "同步与远程接入配置根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十四批 C" in macro
    for var, leaf in (
            ("$PROFILE", "OpenVPN"),
            ("$R4", "Syncthing"),
            ("$R3", "rclone"),
            ("$R3", "kopia")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 同步与远程接入配置根宏缺 {var} {leaf}")
    assert "同步与远程接入配置根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，同步与远程接入配置根"
        "数据目录被绕过")



def test_notes_study_data_roots_rejected_all_faces() -> None:
    """185C: notes and study data roots, all faces.

    %APPDATA%\\obsidian (Obsidian global settings and
    vault registry obsidian.json),
    %USERPROFILE%\\.config\\joplin-desktop (Joplin
    profile: database.sqlite with all notes plus
    resources attachments), %USERPROFILE%\\.logseq
    (Logseq plugins and settings) and %APPDATA%\\Anki2
    (Anki collection decks, media and backups) are in
    no exact set on any face.  Chosen as program, data
    or backup dir, recursive deletion removes notes,
    study decks and app config, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十五批 C" in text, (
            f"{face} 笔记与学习数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\obsidian",
        "c:\\users\\u\\.config\\joplin-desktop",
        "c:\\users\\u\\.logseq",
        "c:\\users\\u\\appdata\\roaming\\anki2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\obsidian")
    assert is_root("C:\\Users\\u\\.config\\joplin-desktop\\")
    assert is_root("C:\\Users\\u\\.logseq")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Anki2")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\obsidian\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\.config\\joplin-desktop\\JarvisData")
    assert not is_root("D:\\obsidian")
    assert not is_root("D:\\Anki2")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "obsidian"),
        ("{%USERPROFILE}", ".config\\joplin-desktop"),
        ("{%USERPROFILE}", ".logseq"),
        ("{userappdata}", "Anki2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺笔记与学习数据根 "
                f"{const} {leaf}")
        assert "笔记与学习数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "obsidian"),
        ("USERPROFILE", ".config\\joplin-desktop"),
        ("USERPROFILE", ".logseq"),
        ("APPDATA", "Anki2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺笔记与学习数据根 "
                f"{env} {leaf}")
        assert "笔记与学习数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十五批 C" in macro
    for var, leaf in (
            ("$R3", "obsidian"),
            ("$PROFILE", ".config\\joplin-desktop"),
            ("$PROFILE", ".logseq"),
            ("$R3", "Anki2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 笔记与学习数据根宏缺 {var} {leaf}")
    assert "笔记与学习数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，笔记与学习数据根"
        "数据目录被绕过")



def test_design_creative_tool_data_roots_rejected_all_faces() -> None:
    """186C: design and creative tool data roots, all faces.

    %APPDATA%\\GIMP (GIMP per-version config, brushes,
    scripts and plug-ins), %APPDATA%\\inkscape
    (Inkscape preferences, extensions and templates),
    %APPDATA%\\krita (Krita resource library: brushes,
    presets and resourcecache.sqlite) and
    %APPDATA%\\Blender Foundation (Blender per-version
    config, scripts, presets and startup/userpref
    blend files) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes creative tool config, brushes,
    presets and extensions, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十六批 C" in text, (
            f"{face} 设计与创作工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\gimp",
        "c:\\users\\u\\appdata\\roaming\\inkscape",
        "c:\\users\\u\\appdata\\roaming\\krita",
        "c:\\users\\u\\appdata\\roaming\\blender foundation",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\GIMP")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\inkscape\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\krita")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Blender Foundation")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GIMP\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\krita\\JarvisData")
    assert not is_root("D:\\GIMP")
    assert not is_root("D:\\Blender Foundation")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "GIMP"),
        ("{userappdata}", "inkscape"),
        ("{userappdata}", "krita"),
        ("{userappdata}", "Blender Foundation"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺设计与创作工具数据根 "
                f"{const} {leaf}")
        assert "设计与创作工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "GIMP"),
        ("APPDATA", "inkscape"),
        ("APPDATA", "krita"),
        ("APPDATA", "Blender Foundation"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺设计与创作工具数据根 "
                f"{env} {leaf}")
        assert "设计与创作工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十六批 C" in macro
    for var, leaf in (
            ("$R3", "GIMP"),
            ("$R3", "inkscape"),
            ("$R3", "krita"),
            ("$R3", "Blender Foundation")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 设计与创作工具数据根宏缺 {var} {leaf}")
    assert "设计与创作工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，设计与创作工具数据根"
        "数据目录被绕过")



def test_audio_video_tool_data_roots_rejected_all_faces() -> None:
    """187C: audio and video tool data roots, all faces.

    %APPDATA%\\audacity (Audacity audacity.cfg,
    pluginregistry/pluginsettings and Plug-Ins),
    %APPDATA%\\obs-studio (OBS Studio profiles, scene
    collections, plugin_config and logs),
    %APPDATA%\\HandBrake (HandBrake configuration data
    and custom presets) and %APPDATA%\\vlc (VLC vlcrc
    preferences, hotkeys and vlc-qt-interface.ini) are
    in no exact set on any face.  Chosen as program,
    data or backup dir, recursive deletion removes
    audio/video tool config, profiles, scenes, presets
    and plug-ins, with no recovery.  Reject exactly on
    all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十七批 C" in text, (
            f"{face} 音视频工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\audacity",
        "c:\\users\\u\\appdata\\roaming\\obs-studio",
        "c:\\users\\u\\appdata\\roaming\\handbrake",
        "c:\\users\\u\\appdata\\roaming\\vlc",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\audacity")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\obs-studio\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\HandBrake")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\vlc")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\audacity\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\obs-studio\\JarvisData")
    assert not is_root("D:\\audacity")
    assert not is_root("D:\\vlc")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "audacity"),
        ("{userappdata}", "obs-studio"),
        ("{userappdata}", "HandBrake"),
        ("{userappdata}", "vlc"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺音视频工具数据根 "
                f"{const} {leaf}")
        assert "音视频工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "audacity"),
        ("APPDATA", "obs-studio"),
        ("APPDATA", "HandBrake"),
        ("APPDATA", "vlc"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺音视频工具数据根 "
                f"{env} {leaf}")
        assert "音视频工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十七批 C" in macro
    for var, leaf in (
            ("$R3", "audacity"),
            ("$R3", "obs-studio"),
            ("$R3", "HandBrake"),
            ("$R3", "vlc")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 音视频工具数据根宏缺 {var} {leaf}")
    assert "音视频工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，音视频工具数据根"
        "数据目录被绕过")


def test_document_reading_tool_data_roots_rejected_all_faces() -> None:
    """188C: document and reading tool data roots, all faces.

    %APPDATA%\\LibreOffice (LibreOffice 4\\user profile:
    extensions, custom dictionaries and templates),
    %APPDATA%\\Adobe (Adobe product preferences and
    Acrobat DC stamps), %LOCALAPPDATA%\\SumatraPDF
    (SumatraPDF-settings.txt and thumbnail cache; also
    the default per-user install dir) and
    %APPDATA%\\Zotero (Zotero\\Profiles prefs and
    extensions) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes document/reading tool profiles,
    preferences, stamps and extensions, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十八批 C" in text, (
            f"{face} 文档与阅读工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\libreoffice",
        "c:\\users\\u\\appdata\\roaming\\adobe",
        "c:\\users\\u\\appdata\\local\\sumatrapdf",
        "c:\\users\\u\\appdata\\roaming\\zotero",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\LibreOffice")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Adobe\\")
    assert is_root("C:\\Users\\u\\AppData\\Local\\SumatraPDF")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Zotero")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\LibreOffice\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\SumatraPDF\\JarvisData")
    assert not is_root("D:\\LibreOffice")
    assert not is_root("D:\\Zotero")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "LibreOffice"),
        ("{userappdata}", "Adobe"),
        ("{localappdata}", "SumatraPDF"),
        ("{userappdata}", "Zotero"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺文档与阅读工具数据根 "
                f"{const} {leaf}")
        assert "文档与阅读工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "LibreOffice"),
        ("APPDATA", "Adobe"),
        ("LOCALAPPDATA", "SumatraPDF"),
        ("APPDATA", "Zotero"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺文档与阅读工具数据根 "
                f"{env} {leaf}")
        assert "文档与阅读工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十八批 C" in macro
    for var, leaf in (
            ("$R3", "LibreOffice"),
            ("$R3", "Adobe"),
            ("$R4", "SumatraPDF"),
            ("$R3", "Zotero")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 文档与阅读工具数据根宏缺 {var} {leaf}")
    assert "文档与阅读工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，文档与阅读工具数据根"
        "数据目录被绕过")


def test_note_writing_tool_data_roots_rejected_all_faces() -> None:
    """189C: note and writing tool data roots, all faces.

    %APPDATA%\\Notion (desktop session, offline cache
    and preferences), %APPDATA%\\Evernote (local note
    database), %APPDATA%\\Typora (settings.toml,
    themes, templates and snippets) and
    %APPDATA%\\calibre (configuration: customize.py.json,
    gui.json and plugins) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes note/writing tool local
    databases, sessions, settings, themes and plugins, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百八十九批 C" in text, (
            f"{face} 笔记与写作工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\notion",
        "c:\\users\\u\\appdata\\roaming\\evernote",
        "c:\\users\\u\\appdata\\roaming\\typora",
        "c:\\users\\u\\appdata\\roaming\\calibre",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Notion")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Evernote\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Typora")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\calibre")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Notion\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\calibre\\JarvisData")
    assert not is_root("D:\\Notion")
    assert not is_root("D:\\calibre")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Notion"),
        ("{userappdata}", "Evernote"),
        ("{userappdata}", "Typora"),
        ("{userappdata}", "calibre"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺笔记与写作工具数据根 "
                f"{const} {leaf}")
        assert "笔记与写作工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Notion"),
        ("APPDATA", "Evernote"),
        ("APPDATA", "Typora"),
        ("APPDATA", "calibre"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺笔记与写作工具数据根 "
                f"{env} {leaf}")
        assert "笔记与写作工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百八十九批 C" in macro
    for var, leaf in (
            ("$R3", "Notion"),
            ("$R3", "Evernote"),
            ("$R3", "Typora"),
            ("$R3", "calibre")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 笔记与写作工具数据根宏缺 {var} {leaf}")
    assert "笔记与写作工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，笔记与写作工具数据根"
        "数据目录被绕过")


def test_communication_media_tool_data_roots_rejected_all_faces() -> None:
    """190C: communication and media tool data roots, all faces.

    %APPDATA%\\Telegram Desktop (tdata session, cache
    and settings), %APPDATA%\\Signal (local message
    database, attachments and config), %APPDATA%\\Element
    (session, crypto store and preferences) and
    %APPDATA%\\Spotify (prefs, cache and local state)
    are in no exact set on any face.  Chosen as program,
    data or backup dir, recursive deletion removes
    communication/media tool sessions, local databases,
    attachments, settings and caches, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十批 C" in text, (
            f"{face} 通讯与媒体工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\telegram desktop",
        "c:\\users\\u\\appdata\\roaming\\signal",
        "c:\\users\\u\\appdata\\roaming\\element",
        "c:\\users\\u\\appdata\\roaming\\spotify",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Telegram Desktop")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Signal\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Element")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Spotify")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Telegram Desktop\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Spotify\\JarvisData")
    assert not is_root("D:\\Signal")
    assert not is_root("D:\\Spotify")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Telegram Desktop"),
        ("{userappdata}", "Signal"),
        ("{userappdata}", "Element"),
        ("{userappdata}", "Spotify"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺通讯与媒体工具数据根 "
                f"{const} {leaf}")
        assert "通讯与媒体工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Telegram Desktop"),
        ("APPDATA", "Signal"),
        ("APPDATA", "Element"),
        ("APPDATA", "Spotify"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺通讯与媒体工具数据根 "
                f"{env} {leaf}")
        assert "通讯与媒体工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十批 C" in macro
    for var, leaf in (
            ("$R3", "Telegram Desktop"),
            ("$R3", "Signal"),
            ("$R3", "Element"),
            ("$R3", "Spotify")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 通讯与媒体工具数据根宏缺 {var} {leaf}")
    assert "通讯与媒体工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，通讯与媒体工具数据根"
        "数据目录被绕过")


def test_download_client_data_roots_rejected_all_faces() -> None:
    """191C: download client data roots, all faces.

    %APPDATA%\\qBittorrent (qBittorrent.ini settings
    and RSS), %APPDATA%\\uTorrent (settings.dat,
    resume.dat, dht.dat, rss.dat and loaded .torrent
    files), %APPDATA%\\BitTorrent (settings.dat,
    resume.dat, dht.dat and rss.dat) and
    %APPDATA%\\deluge (core.conf, auth, state .torrent
    files and plugins) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes download client settings, resume
    state, torrent metadata and plugins, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十一批 C" in text, (
            f"{face} 下载客户端数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\qbittorrent",
        "c:\\users\\u\\appdata\\roaming\\utorrent",
        "c:\\users\\u\\appdata\\roaming\\bittorrent",
        "c:\\users\\u\\appdata\\roaming\\deluge",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\qBittorrent")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\uTorrent\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\BitTorrent")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\deluge")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\qBittorrent\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\deluge\\JarvisData")
    assert not is_root("D:\\uTorrent")
    assert not is_root("D:\\deluge")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "qBittorrent"),
        ("{userappdata}", "uTorrent"),
        ("{userappdata}", "BitTorrent"),
        ("{userappdata}", "deluge"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺下载客户端数据根 "
                f"{const} {leaf}")
        assert "下载客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "qBittorrent"),
        ("APPDATA", "uTorrent"),
        ("APPDATA", "BitTorrent"),
        ("APPDATA", "deluge"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺下载客户端数据根 "
                f"{env} {leaf}")
        assert "下载客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十一批 C" in macro
    for var, leaf in (
            ("$R3", "qBittorrent"),
            ("$R3", "uTorrent"),
            ("$R3", "BitTorrent"),
            ("$R3", "deluge")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 下载客户端数据根宏缺 {var} {leaf}")
    assert "下载客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，下载客户端数据根"
        "数据目录被绕过")


def test_media_player_data_roots_rejected_all_faces() -> None:
    """192C: media player data roots, all faces.

    %APPDATA%\\foobar2000 (configuration, playlists and
    media library), %APPDATA%\\Kodi (userdata settings,
    addons and databases), %APPDATA%\\mpv (mpv.conf and
    watch-later resume state) and %APPDATA%\\AIMP
    (settings and playlists) are in no exact set on any
    face.  Chosen as program, data or backup dir,
    recursive deletion removes media player settings,
    playlists, library data and resume state, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十二批 C" in text, (
            f"{face} 媒体播放器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\foobar2000",
        "c:\\users\\u\\appdata\\roaming\\kodi",
        "c:\\users\\u\\appdata\\roaming\\mpv",
        "c:\\users\\u\\appdata\\roaming\\aimp",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\foobar2000")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Kodi\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\mpv")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\AIMP")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\foobar2000\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Kodi\\JarvisData")
    assert not is_root("D:\\mpv")
    assert not is_root("D:\\AIMP")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "foobar2000"),
        ("{userappdata}", "Kodi"),
        ("{userappdata}", "mpv"),
        ("{userappdata}", "AIMP"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺媒体播放器数据根 "
                f"{const} {leaf}")
        assert "媒体播放器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "foobar2000"),
        ("APPDATA", "Kodi"),
        ("APPDATA", "mpv"),
        ("APPDATA", "AIMP"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺媒体播放器数据根 "
                f"{env} {leaf}")
        assert "媒体播放器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十二批 C" in macro
    for var, leaf in (
            ("$R3", "foobar2000"),
            ("$R3", "Kodi"),
            ("$R3", "mpv"),
            ("$R3", "AIMP")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 媒体播放器数据根宏缺 {var} {leaf}")
    assert "媒体播放器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，媒体播放器数据根"
        "数据目录被绕过")
def test_file_manager_data_roots_rejected_all_faces() -> None:
    """193C: file manager data roots, all faces.

    %APPDATA%\\GHISLER (Total Commander wincmd.ini and
    plugin settings), %APPDATA%\\XYplorer (XYplorer.ini,
    catalogs and session state), %APPDATA%\\doublecmd
    (Double Commander configuration and history) and
    %APPDATA%\\GPSoftware (Directory Opus configuration
    tree) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion
    removes file manager settings, catalogs, history
    and session state, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十三批 C" in text, (
            f"{face} 文件管理器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\ghisler",
        "c:\\users\\u\\appdata\\roaming\\xyplorer",
        "c:\\users\\u\\appdata\\roaming\\doublecmd",
        "c:\\users\\u\\appdata\\roaming\\gpsoftware",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GHISLER")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\XYplorer\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\doublecmd")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\GPSoftware")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GHISLER\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\XYplorer\\JarvisData")
    assert not is_root("D:\\doublecmd")
    assert not is_root("D:\\GPSoftware")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "GHISLER"),
        ("{userappdata}", "XYplorer"),
        ("{userappdata}", "doublecmd"),
        ("{userappdata}", "GPSoftware"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺文件管理器数据根 "
                f"{const} {leaf}")
        assert "文件管理器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "GHISLER"),
        ("APPDATA", "XYplorer"),
        ("APPDATA", "doublecmd"),
        ("APPDATA", "GPSoftware"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺文件管理器数据根 "
                f"{env} {leaf}")
        assert "文件管理器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十三批 C" in macro
    for var, leaf in (
            ("$R3", "GHISLER"),
            ("$R3", "XYplorer"),
            ("$R3", "doublecmd"),
            ("$R3", "GPSoftware")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 文件管理器数据根宏缺 {var} {leaf}")
    assert "文件管理器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，文件管理器数据根"
        "数据目录被绕过")
def test_archive_tool_data_roots_rejected_all_faces() -> None:
    """194C: archive tool data roots, all faces.

    %APPDATA%\\WinRAR (WinRAR settings, themes and
    registration key), %APPDATA%\\PeaZip (PeaZip
    configuration and bookmarks), %APPDATA%\\Bandizip
    (Bandizip configuration and history) and
    %APPDATA%\\IZArc (IZArc configuration and favorites)
    are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion
    removes archive tool settings, bookmarks, history
    and registration data, with no recovery.  Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十四批 C" in text, (
            f"{face} 压缩工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\winrar",
        "c:\\users\\u\\appdata\\roaming\\peazip",
        "c:\\users\\u\\appdata\\roaming\\bandizip",
        "c:\\users\\u\\appdata\\roaming\\izarc",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\WinRAR")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\PeaZip\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Bandizip")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\IZArc")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\WinRAR\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\PeaZip\\JarvisData")
    assert not is_root("D:\\Bandizip")
    assert not is_root("D:\\IZArc")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "WinRAR"),
        ("{userappdata}", "PeaZip"),
        ("{userappdata}", "Bandizip"),
        ("{userappdata}", "IZArc"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺压缩工具数据根 "
                f"{const} {leaf}")
        assert "压缩工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "WinRAR"),
        ("APPDATA", "PeaZip"),
        ("APPDATA", "Bandizip"),
        ("APPDATA", "IZArc"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺压缩工具数据根 "
                f"{env} {leaf}")
        assert "压缩工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十四批 C" in macro
    for var, leaf in (
            ("$R3", "WinRAR"),
            ("$R3", "PeaZip"),
            ("$R3", "Bandizip"),
            ("$R3", "IZArc")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 压缩工具数据根宏缺 {var} {leaf}")
    assert "压缩工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，压缩工具数据根"
        "数据目录被绕过")
def test_desktop_utility_data_roots_rejected_all_faces() -> None:
    """195C: desktop utility data roots, all faces.

    %APPDATA%\\Everything (Everything search index and
    configuration), %APPDATA%\\Listary (Listary launcher
    configuration and history), %APPDATA%\\Ditto (Ditto
    clipboard history database) and
    %APPDATA%\\Greenshot (Greenshot configuration and
    capture history) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes search indexes, launcher and
    capture history and the clipboard history database,
    with no recovery.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十五批 C" in text, (
            f"{face} 桌面效率工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\everything",
        "c:\\users\\u\\appdata\\roaming\\listary",
        "c:\\users\\u\\appdata\\roaming\\ditto",
        "c:\\users\\u\\appdata\\roaming\\greenshot",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Everything")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Listary\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Ditto")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Greenshot")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Everything\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Listary\\JarvisData")
    assert not is_root("D:\\Ditto")
    assert not is_root("D:\\Greenshot")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Everything"),
        ("{userappdata}", "Listary"),
        ("{userappdata}", "Ditto"),
        ("{userappdata}", "Greenshot"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺桌面效率工具数据根 "
                f"{const} {leaf}")
        assert "桌面效率工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Everything"),
        ("APPDATA", "Listary"),
        ("APPDATA", "Ditto"),
        ("APPDATA", "Greenshot"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺桌面效率工具数据根 "
                f"{env} {leaf}")
        assert "桌面效率工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十五批 C" in macro
    for var, leaf in (
            ("$R3", "Everything"),
            ("$R3", "Listary"),
            ("$R3", "Ditto"),
            ("$R3", "Greenshot")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 桌面效率工具数据根宏缺 {var} {leaf}")
    assert "桌面效率工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，桌面效率工具数据根"
        "数据目录被绕过")
def test_remote_access_tool_data_roots_rejected_all_faces() -> None:
    """196C: remote access tool data roots, all faces.

    %APPDATA%\\FileZilla (FileZilla site manager entries,
    recent servers and settings), %APPDATA%\\Cyberduck
    (Cyberduck bookmarks, history and connection
    profiles), %APPDATA%\\mRemoteNG (mRemoteNG connection
    tree confCons.xml with stored credentials) and
    %APPDATA%\\Termius (Termius vault: hosts, keys,
    identities and snippets) are in no exact set on any
    face.  Chosen as program, data or backup dir,
    recursive deletion removes saved sites, bookmarks,
    connection trees and the host/key vault, with no
    recovery.  Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十六批 C" in text, (
            f"{face} 远程连接工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\filezilla",
        "c:\\users\\u\\appdata\\roaming\\cyberduck",
        "c:\\users\\u\\appdata\\roaming\\mremoteng",
        "c:\\users\\u\\appdata\\roaming\\termius",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\FileZilla")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Cyberduck\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\mRemoteNG")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Termius")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\FileZilla\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Cyberduck\\JarvisData")
    assert not is_root("D:\\mRemoteNG")
    assert not is_root("D:\\Termius")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "FileZilla"),
        ("{userappdata}", "Cyberduck"),
        ("{userappdata}", "mRemoteNG"),
        ("{userappdata}", "Termius"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺远程连接工具数据根 "
                f"{const} {leaf}")
        assert "远程连接工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "FileZilla"),
        ("APPDATA", "Cyberduck"),
        ("APPDATA", "mRemoteNG"),
        ("APPDATA", "Termius"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺远程连接工具数据根 "
                f"{env} {leaf}")
        assert "远程连接工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十六批 C" in macro
    for var, leaf in (
            ("$R3", "FileZilla"),
            ("$R3", "Cyberduck"),
            ("$R3", "mRemoteNG"),
            ("$R3", "Termius")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 远程连接工具数据根宏缺 {var} {leaf}")
    assert "远程连接工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，远程连接工具数据根"
        "数据目录被绕过")
def test_slicer_tool_data_roots_rejected_all_faces() -> None:
    """197C: 3D printer slicer tool data roots, all faces.

    %APPDATA%\\PrusaSlicer (PrusaSlicer printer, filament
    and print presets with snapshots), %APPDATA%\\BambuStudio
    (Bambu Studio user presets and BambuStudio.conf),
    %APPDATA%\\OrcaSlicer (OrcaSlicer user presets and
    OrcaSlicer.conf) and %APPDATA%\\cura (UltiMaker Cura
    per-version configuration, materials and quality
    presets) are in no exact set on any face.  Chosen as
    program, data or backup dir, recursive deletion
    removes tuned printer, filament and process presets,
    with no recovery.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十七批 C" in text, (
            f"{face} 切片工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\prusaslicer",
        "c:\\users\\u\\appdata\\roaming\\bambustudio",
        "c:\\users\\u\\appdata\\roaming\\orcaslicer",
        "c:\\users\\u\\appdata\\roaming\\cura",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\PrusaSlicer")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\BambuStudio\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\OrcaSlicer")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\cura")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\PrusaSlicer\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\BambuStudio\\JarvisData")
    assert not is_root("D:\\OrcaSlicer")
    assert not is_root("D:\\cura")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "PrusaSlicer"),
        ("{userappdata}", "BambuStudio"),
        ("{userappdata}", "OrcaSlicer"),
        ("{userappdata}", "cura"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺切片工具数据根 "
                f"{const} {leaf}")
        assert "切片工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "PrusaSlicer"),
        ("APPDATA", "BambuStudio"),
        ("APPDATA", "OrcaSlicer"),
        ("APPDATA", "cura"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺切片工具数据根 "
                f"{env} {leaf}")
        assert "切片工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十七批 C" in macro
    for var, leaf in (
            ("$R3", "PrusaSlicer"),
            ("$R3", "BambuStudio"),
            ("$R3", "OrcaSlicer"),
            ("$R3", "cura")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 切片工具数据根宏缺 {var} {leaf}")
    assert "切片工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，切片工具数据根"
        "数据目录被绕过")
def test_daw_tool_data_roots_rejected_all_faces() -> None:
    """198C: digital audio workstation data roots, all faces.

    %APPDATA%\\REAPER (REAPER configuration, FX chains,
    key maps and templates), %APPDATA%\\Ableton (Ableton
    Live per-version preferences, template set and undo
    history), %APPDATA%\\Steinberg (Cubase and other
    Steinberg program settings and presets) and
    %APPDATA%\\PreSonus (Studio One per-version settings
    and license) are in no exact set on any face.  Chosen
    as program, data or backup dir, recursive deletion
    removes tuned audio/MIDI setup, presets and templates,
    with no recovery.  Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十八批 C" in text, (
            f"{face} 音频制作工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\reaper",
        "c:\\users\\u\\appdata\\roaming\\ableton",
        "c:\\users\\u\\appdata\\roaming\\steinberg",
        "c:\\users\\u\\appdata\\roaming\\presonus",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\REAPER")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Ableton\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Steinberg")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\PreSonus")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\REAPER\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Ableton\\JarvisData")
    assert not is_root("D:\\Steinberg")
    assert not is_root("D:\\PreSonus")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "REAPER"),
        ("{userappdata}", "Ableton"),
        ("{userappdata}", "Steinberg"),
        ("{userappdata}", "PreSonus"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺音频制作工具数据根 "
                f"{const} {leaf}")
        assert "音频制作工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "REAPER"),
        ("APPDATA", "Ableton"),
        ("APPDATA", "Steinberg"),
        ("APPDATA", "PreSonus"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺音频制作工具数据根 "
                f"{env} {leaf}")
        assert "音频制作工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十八批 C" in macro
    for var, leaf in (
            ("$R3", "REAPER"),
            ("$R3", "Ableton"),
            ("$R3", "Steinberg"),
            ("$R3", "PreSonus")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 音频制作工具数据根宏缺 {var} {leaf}")
    assert "音频制作工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，音频制作工具数据根"
        "数据目录被绕过")
def test_engineering_design_tool_data_roots_rejected_all_faces() -> None:
    """199C: engineering design tool data roots, all faces.

    %APPDATA%\\FreeCAD (user.cfg/system.cfg, macros and
    workbenches), %APPDATA%\\QGIS (QGIS3 user profiles,
    plugins, templates and processing models),
    %APPDATA%\\SketchUp (per-version templates, materials,
    styles, components and plugins) and %APPDATA%\\kicad
    (per-version settings and global symbol/footprint
    library tables) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes tuned design setup, profiles,
    templates and library tables, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第一百九十九批 C" in text, (
            f"{face} 工程设计工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\freecad",
        "c:\\users\\u\\appdata\\roaming\\qgis",
        "c:\\users\\u\\appdata\\roaming\\sketchup",
        "c:\\users\\u\\appdata\\roaming\\kicad",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\FreeCAD")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\QGIS\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\SketchUp")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\kicad")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\FreeCAD\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\QGIS\\JarvisData")
    assert not is_root("D:\\SketchUp")
    assert not is_root("D:\\kicad")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "FreeCAD"),
        ("{userappdata}", "QGIS"),
        ("{userappdata}", "SketchUp"),
        ("{userappdata}", "kicad"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺工程设计工具数据根 "
                f"{const} {leaf}")
        assert "工程设计工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "FreeCAD"),
        ("APPDATA", "QGIS"),
        ("APPDATA", "SketchUp"),
        ("APPDATA", "kicad"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺工程设计工具数据根 "
                f"{env} {leaf}")
        assert "工程设计工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第一百九十九批 C" in macro
    for var, leaf in (
            ("$R3", "FreeCAD"),
            ("$R3", "QGIS"),
            ("$R3", "SketchUp"),
            ("$R3", "kicad")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 工程设计工具数据根宏缺 {var} {leaf}")
    assert "工程设计工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，工程设计工具数据根"
        "数据目录被绕过")
def test_database_tool_data_roots_rejected_all_faces() -> None:
    """200C: database tool data roots, all faces.

    %APPDATA%\\DBeaverData (DBeaver workspace: project
    connection config, scripts, diagrams and drivers),
    %APPDATA%\\pgAdmin (pgAdmin data dir: pgadmin4.db
    server registrations/settings and logs),
    %APPDATA%\\MongoDB Compass (favorite connections,
    query history and saved aggregations) and
    %APPDATA%\\HeidiSQL (tabs.ini tab restore, Backups
    and Sessionlogs) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes database connection config,
    scripts and query history, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百批 C" in text, (
            f"{face} 数据库工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\dbeaverdata",
        "c:\\users\\u\\appdata\\roaming\\pgadmin",
        "c:\\users\\u\\appdata\\roaming\\mongodb compass",
        "c:\\users\\u\\appdata\\roaming\\heidisql",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\DBeaverData")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\pgAdmin\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\MongoDB Compass")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\HeidiSQL")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\DBeaverData\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\pgAdmin\\JarvisData")
    assert not is_root("D:\\MongoDB Compass")
    assert not is_root("D:\\HeidiSQL")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "DBeaverData"),
        ("{userappdata}", "pgAdmin"),
        ("{userappdata}", "MongoDB Compass"),
        ("{userappdata}", "HeidiSQL"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺数据库工具数据根 "
                f"{const} {leaf}")
        assert "数据库工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "DBeaverData"),
        ("APPDATA", "pgAdmin"),
        ("APPDATA", "MongoDB Compass"),
        ("APPDATA", "HeidiSQL"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺数据库工具数据根 "
                f"{env} {leaf}")
        assert "数据库工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百批 C" in macro
    for var, leaf in (
            ("$R3", "DBeaverData"),
            ("$R3", "pgAdmin"),
            ("$R3", "MongoDB Compass"),
            ("$R3", "HeidiSQL")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 数据库工具数据根宏缺 {var} {leaf}")
    assert "数据库工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，数据库工具数据根"
        "数据目录被绕过")
def test_api_testing_tool_data_roots_rejected_all_faces() -> None:
    """201C: API testing tool data roots, all faces.

    %APPDATA%\\Postman (collections, workspaces and
    request history), %APPDATA%\\Insomnia (workspaces,
    request collections and environment config),
    %APPDATA%\\Apifox (projects, API collections and
    environment config) and %APPDATA%\\Bruno
    (collection preferences, request history and
    environment config) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes API collections,
    environment config and request history, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零一批 C" in text, (
            f"{face} API 测试工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\postman",
        "c:\\users\\u\\appdata\\roaming\\insomnia",
        "c:\\users\\u\\appdata\\roaming\\apifox",
        "c:\\users\\u\\appdata\\roaming\\bruno",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Postman")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Insomnia\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Apifox")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Bruno")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Postman\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Insomnia\\JarvisData")
    assert not is_root("D:\\Apifox")
    assert not is_root("D:\\Bruno")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Postman"),
        ("{userappdata}", "Insomnia"),
        ("{userappdata}", "Apifox"),
        ("{userappdata}", "Bruno"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺 API 测试工具数据根 "
                f"{const} {leaf}")
        assert "API 测试工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Postman"),
        ("APPDATA", "Insomnia"),
        ("APPDATA", "Apifox"),
        ("APPDATA", "Bruno"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺 API 测试工具数据根 "
                f"{env} {leaf}")
        assert "API 测试工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零一批 C" in macro
    for var, leaf in (
            ("$R3", "Postman"),
            ("$R3", "Insomnia"),
            ("$R3", "Apifox"),
            ("$R3", "Bruno")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI API 测试工具数据根宏缺 {var} {leaf}")
    assert "API 测试工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，API 测试工具数据根"
        "数据目录被绕过")
def test_text_editor_tool_data_roots_rejected_all_faces() -> None:
    """202C: text editor tool data roots, all faces.

    %APPDATA%\\Notepad++ (config, plugins and unsaved
    session backups), %APPDATA%\\Sublime Text
    (settings, packages and session state),
    %APPDATA%\\Atom (config, packages and project
    state) and %APPDATA%\\Brackets (extensions,
    preferences and project state) are in no exact
    set on any face. Chosen as program, data or
    backup dir, recursive deletion removes editor
    config, plugins/extensions and unsaved session
    backups, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零二批 C" in text, (
            f"{face} 文本编辑器工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\notepad++",
        "c:\\users\\u\\appdata\\roaming\\sublime text",
        "c:\\users\\u\\appdata\\roaming\\atom",
        "c:\\users\\u\\appdata\\roaming\\brackets",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Notepad++")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Sublime Text\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Atom")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Brackets")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Notepad++\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Atom\\JarvisData")
    assert not is_root("D:\\Sublime Text")
    assert not is_root("D:\\Brackets")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Notepad++"),
        ("{userappdata}", "Sublime Text"),
        ("{userappdata}", "Atom"),
        ("{userappdata}", "Brackets"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺文本编辑器工具数据根 "
                f"{const} {leaf}")
        assert "文本编辑器工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Notepad++"),
        ("APPDATA", "Sublime Text"),
        ("APPDATA", "Atom"),
        ("APPDATA", "Brackets"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺文本编辑器工具数据根 "
                f"{env} {leaf}")
        assert "文本编辑器工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零二批 C" in macro
    for var, leaf in (
            ("$R3", "Notepad++"),
            ("$R3", "Sublime Text"),
            ("$R3", "Atom"),
            ("$R3", "Brackets")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 文本编辑器工具数据根宏缺 {var} {leaf}")
    assert "文本编辑器工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，文本编辑器工具数据根"
        "数据目录被绕过")
def test_remote_desktop_tool_data_roots_rejected_all_faces() -> None:
    """203C: remote desktop tool data roots, all faces.

    %APPDATA%\\AnyDesk (identity, address book and
    session settings), %APPDATA%\\TeamViewer
    (partner list, connection logs and settings),
    %APPDATA%\\RustDesk (config, address book and
    session state) and %APPDATA%\\Splashtop
    (account/device and connection settings) are in
    no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes remote
    identity, address books and session settings,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零三批 C" in text, (
            f"{face} 远程桌面工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\anydesk",
        "c:\\users\\u\\appdata\\roaming\\teamviewer",
        "c:\\users\\u\\appdata\\roaming\\rustdesk",
        "c:\\users\\u\\appdata\\roaming\\splashtop",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\AnyDesk")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\TeamViewer\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\RustDesk")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Splashtop")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\AnyDesk\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\RustDesk\\JarvisData")
    assert not is_root("D:\\TeamViewer")
    assert not is_root("D:\\Splashtop")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "AnyDesk"),
        ("{userappdata}", "TeamViewer"),
        ("{userappdata}", "RustDesk"),
        ("{userappdata}", "Splashtop"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺远程桌面工具数据根 "
                f"{const} {leaf}")
        assert "远程桌面工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "AnyDesk"),
        ("APPDATA", "TeamViewer"),
        ("APPDATA", "RustDesk"),
        ("APPDATA", "Splashtop"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺远程桌面工具数据根 "
                f"{env} {leaf}")
        assert "远程桌面工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零三批 C" in macro
    for var, leaf in (
            ("$R3", "AnyDesk"),
            ("$R3", "TeamViewer"),
            ("$R3", "RustDesk"),
            ("$R3", "Splashtop")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 远程桌面工具数据根宏缺 {var} {leaf}")
    assert "远程桌面工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，远程桌面工具数据根"
        "数据目录被绕过")


def test_password_vault_tool_data_roots_rejected_all_faces() -> None:
    """204C: password vault tool data roots, all faces.

    %APPDATA%\\LastPass (vault cache, account and
    session state), %APPDATA%\\Dashlane (vault data,
    device registration and settings),
    %APPDATA%\\NordPass (vault data and account
    settings) and %APPDATA%\\RoboForm (passcards,
    identities and settings) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes vault caches, account
    state and settings, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零四批 C" in text, (
            f"{face} 密码保险库数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\lastpass",
        "c:\\users\\u\\appdata\\roaming\\dashlane",
        "c:\\users\\u\\appdata\\roaming\\nordpass",
        "c:\\users\\u\\appdata\\roaming\\roboform",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\LastPass")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Dashlane\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\NordPass")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\RoboForm")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\LastPass\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\NordPass\\JarvisData")
    assert not is_root("D:\\Dashlane")
    assert not is_root("D:\\RoboForm")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "LastPass"),
        ("{userappdata}", "Dashlane"),
        ("{userappdata}", "NordPass"),
        ("{userappdata}", "RoboForm"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺密码保险库数据根 "
                f"{const} {leaf}")
        assert "密码保险库数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "LastPass"),
        ("APPDATA", "Dashlane"),
        ("APPDATA", "NordPass"),
        ("APPDATA", "RoboForm"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺密码保险库数据根 "
                f"{env} {leaf}")
        assert "密码保险库数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零四批 C" in macro
    for var, leaf in (
            ("$R3", "LastPass"),
            ("$R3", "Dashlane"),
            ("$R3", "NordPass"),
            ("$R3", "RoboForm")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 密码保险库数据根宏缺 {var} {leaf}")
    assert "密码保险库数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，密码保险库数据根"
        "数据目录被绕过")


def test_crypto_wallet_tool_data_roots_rejected_all_faces() -> None:
    """205C: crypto wallet tool data roots, all faces.

    %APPDATA%\\Exodus (encrypted wallet, assets and
    account state), %APPDATA%\\Electrum (wallet files,
    keys and settings), %APPDATA%\\Ledger Live
    (accounts, devices and settings) and
    %APPDATA%\\Sparrow (wallets, keystores and
    settings) are in no exact set on any face. Chosen
    as program, data or backup dir, recursive
    deletion removes wallet files, keys and account
    state, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零五批 C" in text, (
            f"{face} 加密货币钱包数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\exodus",
        "c:\\users\\u\\appdata\\roaming\\electrum",
        "c:\\users\\u\\appdata\\roaming\\ledger live",
        "c:\\users\\u\\appdata\\roaming\\sparrow",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Exodus")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Electrum\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Ledger Live")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\Sparrow")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Exodus\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Electrum\\JarvisData")
    assert not is_root("D:\\Ledger Live")
    assert not is_root("D:\\Sparrow")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Exodus"),
        ("{userappdata}", "Electrum"),
        ("{userappdata}", "Ledger Live"),
        ("{userappdata}", "Sparrow"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺加密货币钱包数据根 "
                f"{const} {leaf}")
        assert "加密货币钱包数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Exodus"),
        ("APPDATA", "Electrum"),
        ("APPDATA", "Ledger Live"),
        ("APPDATA", "Sparrow"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺加密货币钱包数据根 "
                f"{env} {leaf}")
        assert "加密货币钱包数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零五批 C" in macro
    for var, leaf in (
            ("$R3", "Exodus"),
            ("$R3", "Electrum"),
            ("$R3", "Ledger Live"),
            ("$R3", "Sparrow")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 加密货币钱包数据根宏缺 {var} {leaf}")
    assert "加密货币钱包数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，加密货币钱包数据根"
        "数据目录被绕过")



def test_vpn_client_data_roots_rejected_all_faces() -> None:
    """206C: VPN client data roots, all faces.

    %LOCALAPPDATA%\\Mullvad VPN (daemon settings and
    gui_settings.json), %LOCALAPPDATA%\\NordVPN (app
    cache, account and settings state),
    %LOCALAPPDATA%\\ProtonVPN (app logs, session and
    settings) and %LOCALAPPDATA%\\ExpressVPN (app
    logs, account and settings state) are in no exact
    set on any face. Chosen as program, data or
    backup dir, recursive deletion removes VPN
    account, session and settings state, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零六批 C" in text, (
            f"{face} VPN客户端数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\mullvad vpn",
        "c:\\users\\u\\appdata\\local\\nordvpn",
        "c:\\users\\u\\appdata\\local\\protonvpn",
        "c:\\users\\u\\appdata\\local\\expressvpn",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Local\\Mullvad VPN")
    assert is_root("C:\\Users\\u\\AppData\\Local\\NordVPN\\")
    assert is_root("C:\\Users\\u\\AppData\\Local\\ProtonVPN")
    assert is_root("C:\\Users\\u\\AppData\\Local\\ExpressVPN")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Mullvad VPN\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\NordVPN\\JarvisData")
    assert not is_root("D:\\ProtonVPN")
    assert not is_root("D:\\ExpressVPN")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Mullvad VPN"),
        ("{localappdata}", "NordVPN"),
        ("{localappdata}", "ProtonVPN"),
        ("{localappdata}", "ExpressVPN"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺VPN客户端数据根 "
                f"{const} {leaf}")
        assert "VPN客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Mullvad VPN"),
        ("LOCALAPPDATA", "NordVPN"),
        ("LOCALAPPDATA", "ProtonVPN"),
        ("LOCALAPPDATA", "ExpressVPN"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺VPN客户端数据根 "
                f"{env} {leaf}")
        assert "VPN客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零六批 C" in macro
    for var, leaf in (
            ("$R4", "Mullvad VPN"),
            ("$R4", "NordVPN"),
            ("$R4", "ProtonVPN"),
            ("$R4", "ExpressVPN")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI VPN客户端数据根宏缺 {var} {leaf}")
    assert "VPN客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，VPN客户端数据根"
        "数据目录被绕过")



def test_cloud_sync_client_data_roots_rejected_all_faces() -> None:
    """207C: cloud sync client data roots, all faces.

    %LOCALAPPDATA%\\Dropbox (info.json account and
    host plus sync instance state),
    %LOCALAPPDATA%\\Google\\DriveFS (account cache,
    offline files and lost_and_found),
    %LOCALAPPDATA%\\Box\\Box (data sync database,
    cache offline files and logs) and
    %LOCALAPPDATA%\\Mega Limited\\MEGAsync (sync
    state database and encrypted config) are in no
    exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes sync
    account, instance and offline-file state, with
    no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零七批 C" in text, (
            f"{face} 云同步客户端数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\dropbox",
        "c:\\users\\u\\appdata\\local\\google\\drivefs",
        "c:\\users\\u\\appdata\\local\\box\\box",
        "c:\\users\\u\\appdata\\local\\mega limited\\megasync",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\Users\\u\\AppData\\Local\\Dropbox")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Google\\DriveFS\\")
    assert is_root("C:\\Users\\u\\AppData\\Local\\Box\\Box")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Mega Limited\\MEGAsync")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Dropbox\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Google\\DriveFS\\JarvisData")
    assert not is_root("D:\\Dropbox")
    assert not is_root("D:\\Box\\Box")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Dropbox"),
        ("{localappdata}", "Google\\DriveFS"),
        ("{localappdata}", "Box\\Box"),
        ("{localappdata}", "Mega Limited\\MEGAsync"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺云同步客户端数据根 "
                f"{const} {leaf}")
        assert "云同步客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Dropbox"),
        ("LOCALAPPDATA", "Google\\DriveFS"),
        ("LOCALAPPDATA", "Box\\Box"),
        ("LOCALAPPDATA", "Mega Limited\\MEGAsync"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺云同步客户端数据根 "
                f"{env} {leaf}")
        assert "云同步客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零七批 C" in macro
    for var, leaf in (
            ("$R4", "Dropbox"),
            ("$R4", "Google\\DriveFS"),
            ("$R4", "Box\\Box"),
            ("$R4", "Mega Limited\\MEGAsync")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 云同步客户端数据根宏缺 {var} {leaf}")
    assert "云同步客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，云同步客户端数据根"
        "数据目录被绕过")




def test_backup_client_data_roots_rejected_all_faces() -> None:
    """208C: backup client data roots, all faces.

    %ProgramData%\\Backblaze (bzdata settings, file
    lists and restore state), %ProgramData%\\Acronis
    (service logs, mirrors and installation cache),
    %ProgramData%\\Veeam (Endpoint job configuration,
    logs and CBT state) and %ProgramData%\\CrashPlan
    (.identity file, cache file/version manifests
    and logs) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes backup job, identity, catalog
    and restore state, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零八批 C" in text, (
            f"{face} 备份客户端数据根处未登记三面口径")
    roots = (
        "c:\\programdata\\backblaze",
        "c:\\programdata\\acronis",
        "c:\\programdata\\veeam",
        "c:\\programdata\\crashplan",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Backblaze")
    assert is_root("C:\\ProgramData\\Acronis\\")
    assert is_root("C:\\ProgramData\\Veeam")
    assert is_root("C:\\ProgramData\\CrashPlan")
    assert not is_root(
        "C:\\ProgramData\\Backblaze\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Veeam\\JarvisData")
    assert not is_root("D:\\Backblaze")
    assert not is_root("D:\\CrashPlan")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Backblaze"),
        ("{commonappdata}", "Acronis"),
        ("{commonappdata}", "Veeam"),
        ("{commonappdata}", "CrashPlan"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺备份客户端数据根 "
                f"{const} {leaf}")
        assert "备份客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Backblaze"),
        ("ProgramData", "Acronis"),
        ("ProgramData", "Veeam"),
        ("ProgramData", "CrashPlan"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺备份客户端数据根 "
                f"{env} {leaf}")
        assert "备份客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零八批 C" in macro
    for var, leaf in (
            ("$R7", "Backblaze"),
            ("$R7", "Acronis"),
            ("$R7", "Veeam"),
            ("$R7", "CrashPlan")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 备份客户端数据根宏缺 {var} {leaf}")
    assert "备份客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，备份客户端数据根"
        "数据目录被绕过")


def test_endpoint_security_client_data_roots_rejected_all_faces() -> None:
    """209C: endpoint security client data roots, all faces.

    %ProgramData%\\Malwarebytes (MBAMService and
    MBAMInstallerService global application data),
    %ProgramData%\\Kaspersky Lab (trace/dump files,
    reports and QB quarantine backups),
    %ProgramData%\\Sophos (Endpoint Defense forensic
    snapshots and AutoUpdate repository) and
    %ProgramData%\\AVAST Software (Avast scan reports
    and logs) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes protection state, quarantine,
    reports and update data, with no recovery.
    Reject exactly on all faces; dedicated subdirs
    and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百零九批 C" in text, (
            f"{face} 端点安全客户端数据根处未登记三面口径")
    roots = (
        "c:\\programdata\\malwarebytes",
        "c:\\programdata\\kaspersky lab",
        "c:\\programdata\\sophos",
        "c:\\programdata\\avast software",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Malwarebytes")
    assert is_root("C:\\ProgramData\\Kaspersky Lab\\")
    assert is_root("C:\\ProgramData\\Sophos")
    assert is_root("C:\\ProgramData\\AVAST Software")
    assert not is_root(
        "C:\\ProgramData\\Malwarebytes\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\Sophos\\JarvisData")
    assert not is_root("D:\\Malwarebytes")
    assert not is_root("D:\\Sophos")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Malwarebytes"),
        ("{commonappdata}", "Kaspersky Lab"),
        ("{commonappdata}", "Sophos"),
        ("{commonappdata}", "AVAST Software"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺端点安全客户端数据根 "
                f"{const} {leaf}")
        assert "端点安全客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Malwarebytes"),
        ("ProgramData", "Kaspersky Lab"),
        ("ProgramData", "Sophos"),
        ("ProgramData", "AVAST Software"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺端点安全客户端数据根 "
                f"{env} {leaf}")
        assert "端点安全客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百零九批 C" in macro
    for var, leaf in (
            ("$R7", "Malwarebytes"),
            ("$R7", "Kaspersky Lab"),
            ("$R7", "Sophos"),
            ("$R7", "AVAST Software")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 端点安全客户端数据根宏缺 {var} {leaf}")
    assert "端点安全客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，端点安全客户端数据根"
        "数据目录被绕过")



def test_game_save_world_data_roots_rejected_all_faces() -> None:
    """210C: game save and world data roots, all faces.

    %APPDATA%\\.minecraft (Minecraft world saves,
    resource packs and screenshots), %APPDATA%\\Factorio
    (saves, mods and config), %APPDATA%\\StardewValley
    (farm saves) and %APPDATA%\\Ryujinx (emulator saves,
    firmware keys and config) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes worlds, saves and mods,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十批 C" in text, (
            f"{face} 游戏存档与世界数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\.minecraft",
        "c:\\users\\u\\appdata\\roaming\\factorio",
        "c:\\users\\u\\appdata\\roaming\\stardewvalley",
        "c:\\users\\u\\appdata\\roaming\\ryujinx",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    base = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(base + "\\.minecraft")
    assert is_root(base + "\\Factorio\\")
    assert is_root(base + "\\StardewValley")
    assert is_root(base + "\\Ryujinx")
    assert not is_root(base + "\\.minecraft\\JarvisData")
    assert not is_root(base + "\\Factorio\\JarvisData")
    assert not is_root("D:\\Factorio")
    assert not is_root("D:\\Ryujinx")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", ".minecraft"),
        ("{userappdata}", "Factorio"),
        ("{userappdata}", "StardewValley"),
        ("{userappdata}", "Ryujinx"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺游戏存档与世界数据根 "
                f"{const} {leaf}")
        assert "游戏存档与世界数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", ".minecraft"),
        ("APPDATA", "Factorio"),
        ("APPDATA", "StardewValley"),
        ("APPDATA", "Ryujinx"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺游戏存档与世界数据根 "
                f"{env} {leaf}")
        assert "游戏存档与世界数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十批 C" in macro
    for var, leaf in (
            ("$R3", ".minecraft"),
            ("$R3", "Factorio"),
            ("$R3", "StardewValley"),
            ("$R3", "Ryujinx")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 游戏存档与世界数据根宏缺 {var} {leaf}")
    assert "游戏存档与世界数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，游戏存档与世界数据根"
        "数据目录被绕过")



def test_finance_accounting_client_data_roots_rejected_all_faces() -> None:
    """211C: finance and accounting client data roots, all faces.

    %APPDATA%\\GnuCash (user data, saved reports and
    config), %APPDATA%\\Quicken (application data),
    %ProgramData%\\Intuit (QuickBooks version and
    company file folders) and %ProgramData%\\Sage
    (Sage 50 Accounts data) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes ledgers, company files
    and accounting state, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十一批 C" in text, (
            f"{face} 财务记账客户端数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\gnucash",
        "c:\\users\\u\\appdata\\roaming\\quicken",
        "c:\\programdata\\intuit",
        "c:\\programdata\\sage",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\GnuCash")
    assert is_root(roaming + "\\Quicken\\")
    assert is_root("C:\\ProgramData\\Intuit")
    assert is_root("C:\\ProgramData\\Sage")
    assert not is_root(roaming + "\\GnuCash\\JarvisData")
    assert not is_root("C:\\ProgramData\\Intuit\\JarvisData")
    assert not is_root("D:\\Quicken")
    assert not is_root("D:\\Sage")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "GnuCash"),
        ("{userappdata}", "Quicken"),
        ("{commonappdata}", "Intuit"),
        ("{commonappdata}", "Sage"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺财务记账客户端数据根 "
                f"{const} {leaf}")
        assert "财务记账客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "GnuCash"),
        ("APPDATA", "Quicken"),
        ("ProgramData", "Intuit"),
        ("ProgramData", "Sage"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺财务记账客户端数据根 "
                f"{env} {leaf}")
        assert "财务记账客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十一批 C" in macro
    for var, leaf in (
            ("$R3", "GnuCash"),
            ("$R3", "Quicken"),
            ("$R7", "Intuit"),
            ("$R7", "Sage")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 财务记账客户端数据根宏缺 {var} {leaf}")
    assert "财务记账客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，财务记账客户端数据根"
        "数据目录被绕过")


def test_image_viewer_manager_data_roots_rejected_all_faces() -> None:
    """212C: image viewer and manager data roots, all faces.

    %APPDATA%\\IrfanView (i_view32.ini settings and
    recent files), %APPDATA%\\XnViewMP (xnview.ini
    settings, shortcuts and catalog database),
    %APPDATA%\\FastStone (FSIV settings and history
    databases) and %APPDATA%\\digikam (internal config
    files and downloaded models) are in no exact set
    on any face. Chosen as program, data or backup
    dir, recursive deletion removes viewer settings,
    catalogs and history databases, with no recovery.
    Reject exactly on all faces; dedicated subdirs
    and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十二批 C" in text, (
            f"{face} 图片查看与管理工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\irfanview",
        "c:\\users\\u\\appdata\\roaming\\xnviewmp",
        "c:\\users\\u\\appdata\\roaming\\faststone",
        "c:\\users\\u\\appdata\\roaming\\digikam",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\IrfanView")
    assert is_root(roaming + "\\XnViewMP\\")
    assert is_root(roaming + "\\FastStone")
    assert is_root(roaming + "\\digikam")
    assert not is_root(roaming + "\\IrfanView\\JarvisData")
    assert not is_root(roaming + "\\XnViewMP\\JarvisData")
    assert not is_root("D:\\FastStone")
    assert not is_root("D:\\digikam")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "IrfanView"),
        ("{userappdata}", "XnViewMP"),
        ("{userappdata}", "FastStone"),
        ("{userappdata}", "digikam"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺图片查看与管理工具数据根 "
                f"{const} {leaf}")
        assert "图片查看与管理工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "IrfanView"),
        ("APPDATA", "XnViewMP"),
        ("APPDATA", "FastStone"),
        ("APPDATA", "digikam"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺图片查看与管理工具数据根 "
                f"{env} {leaf}")
        assert "图片查看与管理工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十二批 C" in macro
    for var, leaf in (
            ("$R3", "IrfanView"),
            ("$R3", "XnViewMP"),
            ("$R3", "FastStone"),
            ("$R3", "digikam")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 图片查看与管理工具数据根宏缺 {var} {leaf}")
    assert "图片查看与管理工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，图片查看与管理工具数据根"
        "数据目录被绕过")



def test_virtualization_emulator_data_roots_rejected_all_faces() -> None:
    """213C: virtualization and emulator data roots, all faces.

    %USERPROFILE%\\.VirtualBox (VirtualBox.xml global
    settings and registered VM list), %APPDATA%\\VMware
    (preferences.ini and inventory), %ProgramData%\\
    BlueStacks_nxt (Engine instance Data.vhdx files and
    bluestacks.conf) and %LOCALAPPDATA%\\Genymobile
    (Genymotion user dir, virtual devices and logs) are
    in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes VM and
    emulator registrations, preferences and instance
    disks, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十三批 C" in text, (
            f"{face} 虚拟化与模拟器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\.virtualbox",
        "c:\\users\\u\\appdata\\roaming\\vmware",
        "c:\\programdata\\bluestacks_nxt",
        "c:\\users\\u\\appdata\\local\\genymobile",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    roaming = profile + "\\AppData\\Roaming"
    local = profile + "\\AppData\\Local"
    assert is_root(profile + "\\.VirtualBox")
    assert is_root(roaming + "\\VMware\\")
    assert is_root("C:\\ProgramData\\BlueStacks_nxt")
    assert is_root(local + "\\Genymobile")
    assert not is_root(profile + "\\.VirtualBox\\JarvisData")
    assert not is_root(roaming + "\\VMware\\JarvisData")
    assert not is_root("D:\\BlueStacks_nxt")
    assert not is_root("D:\\Genymobile")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".VirtualBox"),
        ("{userappdata}", "VMware"),
        ("{commonappdata}", "BlueStacks_nxt"),
        ("{localappdata}", "Genymobile"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺虚拟化与模拟器数据根 "
                f"{const} {leaf}")
        assert "虚拟化与模拟器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("USERPROFILE", ".VirtualBox"),
        ("APPDATA", "VMware"),
        ("ProgramData", "BlueStacks_nxt"),
        ("LOCALAPPDATA", "Genymobile"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺虚拟化与模拟器数据根 "
                f"{env} {leaf}")
        assert "虚拟化与模拟器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十三批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".VirtualBox"),
            ("$R3", "VMware"),
            ("$R7", "BlueStacks_nxt"),
            ("$R4", "Genymobile")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 虚拟化与模拟器数据根宏缺 {var} {leaf}")
    assert "虚拟化与模拟器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，虚拟化与模拟器数据根"
        "数据目录被绕过")


def test_screenshot_tool_data_roots_rejected_all_faces() -> None:
    """214C: screenshot tool data roots, all faces.

    %USERPROFILE%\\Documents\\ShareX (ApplicationConfig
    and HotkeysConfig settings and capture history),
    %APPDATA%\\flameshot (flameshot.ini configuration),
    %LOCALAPPDATA%\\TechSmith (Snagit user settings and
    DataStore autosaved captures) and %APPDATA%\\PicPick
    (picpick.ini settings) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes capture settings,
    history and autosaved captures, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十四批 C" in text, (
            f"{face} 截图工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\documents\\sharex",
        "c:\\users\\u\\appdata\\roaming\\flameshot",
        "c:\\users\\u\\appdata\\local\\techsmith",
        "c:\\users\\u\\appdata\\roaming\\picpick",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    roaming = profile + "\\AppData\\Roaming"
    local = profile + "\\AppData\\Local"
    assert is_root(profile + "\\Documents\\ShareX")
    assert is_root(roaming + "\\flameshot\\")
    assert is_root(local + "\\TechSmith")
    assert is_root(roaming + "\\PicPick")
    assert not is_root(profile + "\\Documents\\ShareX\\JarvisData")
    assert not is_root(roaming + "\\flameshot\\JarvisData")
    assert not is_root("D:\\TechSmith")
    assert not is_root("D:\\PicPick")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userdocs}", "ShareX"),
        ("{userappdata}", "flameshot"),
        ("{localappdata}", "TechSmith"),
        ("{userappdata}", "PicPick"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺截图工具数据根 "
                f"{const} {leaf}")
        assert "截图工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "flameshot"),
        ("LOCALAPPDATA", "TechSmith"),
        ("APPDATA", "PicPick"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        assert ('Join-Path (Join-Path $env:USERPROFILE '
                '"Documents") "ShareX"') in pred, (
            f"PS1 {label}危险根集缺截图工具数据根 ShareX")
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺截图工具数据根 "
                f"{env} {leaf}")
        assert "截图工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十四批 C" in macro
    for var, leaf in (
            ("$DOCUMENTS", "ShareX"),
            ("$R3", "flameshot"),
            ("$R4", "TechSmith"),
            ("$R3", "PicPick")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 截图工具数据根宏缺 {var} {leaf}")
    assert "截图工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，截图工具数据根"
        "数据目录被绕过")


def test_pdf_tool_data_roots_rejected_all_faces() -> None:
    """215C: PDF reader/editor tool data roots, all faces.

    %APPDATA%\\Foxit Software (Foxit PDF Reader/Editor
    predefined text and settings), %APPDATA%\\PDF-XChange
    (PDF-XChange user data, stamps and scripts),
    %APPDATA%\\Nitro (Nitro PDF Creator data) and
    %LOCALAPPDATA%\\PDF24 (PDF24 Toolbox WebView2 user
    data and crash dumps) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes PDF tool settings,
    stamps, scripts and toolbox data, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十五批 C" in text, (
            f"{face} PDF 阅读与编辑工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\foxit software",
        "c:\\users\\u\\appdata\\roaming\\pdf-xchange",
        "c:\\users\\u\\appdata\\roaming\\nitro",
        "c:\\users\\u\\appdata\\local\\pdf24",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    roaming = profile + "\\AppData\\Roaming"
    local = profile + "\\AppData\\Local"
    assert is_root(roaming + "\\Foxit Software")
    assert is_root(roaming + "\\PDF-XChange\\")
    assert is_root(roaming + "\\Nitro")
    assert is_root(local + "\\PDF24")
    assert not is_root(roaming + "\\Foxit Software\\JarvisData")
    assert not is_root(roaming + "\\PDF-XChange\\JarvisData")
    assert not is_root("D:\\Nitro")
    assert not is_root("D:\\PDF24")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Foxit Software"),
        ("{userappdata}", "PDF-XChange"),
        ("{userappdata}", "Nitro"),
        ("{localappdata}", "PDF24"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺 PDF 阅读与编辑工具"
                f"数据根 {const} {leaf}")
        assert "PDF 阅读与编辑工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Foxit Software"),
        ("APPDATA", "PDF-XChange"),
        ("APPDATA", "Nitro"),
        ("LOCALAPPDATA", "PDF24"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺 PDF 阅读与编辑工具"
                f"数据根 {env} {leaf}")
        assert "PDF 阅读与编辑工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十五批 C" in macro
    for var, leaf in (
            ("$R3", "Foxit Software"),
            ("$R3", "PDF-XChange"),
            ("$R3", "Nitro"),
            ("$R4", "PDF24")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI PDF 阅读与编辑工具数据根宏缺 {var} {leaf}")
    assert "PDF 阅读与编辑工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，PDF 阅读与编辑工具"
        "数据根数据目录被绕过")


def test_game_launcher_data_roots_rejected_all_faces() -> None:
    """216C: game launcher data roots, all faces.

    %LOCALAPPDATA%\\EpicGamesLauncher (Epic Games
    Launcher Saved config, logs and webcache),
    %LOCALAPPDATA%\\Battle.net (Battle.net app local
    data and cache), %LOCALAPPDATA%\\Ubisoft Game
    Launcher (Ubisoft Connect cache, settings and
    logs) and %LOCALAPPDATA%\\GOG.com (GOG Galaxy
    storage, settings, databases and webcache) are
    in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    launcher settings, library state and local data,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十六批 C" in text, (
            f"{face} 游戏启动器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\epicgameslauncher",
        "c:\\users\\u\\appdata\\local\\battle.net",
        "c:\\users\\u\\appdata\\local\\ubisoft game launcher",
        "c:\\users\\u\\appdata\\local\\gog.com",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    local = profile + "\\AppData\\Local"
    assert is_root(local + "\\EpicGamesLauncher")
    assert is_root(local + "\\Battle.net\\")
    assert is_root(local + "\\Ubisoft Game Launcher")
    assert is_root(local + "\\GOG.com")
    assert not is_root(local + "\\EpicGamesLauncher\\JarvisData")
    assert not is_root(local + "\\Ubisoft Game Launcher\\JarvisData")
    assert not is_root("D:\\Battle.net")
    assert not is_root("D:\\GOG.com")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "EpicGamesLauncher"),
        ("{localappdata}", "Battle.net"),
        ("{localappdata}", "Ubisoft Game Launcher"),
        ("{localappdata}", "GOG.com"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺游戏启动器"
                f"数据根 {const} {leaf}")
        assert "游戏启动器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "EpicGamesLauncher"),
        ("LOCALAPPDATA", "Battle.net"),
        ("LOCALAPPDATA", "Ubisoft Game Launcher"),
        ("LOCALAPPDATA", "GOG.com"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺游戏启动器"
                f"数据根 {env} {leaf}")
        assert "游戏启动器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十六批 C" in macro
    for var, leaf in (
            ("$R4", "EpicGamesLauncher"),
            ("$R4", "Battle.net"),
            ("$R4", "Ubisoft Game Launcher"),
            ("$R4", "GOG.com")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 游戏启动器数据根宏缺 {var} {leaf}")
    assert "游戏启动器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，游戏启动器"
        "数据根数据目录被绕过")



def test_science_education_tool_data_roots_rejected_all_faces() -> None:
    """217C: science/education tool data roots, all faces.

    %LOCALAPPDATA%\\OpenSCAD (user config, templates
    and colour schemes), %LOCALAPPDATA%\\MuseScore
    (MuseScore4 workspaces, extensions and local
    score copies), %APPDATA%\\Stellarium (config.ini
    and user data/scripts) and %APPDATA%\\GeoGebra
    (Classic 6 settings) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes tool settings,
    workspaces and user data, with no recovery.
    Reject exactly on all faces; dedicated subdirs
    and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十七批 C" in text, (
            f"{face} 科教创作工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\openscad",
        "c:\\users\\u\\appdata\\local\\musescore",
        "c:\\users\\u\\appdata\\roaming\\stellarium",
        "c:\\users\\u\\appdata\\roaming\\geogebra",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    local = profile + "\\AppData\\Local"
    roaming = profile + "\\AppData\\Roaming"
    assert is_root(local + "\\OpenSCAD")
    assert is_root(local + "\\MuseScore\\")
    assert is_root(roaming + "\\Stellarium")
    assert is_root(roaming + "\\GeoGebra")
    assert not is_root(local + "\\OpenSCAD\\JarvisData")
    assert not is_root(roaming + "\\Stellarium\\JarvisData")
    assert not is_root("D:\\MuseScore")
    assert not is_root("D:\\GeoGebra")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "OpenSCAD"),
        ("{localappdata}", "MuseScore"),
        ("{userappdata}", "Stellarium"),
        ("{userappdata}", "GeoGebra"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺科教创作工具"
                f"数据根 {const} {leaf}")
        assert "科教创作工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "OpenSCAD"),
        ("LOCALAPPDATA", "MuseScore"),
        ("APPDATA", "Stellarium"),
        ("APPDATA", "GeoGebra"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺科教创作工具"
                f"数据根 {env} {leaf}")
        assert "科教创作工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十七批 C" in macro
    for var, leaf in (
            ("$R4", "OpenSCAD"),
            ("$R4", "MuseScore"),
            ("$R3", "Stellarium"),
            ("$R3", "GeoGebra")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 科教创作工具数据根宏缺 {var} {leaf}")
    assert "科教创作工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，科教创作工具"
        "数据根数据目录被绕过")




def test_video_editor_tool_data_roots_rejected_all_faces() -> None:
    """218C: video editor tool data roots, all faces.

    %LOCALAPPDATA%\\kdenlive (library clips and
    effect templates), %APPDATA%\\LosslessCut
    (settings, shortcuts, logs and cache in
    config.json), %LOCALAPPDATA%\\CapCut (User Data
    draft projects and cache) and
    %LOCALAPPDATA%\\Meltytech (Shotcut log, cache
    and presets under Meltytech\\Shotcut) are in no
    exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes
    editor settings, libraries, presets and draft
    projects, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十八批 C" in text, (
            f"{face} 视频剪辑工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\kdenlive",
        "c:\\users\\u\\appdata\\roaming\\losslesscut",
        "c:\\users\\u\\appdata\\local\\capcut",
        "c:\\users\\u\\appdata\\local\\meltytech",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    local = profile + "\\AppData\\Local"
    roaming = profile + "\\AppData\\Roaming"
    assert is_root(local + "\\kdenlive")
    assert is_root(roaming + "\\LosslessCut\\")
    assert is_root(local + "\\CapCut")
    assert is_root(local + "\\Meltytech")
    assert not is_root(local + "\\kdenlive\\JarvisData")
    assert not is_root(roaming + "\\LosslessCut\\JarvisData")
    assert not is_root("D:\\CapCut")
    assert not is_root("D:\\Meltytech")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "kdenlive"),
        ("{userappdata}", "LosslessCut"),
        ("{localappdata}", "CapCut"),
        ("{localappdata}", "Meltytech"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺视频剪辑工具"
                f"数据根 {const} {leaf}")
        assert "视频剪辑工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "kdenlive"),
        ("APPDATA", "LosslessCut"),
        ("LOCALAPPDATA", "CapCut"),
        ("LOCALAPPDATA", "Meltytech"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺视频剪辑工具"
                f"数据根 {env} {leaf}")
        assert "视频剪辑工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十八批 C" in macro
    for var, leaf in (
            ("$R4", "kdenlive"),
            ("$R3", "LosslessCut"),
            ("$R4", "CapCut"),
            ("$R4", "Meltytech")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 视频剪辑工具数据根宏缺 {var} {leaf}")
    assert "视频剪辑工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，视频剪辑工具"
        "数据根数据目录被绕过")




def test_raw_photo_editor_tool_data_roots_rejected_all_faces() -> None:
    """219C: RAW photo editor tool data roots, all faces.

    %LOCALAPPDATA%\\darktable (configuration
    darktablerc, databases data.db and library.db,
    styles and backups), %LOCALAPPDATA%\\RawTherapee
    (options settings, custom processing profiles,
    camconst.json and dynamic profile rules),
    %LOCALAPPDATA%\\CaptureOne (presets, workspaces,
    style brushes and catalog backups) and
    %LOCALAPPDATA%\\DxO (PhotoLab presets, optics
    modules and user configuration) are in no exact
    set on any face. Chosen as program, data or
    backup dir, recursive deletion removes editor
    configuration, library databases, presets and
    backups, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百一十九批 C" in text, (
            f"{face} RAW 照片编辑工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\darktable",
        "c:\\users\\u\\appdata\\local\\rawtherapee",
        "c:\\users\\u\\appdata\\local\\captureone",
        "c:\\users\\u\\appdata\\local\\dxo",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    local = profile + "\\AppData\\Local"
    assert is_root(local + "\\darktable")
    assert is_root(local + "\\RawTherapee\\")
    assert is_root(local + "\\CaptureOne")
    assert is_root(local + "\\DxO")
    assert not is_root(local + "\\darktable\\JarvisData")
    assert not is_root(local + "\\RawTherapee\\JarvisData")
    assert not is_root("D:\\CaptureOne")
    assert not is_root("D:\\DxO")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "darktable"),
        ("{localappdata}", "RawTherapee"),
        ("{localappdata}", "CaptureOne"),
        ("{localappdata}", "DxO"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺 RAW 照片编辑工具"
                f"数据根 {const} {leaf}")
        assert "RAW 照片编辑工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "darktable"),
        ("LOCALAPPDATA", "RawTherapee"),
        ("LOCALAPPDATA", "CaptureOne"),
        ("LOCALAPPDATA", "DxO"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺 RAW 照片编辑工具"
                f"数据根 {env} {leaf}")
        assert "RAW 照片编辑工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百一十九批 C" in macro
    for var, leaf in (
            ("$R4", "darktable"),
            ("$R4", "RawTherapee"),
            ("$R4", "CaptureOne"),
            ("$R4", "DxO")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI RAW 照片编辑工具数据根宏缺 {var} {leaf}")
    assert "RAW 照片编辑工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，RAW 照片编辑工具"
        "数据根数据目录被绕过")




def test_mind_map_diagram_tool_data_roots_rejected_all_faces() -> None:
    """220C: mind-map and diagram tool data roots, all faces.

    %APPDATA%\\draw.io (desktop user data folder:
    config.json, editor configuration and settings,
    Local Storage, plugins and backups),
    %APPDATA%\\Freeplane (per-version user directory:
    auto.properties settings and keyboard bindings,
    scripts and logs), %APPDATA%\\yWorks\\yEd (yEd
    application settings settings.xml, realizers.xml
    and user palettes) and %LOCALAPPDATA%\\TheBrain
    (MetaDB\\TheBrainMeta.db, preferences and logs)
    are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes diagram and mind-map tool settings,
    scripts, palettes and metadata databases, with
    no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十批 C" in text, (
            f"{face} 思维导图与图表工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\draw.io",
        "c:\\users\\u\\appdata\\roaming\\freeplane",
        "c:\\users\\u\\appdata\\roaming\\yworks\\yed",
        "c:\\users\\u\\appdata\\local\\thebrain",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    profile = "C:\\Users\\u"
    roaming = profile + "\\AppData\\Roaming"
    local = profile + "\\AppData\\Local"
    assert is_root(roaming + "\\draw.io")
    assert is_root(roaming + "\\Freeplane\\")
    assert is_root(roaming + "\\yWorks\\yEd")
    assert is_root(local + "\\TheBrain")
    assert not is_root(roaming + "\\draw.io\\JarvisData")
    assert not is_root(roaming + "\\yWorks\\yEd\\JarvisData")
    assert not is_root("D:\\Freeplane")
    assert not is_root("D:\\TheBrain")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "draw.io"),
        ("{userappdata}", "Freeplane"),
        ("{userappdata}", "yWorks\\yEd"),
        ("{localappdata}", "TheBrain"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺思维导图与图表工具"
                f"数据根 {const} {leaf}")
        assert "思维导图与图表工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "draw.io"),
        ("APPDATA", "Freeplane"),
        ("APPDATA", "yWorks\\yEd"),
        ("LOCALAPPDATA", "TheBrain"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺思维导图与图表工具"
                f"数据根 {env} {leaf}")
        assert "思维导图与图表工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十批 C" in macro
    for var, leaf in (
            ("$R3", "draw.io"),
            ("$R3", "Freeplane"),
            ("$R3", "yWorks\\yEd"),
            ("$R4", "TheBrain")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 思维导图与图表工具数据根宏缺 {var} {leaf}")
    assert "思维导图与图表工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，思维导图与图表工具"
        "数据根数据目录被绕过")




def test_translation_tool_data_roots_rejected_all_faces() -> None:
    """221C: translation tool data roots, all faces.

    %APPDATA%\\OmegaT (configuration folder: omegat.prefs
    preferences, filters.xml, scripts and plugins),
    %APPDATA%\\MemoQ (preferences, dock layout, ignore
    lists and Log\\MemoQLite.log), %APPDATA%\\Trados
    (Trados Studio user settings, user profiles and
    plugins) and %APPDATA%\\Virtaal (settings, tm.db
    translation memory database and unsaved recovery
    copies) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes translation tool settings, translation
    memories, profiles and plugins, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十一批 C" in text, (
            f"{face} 翻译工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\omegat",
        "c:\\users\\u\\appdata\\roaming\\memoq",
        "c:\\users\\u\\appdata\\roaming\\trados",
        "c:\\users\\u\\appdata\\roaming\\virtaal",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\OmegaT")
    assert is_root(roaming + "\\MemoQ\\")
    assert is_root(roaming + "\\Trados")
    assert is_root(roaming + "\\Virtaal")
    assert not is_root(roaming + "\\OmegaT\\JarvisData")
    assert not is_root(roaming + "\\Trados\\JarvisData")
    assert not is_root("D:\\MemoQ")
    assert not is_root("D:\\Virtaal")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "OmegaT"),
        ("{userappdata}", "MemoQ"),
        ("{userappdata}", "Trados"),
        ("{userappdata}", "Virtaal"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺翻译工具"
                f"数据根 {const} {leaf}")
        assert "翻译工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "OmegaT"),
        ("APPDATA", "MemoQ"),
        ("APPDATA", "Trados"),
        ("APPDATA", "Virtaal"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺翻译工具"
                f"数据根 {env} {leaf}")
        assert "翻译工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十一批 C" in macro
    for var, leaf in (
            ("$R3", "OmegaT"),
            ("$R3", "MemoQ"),
            ("$R3", "Trados"),
            ("$R3", "Virtaal")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 翻译工具数据根宏缺 {var} {leaf}")
    assert "翻译工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，翻译工具"
        "数据根数据目录被绕过")




def test_genealogy_tool_data_roots_rejected_all_faces() -> None:
    """222C: genealogy tool data roots, all faces.

    %APPDATA%\\RootsMagic (RootsMagicUser.xml program
    settings, folder settings and recent lists),
    %APPDATA%\\Calico Pie (Family Historian settings),
    %APPDATA%\\Incline Software (Ancestral Quest
    ancquest.ini settings) and %LOCALAPPDATA%\\gramps
    (Gramps user directory: gramps.ini preferences,
    grampsdb family-tree databases and plugins) are in
    no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes genealogy
    tool settings, databases and plugins, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十二批 C" in text, (
            f"{face} 家谱工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\rootsmagic",
        "c:\\users\\u\\appdata\\roaming\\calico pie",
        "c:\\users\\u\\appdata\\roaming\\incline software",
        "c:\\users\\u\\appdata\\local\\gramps",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\RootsMagic")
    assert is_root(roaming + "\\Calico Pie\\")
    assert is_root(roaming + "\\Incline Software")
    assert is_root(local + "\\gramps")
    assert not is_root(roaming + "\\RootsMagic\\JarvisData")
    assert not is_root(local + "\\gramps\\JarvisData")
    assert not is_root("D:\\Calico Pie")
    assert not is_root("D:\\gramps")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "RootsMagic"),
        ("{userappdata}", "Calico Pie"),
        ("{userappdata}", "Incline Software"),
        ("{localappdata}", "gramps"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺家谱工具"
                f"数据根 {const} {leaf}")
        assert "家谱工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "RootsMagic"),
        ("APPDATA", "Calico Pie"),
        ("APPDATA", "Incline Software"),
        ("LOCALAPPDATA", "gramps"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺家谱工具"
                f"数据根 {env} {leaf}")
        assert "家谱工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十二批 C" in macro
    for var, leaf in (
            ("$R3", "RootsMagic"),
            ("$R3", "Calico Pie"),
            ("$R3", "Incline Software"),
            ("$R4", "gramps")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 家谱工具数据根宏缺 {var} {leaf}")
    assert "家谱工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，家谱工具"
        "数据根数据目录被绕过")




def test_reference_manager_data_roots_rejected_all_faces() -> None:
    """223C: reference manager data roots, all faces.

    %APPDATA%\\EndNote (EndNote preferences, Searches
    saved searches and Logs), %APPDATA%\\Swiss Academic
    Software (Citavi StartupSettings pointer to the
    user data folder), %LOCALAPPDATA%\\Mendeley Ltd
    (Mendeley Desktop library database and Downloaded
    PDFs) and %LOCALAPPDATA%\\org.jabref (JabRef
    backups, Lucene full-text index and ssl store) are
    in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    reference manager settings, libraries and backups,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十三批 C" in text, (
            f"{face} 文献管理工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\endnote",
        "c:\\users\\u\\appdata\\roaming\\swiss academic software",
        "c:\\users\\u\\appdata\\local\\mendeley ltd",
        "c:\\users\\u\\appdata\\local\\org.jabref",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\EndNote")
    assert is_root(roaming + "\\Swiss Academic Software\\")
    assert is_root(local + "\\Mendeley Ltd")
    assert is_root(local + "\\org.jabref")
    assert not is_root(roaming + "\\EndNote\\JarvisData")
    assert not is_root(local + "\\org.jabref\\JarvisData")
    assert not is_root("D:\\EndNote")
    assert not is_root("D:\\org.jabref")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "EndNote"),
        ("{userappdata}", "Swiss Academic Software"),
        ("{localappdata}", "Mendeley Ltd"),
        ("{localappdata}", "org.jabref"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺文献管理工具"
                f"数据根 {const} {leaf}")
        assert "文献管理工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "EndNote"),
        ("APPDATA", "Swiss Academic Software"),
        ("LOCALAPPDATA", "Mendeley Ltd"),
        ("LOCALAPPDATA", "org.jabref"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺文献管理工具"
                f"数据根 {env} {leaf}")
        assert "文献管理工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十三批 C" in macro
    for var, leaf in (
            ("$R3", "EndNote"),
            ("$R3", "Swiss Academic Software"),
            ("$R4", "Mendeley Ltd"),
            ("$R4", "org.jabref")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 文献管理工具数据根宏缺 {var} {leaf}")
    assert "文献管理工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，文献管理工具"
        "数据根数据目录被绕过")




def test_task_project_manager_data_roots_rejected_all_faces() -> None:
    """224C: task/project manager data roots, all faces.

    %APPDATA%\\Todoist (Todoist desktop app data and
    offline cache), %APPDATA%\\Asana (Asana desktop
    profile and cache), %APPDATA%\\ClickUp (ClickUp
    desktop Preferences, clipboard history and cache)
    and %APPDATA%\\Linear (Linear desktop Cache, Code
    Cache and GPUCache) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes task/project manager
    settings, offline data and caches, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十四批 C" in text, (
            f"{face} 任务项目管理工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\todoist",
        "c:\\users\\u\\appdata\\roaming\\asana",
        "c:\\users\\u\\appdata\\roaming\\clickup",
        "c:\\users\\u\\appdata\\roaming\\linear",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Todoist")
    assert is_root(roaming + "\\Asana\\")
    assert is_root(roaming + "\\ClickUp")
    assert is_root(roaming + "\\Linear")
    assert not is_root(roaming + "\\Todoist\\JarvisData")
    assert not is_root(roaming + "\\Linear\\JarvisData")
    assert not is_root("D:\\Todoist")
    assert not is_root("D:\\Linear")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Todoist"),
        ("{userappdata}", "Asana"),
        ("{userappdata}", "ClickUp"),
        ("{userappdata}", "Linear"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺任务项目管理工具"
                f"数据根 {const} {leaf}")
        assert "任务项目管理工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Todoist"),
        ("APPDATA", "Asana"),
        ("APPDATA", "ClickUp"),
        ("APPDATA", "Linear"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺任务项目管理工具"
                f"数据根 {env} {leaf}")
        assert "任务项目管理工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十四批 C" in macro
    for var, leaf in (
            ("$R3", "Todoist"),
            ("$R3", "Asana"),
            ("$R3", "ClickUp"),
            ("$R3", "Linear")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 任务项目管理工具数据根宏缺 {var} {leaf}")
    assert "任务项目管理工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，任务项目管理工具"
        "数据根数据目录被绕过")




def test_music_streaming_client_data_roots_rejected_all_faces() -> None:
    """225C: music streaming client data roots, all faces.

    %APPDATA%\\TIDAL (TIDAL desktop settings and
    Cache), %APPDATA%\\deezer-desktop (Deezer desktop
    offline-download Cache), %LOCALAPPDATA%\\Qobuz
    (Qobuz desktop program and data) and
    %LOCALAPPDATA%\\Amazon Music (Amazon Music local
    Data cache) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes music streaming client settings,
    offline data and caches, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十五批 C" in text, (
            f"{face} 音乐流媒体客户端数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\tidal",
        "c:\\users\\u\\appdata\\roaming\\deezer-desktop",
        "c:\\users\\u\\appdata\\local\\qobuz",
        "c:\\users\\u\\appdata\\local\\amazon music",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\TIDAL")
    assert is_root(roaming + "\\deezer-desktop\\")
    assert is_root(local + "\\Qobuz")
    assert is_root(local + "\\Amazon Music")
    assert not is_root(roaming + "\\TIDAL\\JarvisData")
    assert not is_root(local + "\\Amazon Music\\JarvisData")
    assert not is_root("D:\\TIDAL")
    assert not is_root("D:\\Qobuz")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "TIDAL"),
        ("{userappdata}", "deezer-desktop"),
        ("{localappdata}", "Qobuz"),
        ("{localappdata}", "Amazon Music"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺音乐流媒体客户端"
                f"数据根 {const} {leaf}")
        assert "音乐流媒体客户端数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "TIDAL"),
        ("APPDATA", "deezer-desktop"),
        ("LOCALAPPDATA", "Qobuz"),
        ("LOCALAPPDATA", "Amazon Music"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺音乐流媒体客户端"
                f"数据根 {env} {leaf}")
        assert "音乐流媒体客户端数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十五批 C" in macro
    for var, leaf in (
            ("$R3", "TIDAL"),
            ("$R3", "deezer-desktop"),
            ("$R4", "Qobuz"),
            ("$R4", "Amazon Music")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 音乐流媒体客户端数据根宏缺 {var} {leaf}")
    assert "音乐流媒体客户端数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，音乐流媒体客户端"
        "数据根数据目录被绕过")




def test_subtitle_editing_transcription_tool_data_roots_rejected_all_faces() -> None:
    """226C: subtitle editing/transcription roots, all faces.

    %APPDATA%\\Subtitle Edit (Subtitle Edit installed
    data folder, settings and downloaded components),
    %APPDATA%\\Aegisub (Aegisub user config, automatic
    backups and automation scripts), %APPDATA%\\Gaupol
    (Gaupol Windows profile directory) and
    %LOCALAPPDATA%\\Buzz (Buzz transcription model
    cache) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes subtitle editing and transcription tool
    settings, backups, scripts and model caches, with
    no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十六批 C" in text, (
            f"{face} 字幕编辑与转写工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\subtitle edit",
        "c:\\users\\u\\appdata\\roaming\\aegisub",
        "c:\\users\\u\\appdata\\roaming\\gaupol",
        "c:\\users\\u\\appdata\\local\\buzz",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Subtitle Edit")
    assert is_root(roaming + "\\Aegisub\\")
    assert is_root(roaming + "\\Gaupol")
    assert is_root(local + "\\Buzz")
    assert not is_root(roaming + "\\Subtitle Edit\\JarvisData")
    assert not is_root(local + "\\Buzz\\JarvisData")
    assert not is_root("D:\\Aegisub")
    assert not is_root("D:\\Gaupol")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Subtitle Edit"),
        ("{userappdata}", "Aegisub"),
        ("{userappdata}", "Gaupol"),
        ("{localappdata}", "Buzz"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺字幕编辑与转写工具"
                f"数据根 {const} {leaf}")
        assert "字幕编辑与转写工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Subtitle Edit"),
        ("APPDATA", "Aegisub"),
        ("APPDATA", "Gaupol"),
        ("LOCALAPPDATA", "Buzz"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺字幕编辑与转写工具"
                f"数据根 {env} {leaf}")
        assert "字幕编辑与转写工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十六批 C" in macro
    for var, leaf in (
            ("$R3", "Subtitle Edit"),
            ("$R3", "Aegisub"),
            ("$R3", "Gaupol"),
            ("$R4", "Buzz")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 字幕编辑与转写工具数据根宏缺 {var} {leaf}")
    assert "字幕编辑与转写工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，字幕编辑与转写工具"
        "数据根数据目录被绕过")




def test_music_library_tagging_tool_data_roots_rejected_all_faces() -> None:
    """227C: music library/tagging roots, all faces.

    %APPDATA%\\MusicBee (MusicBee settings, library
    preferences and plugins), %APPDATA%\\Mp3tag
    (Mp3tag standard-install configuration folder),
    %APPDATA%\\MusicBrainz (Picard.ini settings) and
    %LOCALAPPDATA%\\Strawberry (Strawberry collection
    covers and library data) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes music library and
    tagging tool settings, library data, plugins and
    covers, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十七批 C" in text, (
            f"{face} 音乐库管理与标签工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\musicbee",
        "c:\\users\\u\\appdata\\roaming\\mp3tag",
        "c:\\users\\u\\appdata\\roaming\\musicbrainz",
        "c:\\users\\u\\appdata\\local\\strawberry",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\MusicBee")
    assert is_root(roaming + "\\Mp3tag\\")
    assert is_root(roaming + "\\MusicBrainz")
    assert is_root(local + "\\Strawberry")
    assert not is_root(roaming + "\\MusicBee\\JarvisData")
    assert not is_root(local + "\\Strawberry\\JarvisData")
    assert not is_root("D:\\Mp3tag")
    assert not is_root("D:\\MusicBrainz")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "MusicBee"),
        ("{userappdata}", "Mp3tag"),
        ("{userappdata}", "MusicBrainz"),
        ("{localappdata}", "Strawberry"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺音乐库管理与标签工具"
                f"数据根 {const} {leaf}")
        assert "音乐库管理与标签工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "MusicBee"),
        ("APPDATA", "Mp3tag"),
        ("APPDATA", "MusicBrainz"),
        ("LOCALAPPDATA", "Strawberry"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺音乐库管理与标签工具"
                f"数据根 {env} {leaf}")
        assert "音乐库管理与标签工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十七批 C" in macro
    for var, leaf in (
            ("$R3", "MusicBee"),
            ("$R3", "Mp3tag"),
            ("$R3", "MusicBrainz"),
            ("$R4", "Strawberry")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 音乐库管理与标签工具数据根宏缺 {var} {leaf}")
    assert "音乐库管理与标签工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，音乐库管理与标签工具"
        "数据根数据目录被绕过")


def test_rss_feed_reader_data_roots_rejected_all_faces() -> None:
    """228C: RSS feed reader data roots, all faces.

    %APPDATA%\\Fluent Reader (Fluent Reader
    subscriptions and reading state),
    %LOCALAPPDATA%\\RSS Guard 5 (RSS Guard user
    data, config and database),
    %LOCALAPPDATA%\\QuiteRss (QuiteRSS feeds.db
    subscription database) and
    %LOCALAPPDATA%\\FeedDemon (FeedDemon
    subscriptions and watches data) are in no exact
    set on any face. Chosen as program, data or
    backup dir, recursive deletion removes RSS feed
    reader subscriptions, reading state, config and
    databases, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十八批 C" in text, (
            f"{face} RSS订阅阅读器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\fluent reader",
        "c:\\users\\u\\appdata\\local\\rss guard 5",
        "c:\\users\\u\\appdata\\local\\quiterss",
        "c:\\users\\u\\appdata\\local\\feeddemon",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Fluent Reader")
    assert is_root(local + "\\RSS Guard 5\\")
    assert is_root(local + "\\QuiteRss")
    assert is_root(local + "\\FeedDemon")
    assert not is_root(roaming + "\\Fluent Reader\\JarvisData")
    assert not is_root(local + "\\RSS Guard 5\\JarvisData")
    assert not is_root("D:\\QuiteRss")
    assert not is_root("D:\\FeedDemon")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Fluent Reader"),
        ("{localappdata}", "RSS Guard 5"),
        ("{localappdata}", "QuiteRss"),
        ("{localappdata}", "FeedDemon"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺RSS订阅阅读器"
                f"数据根 {const} {leaf}")
        assert "RSS订阅阅读器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Fluent Reader"),
        ("LOCALAPPDATA", "RSS Guard 5"),
        ("LOCALAPPDATA", "QuiteRss"),
        ("LOCALAPPDATA", "FeedDemon"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺RSS订阅阅读器"
                f"数据根 {env} {leaf}")
        assert "RSS订阅阅读器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十八批 C" in macro
    for var, leaf in (
            ("$R3", "Fluent Reader"),
            ("$R4", "RSS Guard 5"),
            ("$R4", "QuiteRss"),
            ("$R4", "FeedDemon")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI RSS订阅阅读器数据根宏缺 {var} {leaf}")
    assert "RSS订阅阅读器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，RSS订阅阅读器"
        "数据根数据目录被绕过")


def test_terminal_emulator_data_roots_rejected_all_faces() -> None:
    """229C: terminal emulator data roots, all faces.

    %APPDATA%\\alacritty (Alacritty alacritty.toml
    configuration), %APPDATA%\\Tabby (Tabby config.yaml
    profiles and settings), %APPDATA%\\Hyper (Hyper
    .hyper.js configuration and plugins) and
    %APPDATA%\\electerm (electerm saved connections,
    settings and database) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes terminal emulator
    configuration, profiles, plugins, saved
    connections and databases, with no recovery.
    Reject exactly on all faces; dedicated subdirs
    and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百二十九批 C" in text, (
            f"{face} 终端模拟器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\alacritty",
        "c:\\users\\u\\appdata\\roaming\\tabby",
        "c:\\users\\u\\appdata\\roaming\\hyper",
        "c:\\users\\u\\appdata\\roaming\\electerm",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\alacritty")
    assert is_root(roaming + "\\Tabby\\")
    assert is_root(roaming + "\\Hyper")
    assert is_root(roaming + "\\electerm")
    assert not is_root(roaming + "\\alacritty\\JarvisData")
    assert not is_root(roaming + "\\Tabby\\JarvisData")
    assert not is_root("D:\\Hyper")
    assert not is_root("D:\\electerm")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "alacritty"),
        ("{userappdata}", "Tabby"),
        ("{userappdata}", "Hyper"),
        ("{userappdata}", "electerm"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺终端模拟器"
                f"数据根 {const} {leaf}")
        assert "终端模拟器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "alacritty"),
        ("APPDATA", "Tabby"),
        ("APPDATA", "Hyper"),
        ("APPDATA", "electerm"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺终端模拟器"
                f"数据根 {env} {leaf}")
        assert "终端模拟器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百二十九批 C" in macro
    for var, leaf in (
            ("$R3", "alacritty"),
            ("$R3", "Tabby"),
            ("$R3", "Hyper"),
            ("$R3", "electerm")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 终端模拟器数据根宏缺 {var} {leaf}")
    assert "终端模拟器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，终端模拟器"
        "数据根数据目录被绕过")


def test_dj_software_data_roots_rejected_all_faces() -> None:
    """230C: DJ software data roots, all faces.

    %LOCALAPPDATA%\\VirtualDJ (VirtualDJ database.xml,
    settings, playlists and history), %LOCALAPPDATA%\\
    Serato (Serato library database, history and
    preferences), %LOCALAPPDATA%\\Native Instruments\\
    Traktor (Traktor streaming and analysis data) and
    %APPDATA%\\Pioneer\\rekordbox6 (rekordbox library
    database, cues and playlists) are in no exact set
    on any face. Chosen as program, data or backup
    dir, recursive deletion removes DJ library
    databases, playlists, cue points, history and
    settings, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十批 C" in text, (
            f"{face} DJ软件数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\virtualdj",
        "c:\\users\\u\\appdata\\local\\serato",
        "c:\\users\\u\\appdata\\local\\native instruments\\traktor",
        "c:\\users\\u\\appdata\\roaming\\pioneer\\rekordbox6",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\VirtualDJ")
    assert is_root(local + "\\Serato\\")
    assert is_root(local + "\\Native Instruments\\Traktor")
    assert is_root(roaming + "\\Pioneer\\rekordbox6")
    assert not is_root(local + "\\VirtualDJ\\JarvisData")
    assert not is_root(local + "\\Serato\\JarvisData")
    assert not is_root("D:\\VirtualDJ")
    assert not is_root("D:\\Serato")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "VirtualDJ"),
        ("{localappdata}", "Serato"),
        ("{localappdata}", "Native Instruments\\Traktor"),
        ("{userappdata}", "Pioneer\\rekordbox6"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺DJ软件"
                f"数据根 {const} {leaf}")
        assert "DJ软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "VirtualDJ"),
        ("LOCALAPPDATA", "Serato"),
        ("LOCALAPPDATA", "Native Instruments\\Traktor"),
        ("APPDATA", "Pioneer\\rekordbox6"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺DJ软件"
                f"数据根 {env} {leaf}")
        assert "DJ软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十批 C" in macro
    for var, leaf in (
            ("$R4", "VirtualDJ"),
            ("$R4", "Serato"),
            ("$R4", "Native Instruments\\Traktor"),
            ("$R3", "Pioneer\\rekordbox6")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI DJ软件数据根宏缺 {var} {leaf}")
    assert "DJ软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，DJ软件"
        "数据根数据目录被绕过")


def test_peripheral_config_data_roots_rejected_all_faces() -> None:
    """231C: peripheral configuration software data roots.

    %LOCALAPPDATA%\\LGHUB (Logitech G HUB settings.db,
    device profiles and settings), %LOCALAPPDATA%\\
    Razer (Razer Synapse local device data),
    %APPDATA%\\Corsair (CORSAIR iCUE profiles and
    CUE Backup) and %APPDATA%\\Elgato\\StreamDeck
    (Stream Deck profiles and profile backups) are
    in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    peripheral profiles, macros, lighting and
    settings, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十一批 C" in text, (
            f"{face} 外设配置软件数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\lghub",
        "c:\\users\\u\\appdata\\local\\razer",
        "c:\\users\\u\\appdata\\roaming\\corsair",
        "c:\\users\\u\\appdata\\roaming\\elgato\\streamdeck",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\LGHUB")
    assert is_root(local + "\\Razer\\")
    assert is_root(roaming + "\\Corsair")
    assert is_root(roaming + "\\Elgato\\StreamDeck")
    assert not is_root(local + "\\LGHUB\\JarvisData")
    assert not is_root(roaming + "\\Corsair\\JarvisData")
    assert not is_root("D:\\LGHUB")
    assert not is_root("D:\\Corsair")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "LGHUB"),
        ("{localappdata}", "Razer"),
        ("{userappdata}", "Corsair"),
        ("{userappdata}", "Elgato\\StreamDeck"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺外设配置软件"
                f"数据根 {const} {leaf}")
        assert "外设配置软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "LGHUB"),
        ("LOCALAPPDATA", "Razer"),
        ("APPDATA", "Corsair"),
        ("APPDATA", "Elgato\\StreamDeck"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺外设配置软件"
                f"数据根 {env} {leaf}")
        assert "外设配置软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十一批 C" in macro
    for var, leaf in (
            ("$R4", "LGHUB"),
            ("$R4", "Razer"),
            ("$R3", "Corsair"),
            ("$R3", "Elgato\\StreamDeck")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 外设配置软件数据根宏缺 {var} {leaf}")
    assert "外设配置软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，外设配置软件"
        "数据根数据目录被绕过")


def test_font_manager_data_roots_rejected_all_faces() -> None:
    """232C: font manager tool data roots.

    %APPDATA%\\FontBase (FontBase collections, tags
    and settings), %LOCALAPPDATA%\\Extensis\\
    Connect Fonts (Connect Fonts font vault),
    %LOCALAPPDATA%\\Extensis\\Suitcase Fusion
    (Suitcase Fusion font vault) and %APPDATA%\\
    Proxima Software\\FontExpert (FontExpert
    known-fonts database and library data) are in
    no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    font collections, vaults, tags and settings,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十二批 C" in text, (
            f"{face} 字体管理工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\fontbase",
        "c:\\users\\u\\appdata\\local\\extensis\\connect fonts",
        "c:\\users\\u\\appdata\\local\\extensis\\suitcase fusion",
        "c:\\users\\u\\appdata\\roaming\\proxima software\\fontexpert",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\FontBase")
    assert is_root(local + "\\Extensis\\Connect Fonts\\")
    assert is_root(local + "\\Extensis\\Suitcase Fusion")
    assert is_root(roaming + "\\Proxima Software\\FontExpert")
    assert not is_root(roaming + "\\FontBase\\JarvisData")
    assert not is_root(
        local + "\\Extensis\\Connect Fonts\\JarvisData")
    assert not is_root("D:\\FontBase")
    assert not is_root("D:\\Extensis\\Connect Fonts")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "FontBase"),
        ("{localappdata}", "Extensis\\Connect Fonts"),
        ("{localappdata}", "Extensis\\Suitcase Fusion"),
        ("{userappdata}", "Proxima Software\\FontExpert"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺字体管理工具"
                f"数据根 {const} {leaf}")
        assert "字体管理工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "FontBase"),
        ("LOCALAPPDATA", "Extensis\\Connect Fonts"),
        ("LOCALAPPDATA", "Extensis\\Suitcase Fusion"),
        ("APPDATA", "Proxima Software\\FontExpert"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺字体管理工具"
                f"数据根 {env} {leaf}")
        assert "字体管理工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十二批 C" in macro
    for var, leaf in (
            ("$R3", "FontBase"),
            ("$R4", "Extensis\\Connect Fonts"),
            ("$R4", "Extensis\\Suitcase Fusion"),
            ("$R3", "Proxima Software\\FontExpert")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 字体管理工具数据根宏缺 {var} {leaf}")
    assert "字体管理工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，字体管理工具"
        "数据根数据目录被绕过")


def test_home_media_server_data_roots_rejected_all_faces() -> None:
    """233C: home media server data roots.

    %LOCALAPPDATA%\\Plex Media Server (Plex library
    database, metadata and settings),
    %APPDATA%\\Emby-Server (Emby Server system and
    programdata: configuration, users, databases,
    plugins and metadata), %ProgramData%\\Jellyfin\\
    Server (Jellyfin data directory: library
    database, config and logs) and %ProgramData%\\
    UMS (Universal Media Server profile directory:
    UMS.conf, WEB.conf and media database) are in
    no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    media library databases, metadata, users and
    server settings, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十三批 C" in text, (
            f"{face} 家庭媒体服务器数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\plex media server",
        "c:\\users\\u\\appdata\\roaming\\emby-server",
        "c:\\programdata\\jellyfin\\server",
        "c:\\programdata\\ums",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\Plex Media Server")
    assert is_root(roaming + "\\Emby-Server\\")
    assert is_root("C:\\ProgramData\\Jellyfin\\Server")
    assert is_root("C:\\ProgramData\\UMS")
    assert not is_root(local + "\\Plex Media Server\\JarvisData")
    assert not is_root("C:\\ProgramData\\Jellyfin\\Server\\JarvisData")
    assert not is_root("D:\\Plex Media Server")
    assert not is_root("D:\\Jellyfin\\Server")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Plex Media Server"),
        ("{userappdata}", "Emby-Server"),
        ("{commonappdata}", "Jellyfin\\Server"),
        ("{commonappdata}", "UMS"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺家庭媒体服务器"
                f"数据根 {const} {leaf}")
        assert "家庭媒体服务器数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Plex Media Server"),
        ("APPDATA", "Emby-Server"),
        ("ProgramData", "Jellyfin\\Server"),
        ("ProgramData", "UMS"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺家庭媒体服务器"
                f"数据根 {env} {leaf}")
        assert "家庭媒体服务器数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十三批 C" in macro
    for var, leaf in (
            ("$R4", "Plex Media Server"),
            ("$R3", "Emby-Server"),
            ("$R7", "Jellyfin\\Server"),
            ("$R7", "UMS")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 家庭媒体服务器数据根宏缺 {var} {leaf}")
    assert "家庭媒体服务器数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，家庭媒体服务器"
        "数据根数据目录被绕过")


def test_amateur_radio_tool_data_roots_rejected_all_faces() -> None:
    """234C: amateur radio tool data roots.

    %LOCALAPPDATA%\\WSJT-X (WSJT-X logs and other
    writable files), %USERPROFILE%\\fldigi.files
    (fldigi configuration, macros and logs),
    %APPDATA%\\Log4OM2 (Log4OM configuration and
    data structures) and %APPDATA%\\GridTracker2
    (settings, backup logs and callsign databases)
    are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes station logs, configuration, macros and
    settings, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十四批 C" in text, (
            f"{face} 业余无线电工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\wsjt-x",
        "c:\\users\\u\\fldigi.files",
        "c:\\users\\u\\appdata\\roaming\\log4om2",
        "c:\\users\\u\\appdata\\roaming\\gridtracker2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\WSJT-X")
    assert is_root("C:\\Users\\u\\fldigi.files\\")
    assert is_root(roaming + "\\Log4OM2")
    assert is_root(roaming + "\\GridTracker2")
    assert not is_root(local + "\\WSJT-X\\JarvisData")
    assert not is_root(roaming + "\\GridTracker2\\JarvisData")
    assert not is_root("D:\\WSJT-X")
    assert not is_root("D:\\fldigi.files")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "WSJT-X"),
        ("{%USERPROFILE}", "fldigi.files"),
        ("{userappdata}", "Log4OM2"),
        ("{userappdata}", "GridTracker2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺业余无线电工具"
                f"数据根 {const} {leaf}")
        assert "业余无线电工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "WSJT-X"),
        ("USERPROFILE", "fldigi.files"),
        ("APPDATA", "Log4OM2"),
        ("APPDATA", "GridTracker2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺业余无线电工具"
                f"数据根 {env} {leaf}")
        assert "业余无线电工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十四批 C" in macro
    for var, leaf in (
            ("$R4", "WSJT-X"),
            ("$PROFILE", "fldigi.files"),
            ("$R3", "Log4OM2"),
            ("$R3", "GridTracker2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 业余无线电工具数据根宏缺 {var} {leaf}")
    assert "业余无线电工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，业余无线电工具"
        "数据根数据目录被绕过")


def test_astrophotography_tool_data_roots_rejected_all_faces() -> None:
    """235C: astrophotography tool data roots.

    %LOCALAPPDATA%\\NINA (N.I.N.A. profiles, plugins
    and logs), %LOCALAPPDATA%\\siril (Siril config and
    annotation catalogues), %APPDATA%\\SharpCap
    (capture profiles and sensor analysis data) and
    %LOCALAPPDATA%\\PHD2 (dark libraries, bad-pixel
    maps and logs) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes profiles, configuration,
    catalogues and calibration data, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十五批 C" in text, (
            f"{face} 天文摄影工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\nina",
        "c:\\users\\u\\appdata\\local\\siril",
        "c:\\users\\u\\appdata\\roaming\\sharpcap",
        "c:\\users\\u\\appdata\\local\\phd2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\NINA")
    assert is_root(local + "\\siril\\")
    assert is_root(roaming + "\\SharpCap")
    assert is_root(local + "\\PHD2")
    assert not is_root(local + "\\NINA\\JarvisData")
    assert not is_root(roaming + "\\SharpCap\\JarvisData")
    assert not is_root("D:\\NINA")
    assert not is_root("D:\\siril")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "NINA"),
        ("{localappdata}", "siril"),
        ("{userappdata}", "SharpCap"),
        ("{localappdata}", "PHD2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺天文摄影工具"
                f"数据根 {const} {leaf}")
        assert "天文摄影工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "NINA"),
        ("LOCALAPPDATA", "siril"),
        ("APPDATA", "SharpCap"),
        ("LOCALAPPDATA", "PHD2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺天文摄影工具"
                f"数据根 {env} {leaf}")
        assert "天文摄影工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十五批 C" in macro
    for var, leaf in (
            ("$R4", "NINA"),
            ("$R4", "siril"),
            ("$R3", "SharpCap"),
            ("$R4", "PHD2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 天文摄影工具数据根宏缺 {var} {leaf}")
    assert "天文摄影工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，天文摄影工具"
        "数据根数据目录被绕过")


def test_label_printing_tool_data_roots_rejected_all_faces() -> None:
    """236C: label printing tool data roots.

    %LOCALAPPDATA%\\DYMO (DYMO Connect settings and
    reset folder), %PROGRAMDATA%\\NiceLabel
    (NiceLabel system folder and product.config),
    %PROGRAMDATA%\\Zebra Technologies (ZebraDesigner
    3 system data) and %PROGRAMDATA%\\Brady Corp
    (Brady Workstation AddinsData, logs and GHS
    database) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes settings, system configuration,
    add-in data and databases, with no recovery.
    Reject exactly on all faces; dedicated subdirs
    and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十六批 C" in text, (
            f"{face} 标签打印工具数据根处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\dymo",
        "c:\\programdata\\nicelabel",
        "c:\\programdata\\zebra technologies",
        "c:\\programdata\\brady corp",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    program_data = "C:\\ProgramData"
    assert is_root(local + "\\DYMO")
    assert is_root(program_data + "\\NiceLabel\\")
    assert is_root(program_data + "\\Zebra Technologies")
    assert is_root(program_data + "\\Brady Corp")
    assert not is_root(local + "\\DYMO\\JarvisData")
    assert not is_root(program_data + "\\NiceLabel\\JarvisData")
    assert not is_root("D:\\DYMO")
    assert not is_root("D:\\NiceLabel")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "DYMO"),
        ("{commonappdata}", "NiceLabel"),
        ("{commonappdata}", "Zebra Technologies"),
        ("{commonappdata}", "Brady Corp"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺标签打印工具"
                f"数据根 {const} {leaf}")
        assert "标签打印工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "DYMO"),
        ("ProgramData", "NiceLabel"),
        ("ProgramData", "Zebra Technologies"),
        ("ProgramData", "Brady Corp"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺标签打印工具"
                f"数据根 {env} {leaf}")
        assert "标签打印工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十六批 C" in macro
    for var, leaf in (
            ("$R4", "DYMO"),
            ("$R7", "NiceLabel"),
            ("$R7", "Zebra Technologies"),
            ("$R7", "Brady Corp")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 标签打印工具数据根宏缺 {var} {leaf}")
    assert "标签打印工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，标签打印工具"
        "数据根数据目录被绕过")


def test_laser_cnc_tool_data_roots_rejected_all_faces() -> None:
    """237C: laser engraving and CNC tool data roots.

    %LOCALAPPDATA%\\LightBurn (LightBurn preferences
    and device profiles), %APPDATA%\\xTool Creative
    Space (XCS cache and Local Storage),
    %PROGRAMDATA%\\Vectric (VCarve application data,
    tool database and postprocessors) and
    %APPDATA%\\gSender (gSender config and logs) are
    in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    preferences, device profiles, tool databases,
    postprocessors and machine config, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十七批 C" in text, (
            f"{face} 激光雕刻与CNC加工工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\lightburn",
        "c:\\users\\u\\appdata\\roaming\\xtool creative space",
        "c:\\programdata\\vectric",
        "c:\\users\\u\\appdata\\roaming\\gsender",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    program_data = "C:\\ProgramData"
    assert is_root(local + "\\LightBurn")
    assert is_root(roaming + "\\xTool Creative Space\\")
    assert is_root(program_data + "\\Vectric")
    assert is_root(roaming + "\\gSender")
    assert not is_root(local + "\\LightBurn\\JarvisData")
    assert not is_root(program_data + "\\Vectric\\JarvisData")
    assert not is_root("D:\\LightBurn")
    assert not is_root("D:\\Vectric")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "LightBurn"),
        ("{userappdata}", "xTool Creative Space"),
        ("{commonappdata}", "Vectric"),
        ("{userappdata}", "gSender"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺激光雕刻与CNC加工"
                f"工具数据根 {const} {leaf}")
        assert "激光雕刻与CNC加工工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "LightBurn"),
        ("APPDATA", "xTool Creative Space"),
        ("ProgramData", "Vectric"),
        ("APPDATA", "gSender"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺激光雕刻与CNC加工"
                f"工具数据根 {env} {leaf}")
        assert "激光雕刻与CNC加工工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十七批 C" in macro
    for var, leaf in (
            ("$R4", "LightBurn"),
            ("$R3", "xTool Creative Space"),
            ("$R7", "Vectric"),
            ("$R3", "gSender")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 激光雕刻与CNC加工工具数据根宏缺 "
            f"{var} {leaf}")
    assert "激光雕刻与CNC加工工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，激光雕刻与CNC加工"
        "工具数据根数据目录被绕过")


def test_drone_ground_station_tool_data_roots_rejected_all_faces() -> None:
    """238C: drone ground station and flight-controller tool data roots.

    %APPDATA%\\org.qgroundcontrol (QGroundControl.ini
    settings), %PROGRAMDATA%\\Mission Planner (cross-user
    map/elevation caches and parameter cache),
    %LOCALAPPDATA%\\betaflight-configurator (NW.js User
    Data config) and %APPDATA%\\DJI Assistant 2 (upgrade
    logs) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes ground-station settings, caches and logs,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十八批 C" in text, (
            f"{face} 无人机地面站与飞控配置工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\org.qgroundcontrol",
        "c:\\programdata\\mission planner",
        "c:\\users\\u\\appdata\\local\\betaflight-configurator",
        "c:\\users\\u\\appdata\\roaming\\dji assistant 2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    program_data = "C:\\ProgramData"
    assert is_root(roaming + "\\org.qgroundcontrol")
    assert is_root(program_data + "\\Mission Planner\\")
    assert is_root(local + "\\betaflight-configurator")
    assert is_root(roaming + "\\DJI Assistant 2")
    assert not is_root(roaming + "\\org.qgroundcontrol\\JarvisData")
    assert not is_root(program_data + "\\Mission Planner\\JarvisData")
    assert not is_root("D:\\org.qgroundcontrol")
    assert not is_root("D:\\Mission Planner")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "org.qgroundcontrol"),
        ("{commonappdata}", "Mission Planner"),
        ("{localappdata}", "betaflight-configurator"),
        ("{userappdata}", "DJI Assistant 2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺无人机地面站与飞控"
                f"配置工具数据根 {const} {leaf}")
        assert "无人机地面站与飞控配置工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "org.qgroundcontrol"),
        ("ProgramData", "Mission Planner"),
        ("LOCALAPPDATA", "betaflight-configurator"),
        ("APPDATA", "DJI Assistant 2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺无人机地面站与飞控"
                f"配置工具数据根 {env} {leaf}")
        assert "无人机地面站与飞控配置工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十八批 C" in macro
    for var, leaf in (
            ("$R3", "org.qgroundcontrol"),
            ("$R7", "Mission Planner"),
            ("$R4", "betaflight-configurator"),
            ("$R3", "DJI Assistant 2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 无人机地面站与飞控配置工具数据根宏缺 "
            f"{var} {leaf}")
    assert "无人机地面站与飞控配置工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，无人机地面站与飞控"
        "配置工具数据根数据目录被绕过")


def test_cycling_training_tool_data_roots_rejected_all_faces() -> None:
    """239C: cycling training and endurance analysis tool data roots.

    %LOCALAPPDATA%\\Zwift (Activities/Logs/Workouts),
    %APPDATA%\\TrainerRoad (local app data),
    %APPDATA%\\goldencheetah.org (GoldenCheetah.ini system
    settings) and %LOCALAPPDATA%\\MyWhoosh (activity FIT
    cache) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes training activities, workouts, settings and
    caches, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百三十九批 C" in text, (
            f"{face} 骑行训练与运动数据分析工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\zwift",
        "c:\\users\\u\\appdata\\roaming\\trainerroad",
        "c:\\users\\u\\appdata\\roaming\\goldencheetah.org",
        "c:\\users\\u\\appdata\\local\\mywhoosh",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\Zwift")
    assert is_root(roaming + "\\TrainerRoad\\")
    assert is_root(roaming + "\\goldencheetah.org")
    assert is_root(local + "\\MyWhoosh")
    assert not is_root(local + "\\Zwift\\JarvisData")
    assert not is_root(roaming + "\\TrainerRoad\\JarvisData")
    assert not is_root("D:\\Zwift")
    assert not is_root("D:\\TrainerRoad")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Zwift"),
        ("{userappdata}", "TrainerRoad"),
        ("{userappdata}", "goldencheetah.org"),
        ("{localappdata}", "MyWhoosh"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺骑行训练与运动数据"
                f"分析工具数据根 {const} {leaf}")
        assert "骑行训练与运动数据分析工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Zwift"),
        ("APPDATA", "TrainerRoad"),
        ("APPDATA", "goldencheetah.org"),
        ("LOCALAPPDATA", "MyWhoosh"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺骑行训练与运动数据"
                f"分析工具数据根 {env} {leaf}")
        assert "骑行训练与运动数据分析工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百三十九批 C" in macro
    for var, leaf in (
            ("$R4", "Zwift"),
            ("$R3", "TrainerRoad"),
            ("$R3", "goldencheetah.org"),
            ("$R4", "MyWhoosh")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 骑行训练与运动数据分析工具数据根宏缺 "
            f"{var} {leaf}")
    assert "骑行训练与运动数据分析工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，骑行训练与运动数据"
        "分析工具数据根数据目录被绕过")


def test_flight_planning_sim_companion_tool_data_roots_rejected_all_faces() -> None:
    """240C: flight planning and flight-sim companion tool data roots.

    %APPDATA%\\ABarthel (Little Navmap settings, databases
    and logbook), %APPDATA%\\Navigraph Charts
    (window-state.json and logs), %APPDATA%\\Orbx\\Volanta
    (logs and plugins) and %APPDATA%\\HiFi (Active Sky
    AS_FS data) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes flight plans, logbooks, settings, plugins and
    weather data, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十批 C" in text, (
            f"{face} 航空飞行计划与飞行模拟辅助工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\abarthel",
        "c:\\users\\u\\appdata\\roaming\\navigraph charts",
        "c:\\users\\u\\appdata\\roaming\\orbx\\volanta",
        "c:\\users\\u\\appdata\\roaming\\hifi",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\ABarthel")
    assert is_root(roaming + "\\Navigraph Charts\\")
    assert is_root(roaming + "\\Orbx\\Volanta")
    assert is_root(roaming + "\\HiFi")
    assert not is_root(roaming + "\\ABarthel\\JarvisData")
    assert not is_root(roaming + "\\Navigraph Charts\\JarvisData")
    assert not is_root("D:\\ABarthel")
    assert not is_root("D:\\Navigraph Charts")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "ABarthel"),
        ("{userappdata}", "Navigraph Charts"),
        ("{userappdata}", "Orbx\\Volanta"),
        ("{userappdata}", "HiFi"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺航空飞行计划与飞行"
                f"模拟辅助工具数据根 {const} {leaf}")
        assert "航空飞行计划与飞行模拟辅助工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "ABarthel"),
        ("APPDATA", "Navigraph Charts"),
        ("APPDATA", "Orbx\\Volanta"),
        ("APPDATA", "HiFi"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺航空飞行计划与飞行"
                f"模拟辅助工具数据根 {env} {leaf}")
        assert "航空飞行计划与飞行模拟辅助工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十批 C" in macro
    for var, leaf in (
            ("$R3", "ABarthel"),
            ("$R3", "Navigraph Charts"),
            ("$R3", "Orbx\\Volanta"),
            ("$R3", "HiFi")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 航空飞行计划与飞行模拟辅助工具数据根宏缺 "
            f"{var} {leaf}")
    assert "航空飞行计划与飞行模拟辅助工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，航空飞行计划与飞行"
        "模拟辅助工具数据根数据目录被绕过")


def test_chess_go_analysis_tool_data_roots_rejected_all_faces() -> None:
    """241C: chess and go playing and analysis tool data roots.

    %APPDATA%\\ChessBase (Engines.UCI engine settings),
    %APPDATA%\\Sabaki (go SGF editor settings, engines and
    logs), %APPDATA%\\Ogatak (go GUI data) and
    %APPDATA%\\HIARCS Chess (opening book, learning files
    and autosaved games) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes engine settings, game records,
    analysis data and opening books, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十一批 C" in text, (
            f"{face} 棋类对弈与分析工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\chessbase",
        "c:\\users\\u\\appdata\\roaming\\sabaki",
        "c:\\users\\u\\appdata\\roaming\\ogatak",
        "c:\\users\\u\\appdata\\roaming\\hiarcs chess",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\ChessBase")
    assert is_root(roaming + "\\Sabaki\\")
    assert is_root(roaming + "\\Ogatak")
    assert is_root(roaming + "\\HIARCS Chess")
    assert not is_root(roaming + "\\ChessBase\\JarvisData")
    assert not is_root(roaming + "\\Sabaki\\JarvisData")
    assert not is_root("D:\\ChessBase")
    assert not is_root("D:\\Sabaki")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "ChessBase"),
        ("{userappdata}", "Sabaki"),
        ("{userappdata}", "Ogatak"),
        ("{userappdata}", "HIARCS Chess"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺棋类对弈与分析工具数据根"
                f"{const} {leaf}")
        assert "棋类对弈与分析工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "ChessBase"),
        ("APPDATA", "Sabaki"),
        ("APPDATA", "Ogatak"),
        ("APPDATA", "HIARCS Chess"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺棋类对弈与分析工具数据根"
                f"{env} {leaf}")
        assert "棋类对弈与分析工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十一批 C" in macro
    for var, leaf in (
            ("$R3", "ChessBase"),
            ("$R3", "Sabaki"),
            ("$R3", "Ogatak"),
            ("$R3", "HIARCS Chess")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 棋类对弈与分析工具数据根宏缺 "
            f"{var} {leaf}")
    assert "棋类对弈与分析工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，棋类对弈与分析工具数据根"
        "数据目录被绕过")


def test_virtual_tabletop_rpg_map_tool_data_roots_rejected_all_faces() -> None:
    """242C: virtual tabletop and RPG map tool data roots.

    %APPDATA%\\SmiteWorks\\Fantasy Grounds (campaigns,
    characters, extensions, modules, rulesets and tokens),
    %LOCALAPPDATA%\\FoundryVTT (worlds, modules, systems
    and config), %APPDATA%\\Dungeondraft (config and
    asset packs) and %APPDATA%\\Wonderdraft (asset packs,
    brushes and themes) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes campaigns, worlds, map assets and
    settings, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十二批 C" in text, (
            f"{face} 虚拟桌面跑团与地图制作工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\smiteworks\\fantasy grounds",
        "c:\\users\\u\\appdata\\local\\foundryvtt",
        "c:\\users\\u\\appdata\\roaming\\dungeondraft",
        "c:\\users\\u\\appdata\\roaming\\wonderdraft",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\SmiteWorks\\Fantasy Grounds")
    assert is_root(local + "\\FoundryVTT\\")
    assert is_root(roaming + "\\Dungeondraft")
    assert is_root(roaming + "\\Wonderdraft")
    assert not is_root(
        roaming + "\\SmiteWorks\\Fantasy Grounds\\JarvisData")
    assert not is_root(local + "\\FoundryVTT\\JarvisData")
    assert not is_root("D:\\Dungeondraft")
    assert not is_root("D:\\Wonderdraft")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "SmiteWorks\\Fantasy Grounds"),
        ("{localappdata}", "FoundryVTT"),
        ("{userappdata}", "Dungeondraft"),
        ("{userappdata}", "Wonderdraft"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺虚拟桌面跑团与地图制作工具"
                f"数据根{const} {leaf}")
        assert "虚拟桌面跑团与地图制作工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "SmiteWorks\\Fantasy Grounds"),
        ("LOCALAPPDATA", "FoundryVTT"),
        ("APPDATA", "Dungeondraft"),
        ("APPDATA", "Wonderdraft"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺虚拟桌面跑团与地图制作工具"
                f"数据根{env} {leaf}")
        assert "虚拟桌面跑团与地图制作工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十二批 C" in macro
    for var, leaf in (
            ("$R3", "SmiteWorks\\Fantasy Grounds"),
            ("$R4", "FoundryVTT"),
            ("$R3", "Dungeondraft"),
            ("$R3", "Wonderdraft")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 虚拟桌面跑团与地图制作工具数据根宏缺 "
            f"{var} {leaf}")
    assert "虚拟桌面跑团与地图制作工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，虚拟桌面跑团与地图制作工具"
        "数据根数据目录被绕过")


def test_game_mod_manager_tool_data_roots_rejected_all_faces() -> None:
    """243C: game mod manager tool data roots.

    %APPDATA%\\Vortex (mod archives, staging, downloads
    and config), %APPDATA%\\r2modmanPlus-local (per-game
    profiles, cache and config), %APPDATA%\\Thunderstore
    Mod Manager (DataFolder per-game profiles and cache)
    and %APPDATA%\\CurseForge (agent, logs and settings
    cache) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes mod archives, profiles, cache and settings,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十三批 C" in text, (
            f"{face} 游戏模组管理器工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\vortex",
        "c:\\users\\u\\appdata\\roaming\\r2modmanplus-local",
        "c:\\users\\u\\appdata\\roaming\\thunderstore mod manager",
        "c:\\users\\u\\appdata\\roaming\\curseforge",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Vortex")
    assert is_root(roaming + "\\r2modmanPlus-local\\")
    assert is_root(roaming + "\\Thunderstore Mod Manager")
    assert is_root(roaming + "\\CurseForge")
    assert not is_root(roaming + "\\Vortex\\JarvisData")
    assert not is_root(roaming + "\\CurseForge\\JarvisData")
    assert not is_root("D:\\Vortex")
    assert not is_root("D:\\CurseForge")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Vortex"),
        ("{userappdata}", "r2modmanPlus-local"),
        ("{userappdata}", "Thunderstore Mod Manager"),
        ("{userappdata}", "CurseForge"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺游戏模组管理器工具"
                f"数据根{const} {leaf}")
        assert "游戏模组管理器工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Vortex"),
        ("APPDATA", "r2modmanPlus-local"),
        ("APPDATA", "Thunderstore Mod Manager"),
        ("APPDATA", "CurseForge"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺游戏模组管理器工具"
                f"数据根{env} {leaf}")
        assert "游戏模组管理器工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十三批 C" in macro
    for var, leaf in (
            ("$R3", "Vortex"),
            ("$R3", "r2modmanPlus-local"),
            ("$R3", "Thunderstore Mod Manager"),
            ("$R3", "CurseForge")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 游戏模组管理器工具数据根宏缺 "
            f"{var} {leaf}")
    assert "游戏模组管理器工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，游戏模组管理器工具"
        "数据根数据目录被绕过")


def test_comic_reader_manager_tool_data_roots_rejected_all_faces() -> None:
    """244C: comic reader and manager tool data roots.

    %LOCALAPPDATA%\\YACReader (library settings and
    reading data), %APPDATA%\\cYo\\ComicRack (library
    database, scripts and settings), %APPDATA%\\cYo\\
    ComicRack Community Edition (library database,
    scripts and settings) and %APPDATA%\\OpenComic
    (library, bookmarks and settings) are in no exact
    set on any face. Chosen as program, data or backup
    dir, recursive deletion removes library data,
    scripts, bookmarks and settings, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十四批 C" in text, (
            f"{face} 漫画阅读与管理工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\yacreader",
        "c:\\users\\u\\appdata\\roaming\\cyo\\comicrack",
        "c:\\users\\u\\appdata\\roaming\\cyo\\"
        "comicrack community edition",
        "c:\\users\\u\\appdata\\roaming\\opencomic",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\YACReader")
    assert is_root(roaming + "\\cYo\\ComicRack\\")
    assert is_root(roaming + "\\cYo\\ComicRack Community Edition")
    assert is_root(roaming + "\\OpenComic")
    assert not is_root(local + "\\YACReader\\JarvisData")
    assert not is_root(roaming + "\\OpenComic\\JarvisData")
    assert not is_root("D:\\YACReader")
    assert not is_root("D:\\OpenComic")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "YACReader"),
        ("{userappdata}", "cYo\\ComicRack"),
        ("{userappdata}", "cYo\\ComicRack Community Edition"),
        ("{userappdata}", "OpenComic"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺漫画阅读与管理工具"
                f"数据根{const} {leaf}")
        assert "漫画阅读与管理工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "YACReader"),
        ("APPDATA", "cYo\\ComicRack"),
        ("APPDATA", "cYo\\ComicRack Community Edition"),
        ("APPDATA", "OpenComic"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺漫画阅读与管理工具"
                f"数据根{env} {leaf}")
        assert "漫画阅读与管理工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十四批 C" in macro
    for var, leaf in (
            ("$R4", "YACReader"),
            ("$R3", "cYo\\ComicRack"),
            ("$R3", "cYo\\ComicRack Community Edition"),
            ("$R3", "OpenComic")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 漫画阅读与管理工具数据根宏缺 "
            f"{var} {leaf}")
    assert "漫画阅读与管理工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，漫画阅读与管理工具"
        "数据根数据目录被绕过")



def test_ebook_reader_editor_tool_data_roots_rejected_all_faces() -> None:
    """245C: ebook reader and editor tool data roots.

    %LOCALAPPDATA%\\sigil-ebook\\sigil (preferences,
    dictionaries, templates and workspace), %APPDATA%\\
    EDRLab.ThoriumReader (imported publications, library
    database, bookmarks and annotations), %APPDATA%\\
    koodo-reader (library books, covers, config database,
    notes and progress) and %LOCALAPPDATA%\\Kobo\\Kobo
    Desktop Edition (synced kepub books and Kobo.sqlite)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    preferences, publications, library data, notes and
    settings, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十五批 C" in text, (
            f"{face} 电子书阅读与编辑工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\sigil-ebook\\sigil",
        "c:\\users\\u\\appdata\\roaming\\edrlab.thoriumreader",
        "c:\\users\\u\\appdata\\roaming\\koodo-reader",
        "c:\\users\\u\\appdata\\local\\kobo\\"
        "kobo desktop edition",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\sigil-ebook\\sigil")
    assert is_root(roaming + "\\EDRLab.ThoriumReader\\")
    assert is_root(roaming + "\\koodo-reader")
    assert is_root(local + "\\Kobo\\Kobo Desktop Edition")
    assert not is_root(local + "\\sigil-ebook\\sigil\\JarvisData")
    assert not is_root(roaming + "\\koodo-reader\\JarvisData")
    assert not is_root("D:\\sigil")
    assert not is_root("D:\\koodo-reader")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "sigil-ebook\\sigil"),
        ("{userappdata}", "EDRLab.ThoriumReader"),
        ("{userappdata}", "koodo-reader"),
        ("{localappdata}", "Kobo\\Kobo Desktop Edition"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺电子书阅读与编辑工具"
                f"数据根{const} {leaf}")
        assert "电子书阅读与编辑工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "sigil-ebook\\sigil"),
        ("APPDATA", "EDRLab.ThoriumReader"),
        ("APPDATA", "koodo-reader"),
        ("LOCALAPPDATA", "Kobo\\Kobo Desktop Edition"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺电子书阅读与编辑工具"
                f"数据根{env} {leaf}")
        assert "电子书阅读与编辑工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十五批 C" in macro
    for var, leaf in (
            ("$R4", "sigil-ebook\\sigil"),
            ("$R3", "EDRLab.ThoriumReader"),
            ("$R3", "koodo-reader"),
            ("$R4", "Kobo\\Kobo Desktop Edition")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 电子书阅读与编辑工具数据根宏缺 "
            f"{var} {leaf}")
    assert "电子书阅读与编辑工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，电子书阅读与编辑工具"
        "数据根数据目录被绕过")


def test_recipe_manager_tool_data_roots_rejected_all_faces() -> None:
    """246C: recipe manager tool data roots.

    %LOCALAPPDATA%\\Paprika Recipe Manager 3 (recipe
    database, photos, meal plans and grocery lists),
    %LOCALAPPDATA%\\DVO\\Cook'n (recipe database workspace,
    cookbooks and settings), %LOCALAPPDATA%\\Radium
    Technologies\\Living Cookbook (recipe database,
    ingredients and settings) and %ProgramData%\\MasterCook
    20 (MC World data, cookbooks and collections state) are
    in no exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes recipes,
    databases, meal plans and settings, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十六批 C" in text, (
            f"{face} 食谱管理软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\paprika recipe manager 3",
        "c:\\users\\u\\appdata\\local\\dvo\\cook'n",
        "c:\\users\\u\\appdata\\local\\radium technologies\\"
        "living cookbook",
        "c:\\programdata\\mastercook 20",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(local + "\\Paprika Recipe Manager 3")
    assert is_root(local + "\\DVO\\Cook'n\\")
    assert is_root(local + "\\Radium Technologies\\Living Cookbook")
    assert is_root("C:\\ProgramData\\MasterCook 20")
    assert not is_root(local + "\\Paprika Recipe Manager 3\\JarvisData")
    assert not is_root(local + "\\DVO\\Cook'n\\JarvisData")
    assert not is_root("D:\\Paprika Recipe Manager 3")
    assert not is_root("D:\\MasterCook 20")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Paprika Recipe Manager 3"),
        ("{localappdata}", "DVO\\Cook''n"),
        ("{localappdata}", "Radium Technologies\\Living Cookbook"),
        ("{commonappdata}", "MasterCook 20"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺食谱管理软件"
                f"数据根{const} {leaf}")
        assert "食谱管理软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Paprika Recipe Manager 3"),
        ("LOCALAPPDATA", "DVO\\Cook'n"),
        ("LOCALAPPDATA", "Radium Technologies\\Living Cookbook"),
        ("ProgramData", "MasterCook 20"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺食谱管理软件"
                f"数据根{env} {leaf}")
        assert "食谱管理软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十六批 C" in macro
    for var, leaf in (
            ("$R4", "Paprika Recipe Manager 3"),
            ("$R4", "DVO\\Cook'n"),
            ("$R4", "Radium Technologies\\Living Cookbook"),
            ("$R7", "MasterCook 20")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 食谱管理软件数据根宏缺 "
            f"{var} {leaf}")
    assert "食谱管理软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，食谱管理软件"
        "数据根数据目录被绕过")


def test_embroidery_digitizing_tool_data_roots_rejected_all_faces() -> None:
    """247C: embroidery digitizing tool data roots.

    %ProgramData%\\Wilcom\\Hatch Embroidery (custom fonts,
    assets and version state), %ProgramData%\\Wilcom\\
    EmbroideryStudio (design templates and custom assets),
    %ProgramData%\\BERNINA\\BERNINA Embroidery (borders,
    fonts, motifs, stamps, templates and defaults) and
    %APPDATA%\\EMBIRD64 (user data, plug-ins and settings)
    are in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes embroidery
    assets, templates, fonts and settings, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十七批 C" in text, (
            f"{face} 刺绣制版软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\programdata\\wilcom\\hatch embroidery",
        "c:\\programdata\\wilcom\\embroiderystudio",
        "c:\\programdata\\bernina\\bernina embroidery",
        "c:\\users\\u\\appdata\\roaming\\embird64",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root("C:\\ProgramData\\Wilcom\\Hatch Embroidery")
    assert is_root("C:\\ProgramData\\Wilcom\\EmbroideryStudio\\")
    assert is_root("C:\\ProgramData\\BERNINA\\BERNINA Embroidery")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\EMBIRD64")
    assert not is_root(
        "C:\\ProgramData\\Wilcom\\Hatch Embroidery\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\EMBIRD64\\JarvisData")
    assert not is_root("D:\\Hatch Embroidery")
    assert not is_root("D:\\EMBIRD64")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "Wilcom\\Hatch Embroidery"),
        ("{commonappdata}", "Wilcom\\EmbroideryStudio"),
        ("{commonappdata}", "BERNINA\\BERNINA Embroidery"),
        ("{userappdata}", "EMBIRD64"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺刺绣制版软件"
                f"数据根{const} {leaf}")
        assert "刺绣制版软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "Wilcom\\Hatch Embroidery"),
        ("ProgramData", "Wilcom\\EmbroideryStudio"),
        ("ProgramData", "BERNINA\\BERNINA Embroidery"),
        ("APPDATA", "EMBIRD64"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺刺绣制版软件"
                f"数据根{env} {leaf}")
        assert "刺绣制版软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十七批 C" in macro
    for var, leaf in (
            ("$R7", "Wilcom\\Hatch Embroidery"),
            ("$R7", "Wilcom\\EmbroideryStudio"),
            ("$R7", "BERNINA\\BERNINA Embroidery"),
            ("$R3", "EMBIRD64")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 刺绣制版软件数据根宏缺 "
            f"{var} {leaf}")
    assert "刺绣制版软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，刺绣制版软件"
        "数据根数据目录被绕过")


def test_home_design_tool_data_roots_rejected_all_faces() -> None:
    """248C: home design tool data roots.

    %APPDATA%\\eTeks\\Sweet Home 3D (preferences, imported
    furniture, textures, plug-ins and recovery), %APPDATA%\\
    Chief Architect Inc (program preferences), %APPDATA%\\
    IMSI Design (FloorPlan user data and settings) and
    %ProgramData%\\IMSI Design (shared FloorPlan data) are
    in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes home design
    assets, libraries, templates and settings, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十八批 C" in text, (
            f"{face} 家装设计软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\eteks\\sweet home 3d",
        "c:\\users\\u\\appdata\\roaming\\chief architect inc",
        "c:\\users\\u\\appdata\\roaming\\imsi design",
        "c:\\programdata\\imsi design",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\eTeks\\Sweet Home 3D")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Chief Architect Inc\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\IMSI Design")
    assert is_root("C:\\ProgramData\\IMSI Design")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\eTeks\\"
        "Sweet Home 3D\\JarvisData")
    assert not is_root("C:\\ProgramData\\IMSI Design\\JarvisData")
    assert not is_root("D:\\Sweet Home 3D")
    assert not is_root("D:\\IMSI Design")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "eTeks\\Sweet Home 3D"),
        ("{userappdata}", "Chief Architect Inc"),
        ("{userappdata}", "IMSI Design"),
        ("{commonappdata}", "IMSI Design"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺家装设计软件"
                f"数据根{const} {leaf}")
        assert "家装设计软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "eTeks\\Sweet Home 3D"),
        ("APPDATA", "Chief Architect Inc"),
        ("APPDATA", "IMSI Design"),
        ("ProgramData", "IMSI Design"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺家装设计软件"
                f"数据根{env} {leaf}")
        assert "家装设计软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十八批 C" in macro
    for var, leaf in (
            ("$R3", "eTeks\\Sweet Home 3D"),
            ("$R3", "Chief Architect Inc"),
            ("$R3", "IMSI Design"),
            ("$R7", "IMSI Design")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 家装设计软件数据根宏缺 "
            f"{var} {leaf}")
    assert "家装设计软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，家装设计软件"
        "数据根数据目录被绕过")


def test_craft_cutting_tool_data_roots_rejected_all_faces() -> None:
    """249C: craft cutting tool data roots.

    %APPDATA%\\com.aspexsoftware.Silhouette_Studio
    (Silhouette Studio preferences and custom material
    settings), %ProgramData%\\com.aspexsoftware.
    Silhouette_Studio.8 (Silhouette Studio local library),
    %APPDATA%\\SignCut (SignCut Pro 1 cutter settings) and
    %APPDATA%\\SignCut 2 (SignCut Pro 2 cutter settings)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes cutting
    designs library, custom materials, preferences and
    cutter settings, with no recovery. Reject exactly on
    all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百四十九批 C" in text, (
            f"{face} 刻字裁切机软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\"
        "com.aspexsoftware.silhouette_studio",
        "c:\\programdata\\com.aspexsoftware.silhouette_studio.8",
        "c:\\users\\u\\appdata\\roaming\\signcut",
        "c:\\users\\u\\appdata\\roaming\\signcut 2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\"
        "com.aspexsoftware.Silhouette_Studio")
    assert is_root(
        "C:\\ProgramData\\com.aspexsoftware.Silhouette_Studio.8\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\SignCut")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\SignCut 2")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\"
        "com.aspexsoftware.Silhouette_Studio\\JarvisData")
    assert not is_root("C:\\Users\\u\\AppData\\Roaming\\SignCut\\JarvisData")
    assert not is_root("D:\\SignCut")
    assert not is_root("D:\\com.aspexsoftware.Silhouette_Studio.8")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "com.aspexsoftware.Silhouette_Studio"),
        ("{commonappdata}", "com.aspexsoftware.Silhouette_Studio.8"),
        ("{userappdata}", "SignCut"),
        ("{userappdata}", "SignCut 2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺刻字裁切机软件"
                f"数据根{const} {leaf}")
        assert "刻字裁切机软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "com.aspexsoftware.Silhouette_Studio"),
        ("ProgramData", "com.aspexsoftware.Silhouette_Studio.8"),
        ("APPDATA", "SignCut"),
        ("APPDATA", "SignCut 2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺刻字裁切机软件"
                f"数据根{env} {leaf}")
        assert "刻字裁切机软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百四十九批 C" in macro
    for var, leaf in (
            ("$R3", "com.aspexsoftware.Silhouette_Studio"),
            ("$R7", "com.aspexsoftware.Silhouette_Studio.8"),
            ("$R3", "SignCut"),
            ("$R3", "SignCut 2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 刻字裁切机软件数据根宏缺 "
            f"{var} {leaf}")
    assert "刻字裁切机软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，刻字裁切机软件"
        "数据根数据目录被绕过")


def test_brick_modeling_tool_data_roots_rejected_all_faces() -> None:
    """250C: brick modeling tool data roots.

    %LOCALAPPDATA%\\Stud.io (BrickLink Studio custom
    parts, decorations and palette data),
    %LOCALAPPDATA%\\Stud.io Backup (Studio backup of
    custom parts and palette data), %APPDATA%\\LDCad
    (LDCad configuration, part bins and scripts) and
    %LOCALAPPDATA%\\LPub3D Software\\LPub3D (LPub3D
    configuration, libraries and renderer settings)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    custom parts, decorations, palettes, configuration,
    scripts, libraries and renderer settings, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十批 C" in text, (
            f"{face} 积木建模软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\stud.io",
        "c:\\users\\u\\appdata\\local\\stud.io backup",
        "c:\\users\\u\\appdata\\roaming\\ldcad",
        "c:\\users\\u\\appdata\\local\\"
        "lpub3d software\\lpub3d",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Stud.io")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Stud.io Backup\\")
    assert is_root("C:\\Users\\u\\AppData\\Roaming\\LDCad")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\"
        "LPub3D Software\\LPub3D")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\Stud.io\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\LDCad\\JarvisData")
    assert not is_root("D:\\Stud.io")
    assert not is_root("D:\\LDCad")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Stud.io"),
        ("{localappdata}", "Stud.io Backup"),
        ("{userappdata}", "LDCad"),
        ("{localappdata}", "LPub3D Software\\LPub3D"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺积木建模软件"
                f"数据根{const} {leaf}")
        assert "积木建模软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Stud.io"),
        ("LOCALAPPDATA", "Stud.io Backup"),
        ("APPDATA", "LDCad"),
        ("LOCALAPPDATA", "LPub3D Software\\LPub3D"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺积木建模软件"
                f"数据根{env} {leaf}")
        assert "积木建模软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十批 C" in macro
    for var, leaf in (
            ("$R4", "Stud.io"),
            ("$R4", "Stud.io Backup"),
            ("$R3", "LDCad"),
            ("$R4", "LPub3D Software\\LPub3D")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 积木建模软件数据根宏缺 "
            f"{var} {leaf}")
    assert "积木建模软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，积木建模软件"
        "数据根数据目录被绕过")


def test_screenwriting_tool_data_roots_rejected_all_faces() -> None:
    """251C: screenwriting and long-form writing tool data roots.

    %APPDATA%\\Final Draft (Final Draft data, language
    files and script backups), %APPDATA%\\Fade In (Fade
    In dictionary files, templates, autosave backups and
    shortcut mappings), %LOCALAPPDATA%\\
    LiteratureAndLatte\\Scrivener (Scrivener project
    templates, layouts, compile settings, script formats,
    personal word list, themes and automatic backups) and
    %LOCALAPPDATA%\\Movie Magic Screenwriter (Movie Magic
    Screenwriter settings) are in no exact set on any
    face. Chosen as program, data or backup dir, recursive
    deletion removes script backups, templates, layouts,
    compile and script-format settings, dictionaries,
    word lists, themes and settings, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十一批 C" in text, (
            f"{face} 剧本与长篇写作软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\final draft",
        "c:\\users\\u\\appdata\\roaming\\fade in",
        "c:\\users\\u\\appdata\\local\\"
        "literatureandlatte\\scrivener",
        "c:\\users\\u\\appdata\\local\\"
        "movie magic screenwriter",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Final Draft")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Fade In\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\"
        "LiteratureAndLatte\\Scrivener")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\"
        "Movie Magic Screenwriter")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\"
        "Final Draft\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\"
        "LiteratureAndLatte\\Scrivener\\JarvisData")
    assert not is_root("D:\\Final Draft")
    assert not is_root("D:\\Fade In")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Final Draft"),
        ("{userappdata}", "Fade In"),
        ("{localappdata}", "LiteratureAndLatte\\Scrivener"),
        ("{localappdata}", "Movie Magic Screenwriter"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺剧本与长篇写作软件"
                f"数据根{const} {leaf}")
        assert "剧本与长篇写作软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Final Draft"),
        ("APPDATA", "Fade In"),
        ("LOCALAPPDATA", "LiteratureAndLatte\\Scrivener"),
        ("LOCALAPPDATA", "Movie Magic Screenwriter"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺剧本与长篇写作软件"
                f"数据根{env} {leaf}")
        assert "剧本与长篇写作软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十一批 C" in macro
    for var, leaf in (
            ("$R3", "Final Draft"),
            ("$R3", "Fade In"),
            ("$R4", "LiteratureAndLatte\\Scrivener"),
            ("$R4", "Movie Magic Screenwriter")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 剧本与长篇写作软件数据根宏缺 "
            f"{var} {leaf}")
    assert "剧本与长篇写作软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，剧本与长篇写作软件"
        "数据根数据目录被绕过")


def test_live_streaming_production_tool_data_roots_rejected_all_faces() -> None:
    """252C: live streaming production tool data roots.

    %APPDATA%\\slobs-client (Streamlabs Desktop user data,
    scene collections, settings and cache),
    %ProgramData%\\XSplit\\Broadcaster (XSplit Broadcaster
    presentation backups and crash dumps),
    %APPDATA%\\Wirecast (Wirecast preferences folder) and
    %APPDATA%\\ManyCam (ManyCam settings and logs) are in
    no exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes scene
    collections, presentation backups, preferences,
    settings, logs and cache, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十二批 C" in text, (
            f"{face} 直播制作软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\slobs-client",
        "c:\\programdata\\xsplit\\broadcaster",
        "c:\\users\\u\\appdata\\roaming\\wirecast",
        "c:\\users\\u\\appdata\\roaming\\manycam",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\slobs-client")
    assert is_root(
        "C:\\ProgramData\\XSplit\\Broadcaster\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Wirecast")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\ManyCam")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\"
        "slobs-client\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\XSplit\\Broadcaster\\JarvisData")
    assert not is_root("D:\\slobs-client")
    assert not is_root("D:\\Wirecast")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "slobs-client"),
        ("{commonappdata}", "XSplit\\Broadcaster"),
        ("{userappdata}", "Wirecast"),
        ("{userappdata}", "ManyCam"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺直播制作软件"
                f"数据根{const} {leaf}")
        assert "直播制作软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "slobs-client"),
        ("ProgramData", "XSplit\\Broadcaster"),
        ("APPDATA", "Wirecast"),
        ("APPDATA", "ManyCam"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺直播制作软件"
                f"数据根{env} {leaf}")
        assert "直播制作软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十二批 C" in macro
    for var, leaf in (
            ("$R3", "slobs-client"),
            ("$R7", "XSplit\\Broadcaster"),
            ("$R3", "Wirecast"),
            ("$R3", "ManyCam")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 直播制作软件数据根宏缺 "
            f"{var} {leaf}")
    assert "直播制作软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，直播制作软件"
        "数据根数据目录被绕过")


def test_screen_recording_tool_data_roots_rejected_all_faces() -> None:
    """253C: screen recording tool data roots.

    %LOCALAPPDATA%\\TechSmith\\Camtasia (Camtasia license
    and app data), %APPDATA%\\Loom (Loom logs and
    settings), %APPDATA%\\Blueberry (FlashBack recorder
    settings) and %LOCALAPPDATA%\\Movavi\\Screen Recorder
    (Movavi Screen Recorder cache and app data) are in
    no exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes license and
    app data, logs, settings and cache, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十三批 C" in text, (
            f"{face} 屏幕录制软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\techsmith\\camtasia",
        "c:\\users\\u\\appdata\\roaming\\loom",
        "c:\\users\\u\\appdata\\roaming\\blueberry",
        "c:\\users\\u\\appdata\\local\\movavi\\screen recorder",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\TechSmith\\Camtasia")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Loom\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Blueberry")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Movavi\\Screen Recorder")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\TechSmith\\Camtasia\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Loom\\JarvisData")
    assert not is_root("D:\\Loom")
    assert not is_root("D:\\Blueberry")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "TechSmith\\Camtasia"),
        ("{userappdata}", "Loom"),
        ("{userappdata}", "Blueberry"),
        ("{localappdata}", "Movavi\\Screen Recorder"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺屏幕录制软件"
                f"数据根{const} {leaf}")
        assert "屏幕录制软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "TechSmith\\Camtasia"),
        ("APPDATA", "Loom"),
        ("APPDATA", "Blueberry"),
        ("LOCALAPPDATA", "Movavi\\Screen Recorder"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺屏幕录制软件"
                f"数据根{env} {leaf}")
        assert "屏幕录制软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十三批 C" in macro
    for var, leaf in (
            ("$R4", "TechSmith\\Camtasia"),
            ("$R3", "Loom"),
            ("$R3", "Blueberry"),
            ("$R4", "Movavi\\Screen Recorder")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 屏幕录制软件数据根宏缺 "
            f"{var} {leaf}")
    assert "屏幕录制软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，屏幕录制软件"
        "数据根数据目录被绕过")


def test_dictionary_translation_tool_data_roots_rejected_all_faces() -> None:
    """254C: dictionary and translation tool data roots.

    %APPDATA%\\GoldenDict (GoldenDict config and indexes),
    %APPDATA%\\DeepL Voice (DeepL Voice settings, meeting
    transcripts and logs), %LOCALAPPDATA%\\Yodao\\DeskDict
    (Youdao DeskDict settings, word lists and offline
    dictionaries) and %LOCALAPPDATA%\\Francochinois\\eudic
    (Eudic local dictionaries, study data and caches) are
    in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes config,
    transcripts, word lists, dictionaries and study data,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十四批 C" in text, (
            f"{face} 词典翻译软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\goldendict",
        "c:\\users\\u\\appdata\\roaming\\deepl voice",
        "c:\\users\\u\\appdata\\local\\yodao\\deskdict",
        "c:\\users\\u\\appdata\\local\\francochinois\\eudic",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GoldenDict")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\DeepL Voice\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Yodao\\DeskDict")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Francochinois\\eudic")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\GoldenDict\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\DeepL Voice\\"
        "JarvisData")
    assert not is_root("D:\\GoldenDict")
    assert not is_root("D:\\eudic")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "GoldenDict"),
        ("{userappdata}", "DeepL Voice"),
        ("{localappdata}", "Yodao\\DeskDict"),
        ("{localappdata}", "Francochinois\\eudic"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺词典翻译软件"
                f"数据根{const} {leaf}")
        assert "词典翻译软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "GoldenDict"),
        ("APPDATA", "DeepL Voice"),
        ("LOCALAPPDATA", "Yodao\\DeskDict"),
        ("LOCALAPPDATA", "Francochinois\\eudic"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺词典翻译软件"
                f"数据根{env} {leaf}")
        assert "词典翻译软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十四批 C" in macro
    for var, leaf in (
            ("$R3", "GoldenDict"),
            ("$R3", "DeepL Voice"),
            ("$R4", "Yodao\\DeskDict"),
            ("$R4", "Francochinois\\eudic")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 词典翻译软件数据根宏缺 "
            f"{var} {leaf}")
    assert "词典翻译软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，词典翻译软件"
        "数据根数据目录被绕过")


def test_statistics_analysis_tool_data_roots_rejected_all_faces() -> None:
    """255C: statistics analysis tool data roots.

    %LOCALAPPDATA%\\RStudio (RStudio internal state, open
    documents, unsaved sources and logs),
    %APPDATA%\\IBM\\SPSS Statistics (SPSS Statistics user
    preferences and installed extensions),
    %LOCALAPPDATA%\\OriginLab (Origin installed apps,
    templates and customization data) and
    %APPDATA%\\GraphPad Software\\Prism (Prism preferences,
    colour schemes, user-defined equations and logs) are
    in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes state,
    unsaved sources, preferences, extensions, apps,
    templates, equations and logs, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十五批 C" in text, (
            f"{face} 统计分析软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\rstudio",
        "c:\\users\\u\\appdata\\roaming\\ibm\\spss statistics",
        "c:\\users\\u\\appdata\\local\\originlab",
        "c:\\users\\u\\appdata\\roaming\\graphpad software\\prism",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\RStudio")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\IBM\\"
        "SPSS Statistics\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\OriginLab")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\"
        "GraphPad Software\\Prism")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\RStudio\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\IBM\\"
        "SPSS Statistics\\JarvisData")
    assert not is_root("D:\\RStudio")
    assert not is_root("D:\\Prism")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "RStudio"),
        ("{userappdata}", "IBM\\SPSS Statistics"),
        ("{localappdata}", "OriginLab"),
        ("{userappdata}", "GraphPad Software\\Prism"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺统计分析软件"
                f"数据根{const} {leaf}")
        assert "统计分析软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "RStudio"),
        ("APPDATA", "IBM\\SPSS Statistics"),
        ("LOCALAPPDATA", "OriginLab"),
        ("APPDATA", "GraphPad Software\\Prism"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺统计分析软件"
                f"数据根{env} {leaf}")
        assert "统计分析软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十五批 C" in macro
    for var, leaf in (
            ("$R4", "RStudio"),
            ("$R3", "IBM\\SPSS Statistics"),
            ("$R4", "OriginLab"),
            ("$R3", "GraphPad Software\\Prism")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 统计分析软件数据根宏缺 "
            f"{var} {leaf}")
    assert "统计分析软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，统计分析软件"
        "数据根数据目录被绕过")


def test_sim_racing_companion_tool_data_roots_rejected_all_faces() -> None:
    """256C: sim racing companion tool data roots.

    %LOCALAPPDATA%\\SimHubWpf (SimHub settings, licence
    activation and start preferences),
    %LOCALAPPDATA%\\Britton_IT_Ltd (CrewChief
    configuration files holding all its settings),
    %LOCALAPPDATA%\\Racelabapps (RaceLab local install
    and settings data) and %APPDATA%\\Kapps (Kapps
    settings, the folder its FAQ says to back up) are
    in no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes settings,
    licence activation, configuration, layouts and
    overlay preferences, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十六批 C" in text, (
            f"{face} 模拟赛车伴随工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\simhubwpf",
        "c:\\users\\u\\appdata\\local\\britton_it_ltd",
        "c:\\users\\u\\appdata\\local\\racelabapps",
        "c:\\users\\u\\appdata\\roaming\\kapps",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\SimHubWpf")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Britton_IT_Ltd\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Local\\Racelabapps")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Kapps")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Local\\SimHubWpf\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\Kapps\\"
        "JarvisData")
    assert not is_root("D:\\SimHubWpf")
    assert not is_root("D:\\Kapps")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "SimHubWpf"),
        ("{localappdata}", "Britton_IT_Ltd"),
        ("{localappdata}", "Racelabapps"),
        ("{userappdata}", "Kapps"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺模拟赛车伴随工具"
                f"数据根{const} {leaf}")
        assert "模拟赛车伴随工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "SimHubWpf"),
        ("LOCALAPPDATA", "Britton_IT_Ltd"),
        ("LOCALAPPDATA", "Racelabapps"),
        ("APPDATA", "Kapps"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺模拟赛车伴随工具"
                f"数据根{env} {leaf}")
        assert "模拟赛车伴随工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十六批 C" in macro
    for var, leaf in (
            ("$R4", "SimHubWpf"),
            ("$R4", "Britton_IT_Ltd"),
            ("$R4", "Racelabapps"),
            ("$R3", "Kapps")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 模拟赛车伴随工具数据根宏缺 "
            f"{var} {leaf}")
    assert "模拟赛车伴随工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，模拟赛车伴随工具"
        "数据根数据目录被绕过")


def test_sdr_receiver_decoder_tool_data_roots_rejected_all_faces() -> None:
    """257C: SDR receiver and decoder tool data roots.

    %APPDATA%\\SDR-RADIO.com (V3) (SDR Console favourites,
    filter definitions and satellite TLE caches),
    %APPDATA%\\f4exb\\SDRangel (SDRangel configuration and
    downloaded aircraft database data), %APPDATA%\\SDRplay
    (SDRuno settings ini and log files) and
    %APPDATA%\\UniTrunker (UniTrunker.xml radio system data
    and Configure.xml receiver configuration) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes favourites,
    filter definitions, configuration, settings and radio
    system data, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十七批 C" in text, (
            f"{face} 软件定义无线电接收与解码工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\sdr-radio.com (v3)",
        "c:\\users\\u\\appdata\\roaming\\f4exb\\sdrangel",
        "c:\\users\\u\\appdata\\roaming\\sdrplay",
        "c:\\users\\u\\appdata\\roaming\\unitrunker",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\SDR-RADIO.com (V3)")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\f4exb\\SDRangel\\")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\SDRplay")
    assert is_root(
        "C:\\Users\\u\\AppData\\Roaming\\UniTrunker")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\SDR-RADIO.com (V3)\\"
        "JarvisData")
    assert not is_root(
        "C:\\Users\\u\\AppData\\Roaming\\UniTrunker\\"
        "JarvisData")
    assert not is_root("D:\\SDRplay")
    assert not is_root("D:\\UniTrunker")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "SDR-RADIO.com (V3)"),
        ("{userappdata}", "f4exb\\SDRangel"),
        ("{userappdata}", "SDRplay"),
        ("{userappdata}", "UniTrunker"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺软件定义无线电接收与"
                f"解码工具数据根{const} {leaf}")
        assert "软件定义无线电接收与解码工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "SDR-RADIO.com (V3)"),
        ("APPDATA", "f4exb\\SDRangel"),
        ("APPDATA", "SDRplay"),
        ("APPDATA", "UniTrunker"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺软件定义无线电接收与"
                f"解码工具数据根{env} {leaf}")
        assert "软件定义无线电接收与解码工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十七批 C" in macro
    for var, leaf in (
            ("$R3", "SDR-RADIO.com (V3)"),
            ("$R3", "f4exb\\SDRangel"),
            ("$R3", "SDRplay"),
            ("$R3", "UniTrunker")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 软件定义无线电接收与解码工具数据根宏缺 "
            f"{var} {leaf}")
    assert "软件定义无线电接收与解码工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，软件定义无线电接收与"
        "解码工具数据根数据目录被绕过")


def test_pixel_art_sprite_editor_tool_data_roots_rejected_all_faces() -> None:
    """258C: pixel art and sprite editor tool data roots.

    %APPDATA%\\Aseprite (aseprite.ini preferences, custom
    brushes, keyboard shortcuts and sessions recovery
    backups), %LOCALAPPDATA%\\Piskel (User Data local
    data and cache), %APPDATA%\\PyxelEdit (local store
    settings, keybindings and logs) and %APPDATA%\\
    Pixelorama (config.ini settings, logs and layouts)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    preferences, brushes, shortcuts, recovery backups,
    settings and layouts, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十八批 C" in text, (
            f"{face} 像素画与精灵图编辑工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\aseprite",
        "c:\\users\\u\\appdata\\local\\piskel",
        "c:\\users\\u\\appdata\\roaming\\pyxeledit",
        "c:\\users\\u\\appdata\\roaming\\pixelorama",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Aseprite")
    assert is_root(local + "\\Piskel\\")
    assert is_root(roaming + "\\PyxelEdit")
    assert is_root(roaming + "\\Pixelorama")
    assert not is_root(roaming + "\\Aseprite\\JarvisData")
    assert not is_root(roaming + "\\Pixelorama\\JarvisData")
    assert not is_root("D:\\Aseprite")
    assert not is_root("D:\\Pixelorama")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Aseprite"),
        ("{localappdata}", "Piskel"),
        ("{userappdata}", "PyxelEdit"),
        ("{userappdata}", "Pixelorama"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺像素画与精灵图编辑"
                f"工具数据根{const} {leaf}")
        assert "像素画与精灵图编辑工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Aseprite"),
        ("LOCALAPPDATA", "Piskel"),
        ("APPDATA", "PyxelEdit"),
        ("APPDATA", "Pixelorama"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺像素画与精灵图编辑"
                f"工具数据根{env} {leaf}")
        assert "像素画与精灵图编辑工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十八批 C" in macro
    for var, leaf in (
            ("$R3", "Aseprite"),
            ("$R4", "Piskel"),
            ("$R3", "PyxelEdit"),
            ("$R3", "Pixelorama")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 像素画与精灵图编辑工具数据根宏缺 "
            f"{var} {leaf}")
    assert "像素画与精灵图编辑工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，像素画与精灵图编辑"
        "工具数据根数据目录被绕过")


def test_scanner_ocr_tool_data_roots_rejected_all_faces() -> None:
    """259C: scanner and OCR tool data roots.

    %APPDATA%\\ABBYY (FineReader settings and user
    dictionaries), %APPDATA%\\NAPS2 (profiles.xml and
    config.xml scan profiles and OCR components),
    %APPDATA%\\LaserSoft Imaging (SilverFast preferences
    and NegaFix profiles) and %APPDATA%\\ScanSoft\\
    OmniPage18 (zone and enhancement templates, training
    files, user dictionaries and workflows) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes settings,
    profiles, templates, dictionaries and workflows,
    with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百五十九批 C" in text, (
            f"{face} 扫描与OCR工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\abbyy",
        "c:\\users\\u\\appdata\\roaming\\naps2",
        "c:\\users\\u\\appdata\\roaming\\lasersoft imaging",
        "c:\\users\\u\\appdata\\roaming\\scansoft\\omnipage18",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\ABBYY")
    assert is_root(roaming + "\\NAPS2\\")
    assert is_root(roaming + "\\LaserSoft Imaging")
    assert is_root(roaming + "\\ScanSoft\\OmniPage18")
    assert not is_root(roaming + "\\ABBYY\\JarvisData")
    assert not is_root(roaming + "\\NAPS2\\JarvisData")
    assert not is_root("D:\\ABBYY")
    assert not is_root("D:\\NAPS2")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "ABBYY"),
        ("{userappdata}", "NAPS2"),
        ("{userappdata}", "LaserSoft Imaging"),
        ("{userappdata}", "ScanSoft\\OmniPage18"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺扫描与OCR"
                f"工具数据根{const} {leaf}")
        assert "扫描与OCR工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "ABBYY"),
        ("APPDATA", "NAPS2"),
        ("APPDATA", "LaserSoft Imaging"),
        ("APPDATA", "ScanSoft\\OmniPage18"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺扫描与OCR"
                f"工具数据根{env} {leaf}")
        assert "扫描与OCR工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百五十九批 C" in macro
    for var, leaf in (
            ("$R3", "ABBYY"),
            ("$R3", "NAPS2"),
            ("$R3", "LaserSoft Imaging"),
            ("$R3", "ScanSoft\\OmniPage18")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 扫描与OCR工具数据根宏缺 "
            f"{var} {leaf}")
    assert "扫描与OCR工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，扫描与OCR"
        "工具数据根数据目录被绕过")


def test_desktop_wallpaper_widget_tool_data_roots_rejected_all_faces() -> None:
    """260C: desktop wallpaper and desktop widget tool data roots.

    %APPDATA%\\Rainmeter (Rainmeter.ini settings, layouts
    and plugins), %LOCALAPPDATA%\\Lively Wallpaper
    (wallpapers and settings), %LOCALAPPDATA%\\
    DisplayFusion (wallpaper history, logs and generated
    wallpaper files) and %APPDATA%\\Stardock\\Fences
    (layout snapshots, backups and troubleshooting logs)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    settings, layouts, wallpapers, history, snapshots
    and backups, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十批 C" in text, (
            f"{face} 桌面壁纸与桌面小部件工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\rainmeter",
        "c:\\users\\u\\appdata\\local\\lively wallpaper",
        "c:\\users\\u\\appdata\\local\\displayfusion",
        "c:\\users\\u\\appdata\\roaming\\stardock\\fences",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Rainmeter")
    assert is_root(local + "\\Lively Wallpaper\\")
    assert is_root(local + "\\DisplayFusion")
    assert is_root(roaming + "\\Stardock\\Fences")
    assert not is_root(roaming + "\\Rainmeter\\JarvisData")
    assert not is_root(local + "\\Lively Wallpaper\\JarvisData")
    assert not is_root("D:\\Rainmeter")
    assert not is_root("D:\\DisplayFusion")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Rainmeter"),
        ("{localappdata}", "Lively Wallpaper"),
        ("{localappdata}", "DisplayFusion"),
        ("{userappdata}", "Stardock\\Fences"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺桌面壁纸与桌面"
                f"小部件工具数据根{const} {leaf}")
        assert "桌面壁纸与桌面小部件工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Rainmeter"),
        ("LOCALAPPDATA", "Lively Wallpaper"),
        ("LOCALAPPDATA", "DisplayFusion"),
        ("APPDATA", "Stardock\\Fences"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺桌面壁纸与桌面"
                f"小部件工具数据根{env} {leaf}")
        assert "桌面壁纸与桌面小部件工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十批 C" in macro
    for var, leaf in (
            ("$R3", "Rainmeter"),
            ("$R4", "Lively Wallpaper"),
            ("$R4", "DisplayFusion"),
            ("$R3", "Stardock\\Fences")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 桌面壁纸与桌面小部件工具数据根宏缺 "
            f"{var} {leaf}")
    assert "桌面壁纸与桌面小部件工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，桌面壁纸与桌面"
        "小部件工具数据根数据目录被绕过")


def test_bim_tool_data_roots_rejected_all_faces() -> None:
    """261C: BIM building information modelling tool data roots.

    %APPDATA%\\Autodesk\\Revit (per-release Revit.ini,
    keyboard shortcuts and addins), %APPDATA%\\Graphisoft
    (Archicad preferences, work environment and Teamwork
    cache), %APPDATA%\\Nemetschek\\Vectorworks (per-version
    libraries, plug-ins, settings and workspaces) and
    %LOCALAPPDATA%\\Trimble\\Tekla Structures (per-version
    user.ini, options and ribbon customisations) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes settings,
    shortcuts, addins, preferences, work environment,
    libraries, plug-ins, workspaces and customisations,
    with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十一批 C" in text, (
            f"{face} BIM建筑信息模型工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\autodesk\\revit",
        "c:\\users\\u\\appdata\\roaming\\graphisoft",
        "c:\\users\\u\\appdata\\roaming\\nemetschek\\vectorworks",
        "c:\\users\\u\\appdata\\local\\trimble\\tekla structures",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Autodesk\\Revit")
    assert is_root(roaming + "\\Graphisoft\\")
    assert is_root(roaming + "\\Nemetschek\\Vectorworks")
    assert is_root(local + "\\Trimble\\Tekla Structures")
    assert not is_root(roaming + "\\Autodesk\\Revit\\JarvisData")
    assert not is_root(roaming + "\\Graphisoft\\JarvisData")
    assert not is_root("D:\\Revit")
    assert not is_root("D:\\Graphisoft")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Autodesk\\Revit"),
        ("{userappdata}", "Graphisoft"),
        ("{userappdata}", "Nemetschek\\Vectorworks"),
        ("{localappdata}", "Trimble\\Tekla Structures"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺BIM建筑信息模型"
                f"工具数据根{const} {leaf}")
        assert "BIM建筑信息模型工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Autodesk\\Revit"),
        ("APPDATA", "Graphisoft"),
        ("APPDATA", "Nemetschek\\Vectorworks"),
        ("LOCALAPPDATA", "Trimble\\Tekla Structures"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺BIM建筑信息模型"
                f"工具数据根{env} {leaf}")
        assert "BIM建筑信息模型工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十一批 C" in macro
    for var, leaf in (
            ("$R3", "Autodesk\\Revit"),
            ("$R3", "Graphisoft"),
            ("$R3", "Nemetschek\\Vectorworks"),
            ("$R4", "Trimble\\Tekla Structures")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI BIM建筑信息模型工具数据根宏缺 "
            f"{var} {leaf}")
    assert "BIM建筑信息模型工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，BIM建筑信息模型"
        "工具数据根数据目录被绕过")


def test_ui_prototyping_tool_data_roots_rejected_all_faces() -> None:
    """262C: UI prototyping tool data roots.

    %APPDATA%\\Figma (desktop Desktop/DesktopProfile
    cache and session), %LOCALAPPDATA%\\Axure (local
    settings and per-version autosaved project backups),
    %APPDATA%\\Balsamiq\\Balsamiq Wireframes (support
    folder LocalFiles/UnsavedFiles project backups) and
    %LOCALAPPDATA%\\Justinmind (Default logs and
    workspace configuration) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes cache, session, settings,
    autosaved backups, project backups and workspace
    configuration, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十二批 C" in text, (
            f"{face} UI原型设计工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\figma",
        "c:\\users\\u\\appdata\\local\\axure",
        "c:\\users\\u\\appdata\\roaming\\balsamiq"
        "\\balsamiq wireframes",
        "c:\\users\\u\\appdata\\local\\justinmind",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Figma")
    assert is_root(local + "\\Axure\\")
    assert is_root(roaming + "\\Balsamiq\\Balsamiq Wireframes")
    assert is_root(local + "\\Justinmind")
    assert not is_root(roaming + "\\Figma\\JarvisData")
    assert not is_root(local + "\\Axure\\JarvisData")
    assert not is_root("D:\\Figma")
    assert not is_root("D:\\Axure")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Figma"),
        ("{localappdata}", "Axure"),
        ("{userappdata}", "Balsamiq\\Balsamiq Wireframes"),
        ("{localappdata}", "Justinmind"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺UI原型设计"
                f"工具数据根{const} {leaf}")
        assert "UI原型设计工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Figma"),
        ("LOCALAPPDATA", "Axure"),
        ("APPDATA", "Balsamiq\\Balsamiq Wireframes"),
        ("LOCALAPPDATA", "Justinmind"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺UI原型设计"
                f"工具数据根{env} {leaf}")
        assert "UI原型设计工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十二批 C" in macro
    for var, leaf in (
            ("$R3", "Figma"),
            ("$R4", "Axure"),
            ("$R3", "Balsamiq\\Balsamiq Wireframes"),
            ("$R4", "Justinmind")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI UI原型设计工具数据根宏缺 "
            f"{var} {leaf}")
    assert "UI原型设计工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，UI原型设计"
        "工具数据根数据目录被绕过")


def test_garment_pattern_3d_fitting_tool_data_roots_rejected_all_faces() -> None:
    """263C: garment pattern and 3D fitting tool data roots.

    %LOCALAPPDATA%\\CLO (CLO/Marvelous Designer app
    data), %LOCALAPPDATA%\\Browzwear\\VStitcher
    (VStitcher plugins and logs), %APPDATA%\\
    Seamly2DTeam (Seamly2D settings ini) and
    %LOCALAPPDATA%\\Seamly2D (Seamly2D run logs) are
    in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes
    app data, plugins, logs and settings, with no
    recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十三批 C" in text, (
            f"{face} 服装制版与3D试衣工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\clo",
        "c:\\users\\u\\appdata\\local\\browzwear"
        "\\vstitcher",
        "c:\\users\\u\\appdata\\roaming\\seamly2dteam",
        "c:\\users\\u\\appdata\\local\\seamly2d",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(local + "\\CLO")
    assert is_root(local + "\\Browzwear\\VStitcher\\")
    assert is_root(roaming + "\\Seamly2DTeam")
    assert is_root(local + "\\Seamly2D")
    assert not is_root(local + "\\CLO\\JarvisData")
    assert not is_root(roaming + "\\Seamly2DTeam\\JarvisData")
    assert not is_root("D:\\CLO")
    assert not is_root("D:\\Seamly2D")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "CLO"),
        ("{localappdata}", "Browzwear\\VStitcher"),
        ("{userappdata}", "Seamly2DTeam"),
        ("{localappdata}", "Seamly2D"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺服装制版与3D"
                f"试衣工具数据根{const} {leaf}")
        assert "服装制版与3D试衣工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "CLO"),
        ("LOCALAPPDATA", "Browzwear\\VStitcher"),
        ("APPDATA", "Seamly2DTeam"),
        ("LOCALAPPDATA", "Seamly2D"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺服装制版与3D"
                f"试衣工具数据根{env} {leaf}")
        assert "服装制版与3D试衣工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十三批 C" in macro
    for var, leaf in (
            ("$R4", "CLO"),
            ("$R4", "Browzwear\\VStitcher"),
            ("$R3", "Seamly2DTeam"),
            ("$R4", "Seamly2D")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 服装制版与3D试衣工具数据根宏缺 "
            f"{var} {leaf}")
    assert "服装制版与3D试衣工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，服装制版与3D"
        "试衣工具数据根数据目录被绕过")


def test_marine_navigation_tool_data_roots_rejected_all_faces() -> None:
    """264C: marine navigation tool data roots, all faces.

    %ProgramData%\\opencpn (OpenCPN opencpn.ini config,
    navobj.xml waypoints/routes/tracks and logs),
    %LOCALAPPDATA%\\Rose Point Navigation Systems
    (Coastal Explorer / Rose Point ECS data folder),
    %ProgramData%\\TimeZero (TimeZero PreferencesTimeZero
    preferences and recorded data) and
    %ProgramData%\\Expedition (Expedition log, archive
    and configuration files and marks database) are in
    no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes marine
    navigation config, waypoints, routes, tracks,
    preferences, logs and databases, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十四批 C" in text, (
            f"{face} 航海导航软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\programdata\\opencpn",
        "c:\\users\\u\\appdata\\local"
        "\\rose point navigation systems",
        "c:\\programdata\\timezero",
        "c:\\programdata\\expedition",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root("C:\\ProgramData\\opencpn")
    assert is_root(local + "\\Rose Point Navigation Systems\\")
    assert is_root("C:\\ProgramData\\TimeZero")
    assert is_root("C:\\ProgramData\\Expedition")
    assert not is_root("C:\\ProgramData\\opencpn\\JarvisData")
    assert not is_root(
        local + "\\Rose Point Navigation Systems\\JarvisData")
    assert not is_root("D:\\opencpn")
    assert not is_root("D:\\Expedition")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{commonappdata}", "opencpn"),
        ("{localappdata}", "Rose Point Navigation Systems"),
        ("{commonappdata}", "TimeZero"),
        ("{commonappdata}", "Expedition"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺航海导航"
                f"软件数据根{const} {leaf}")
        assert "航海导航软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("ProgramData", "opencpn"),
        ("LOCALAPPDATA", "Rose Point Navigation Systems"),
        ("ProgramData", "TimeZero"),
        ("ProgramData", "Expedition"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺航海导航"
                f"软件数据根{env} {leaf}")
        assert "航海导航软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十四批 C" in macro
    for var, leaf in (
            ("$R7", "opencpn"),
            ("$R4", "Rose Point Navigation Systems"),
            ("$R7", "TimeZero"),
            ("$R7", "Expedition")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 航海导航软件数据根宏缺 "
            f"{var} {leaf}")
    assert "航海导航软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，航海导航"
        "软件数据根数据目录被绕过")


def test_linguistic_fieldwork_tool_data_roots_rejected_all_faces() -> None:
    """265C: linguistic fieldwork tool data roots, all faces.

    %APPDATA%\\Praat (Praat preferences, buttons file and
    plug-ins), %ProgramData%\\SIL\\FieldWorks (FLEx
    project folders and Linked Files),
    %LOCALAPPDATA%\\SayMore (SayMore.settings) and
    %LOCALAPPDATA%\\SIL\\Bloom (Bloom ReaderTools
    settings, Collections and localizations) are in
    no exact set on any face. Chosen as program, data
    or backup dir, recursive deletion removes fieldwork
    preferences, projects, settings and collections,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十五批 C" in text, (
            f"{face} 语言学田野调查工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\praat",
        "c:\\programdata\\sil\\fieldworks",
        "c:\\users\\u\\appdata\\local\\saymore",
        "c:\\users\\u\\appdata\\local\\sil\\bloom",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Praat")
    assert is_root("C:\\ProgramData\\SIL\\FieldWorks")
    assert is_root(local + "\\SayMore\\")
    assert is_root(local + "\\SIL\\Bloom")
    assert not is_root(roaming + "\\Praat\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\SIL\\FieldWorks\\JarvisData")
    assert not is_root("D:\\Praat")
    assert not is_root("D:\\SayMore")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Praat"),
        ("{commonappdata}", "SIL\\FieldWorks"),
        ("{localappdata}", "SayMore"),
        ("{localappdata}", "SIL\\Bloom"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺语言学田野调查"
                f"工具数据根{const} {leaf}")
        assert "语言学田野调查工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Praat"),
        ("ProgramData", "SIL\\FieldWorks"),
        ("LOCALAPPDATA", "SayMore"),
        ("LOCALAPPDATA", "SIL\\Bloom"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺语言学田野调查"
                f"工具数据根{env} {leaf}")
        assert "语言学田野调查工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十五批 C" in macro
    for var, leaf in (
            ("$R3", "Praat"),
            ("$R7", "SIL\\FieldWorks"),
            ("$R4", "SayMore"),
            ("$R4", "SIL\\Bloom")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 语言学田野调查工具数据根宏缺 "
            f"{var} {leaf}")
    assert "语言学田野调查工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，语言学田野调查"
        "工具数据根数据目录被绕过")


def test_bible_study_tool_data_roots_rejected_all_faces() -> None:
    """266C: Bible study tool data roots, all faces.

    %LOCALAPPDATA%\\Logos (Logos program, Data resources
    and indexes), %LOCALAPPDATA%\\Verbum (Verbum
    program, Data resources and indexes),
    %LOCALAPPDATA%\\Accordance (Accordance Preferences
    and settings) and %APPDATA%\\The Word (theWord
    user modules and config) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes libraries, preferences
    and user modules, with no recovery. Reject exactly
    on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十六批 C" in text, (
            f"{face} 圣经研读工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\logos",
        "c:\\users\\u\\appdata\\local\\verbum",
        "c:\\users\\u\\appdata\\local\\accordance",
        "c:\\users\\u\\appdata\\roaming\\the word",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(local + "\\Logos")
    assert is_root(local + "\\Verbum\\")
    assert is_root(local + "\\Accordance")
    assert is_root(roaming + "\\The Word")
    assert not is_root(local + "\\Logos\\JarvisData")
    assert not is_root(local + "\\Accordance\\JarvisData")
    assert not is_root("D:\\Logos")
    assert not is_root("D:\\The Word")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Logos"),
        ("{localappdata}", "Verbum"),
        ("{localappdata}", "Accordance"),
        ("{userappdata}", "The Word"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺圣经研读"
                f"工具数据根{const} {leaf}")
        assert "圣经研读工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Logos"),
        ("LOCALAPPDATA", "Verbum"),
        ("LOCALAPPDATA", "Accordance"),
        ("APPDATA", "The Word"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺圣经研读"
                f"工具数据根{env} {leaf}")
        assert "圣经研读工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十六批 C" in macro
    for var, leaf in (
            ("$R4", "Logos"),
            ("$R4", "Verbum"),
            ("$R4", "Accordance"),
            ("$R3", "The Word")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 圣经研读工具数据根宏缺 "
            f"{var} {leaf}")
    assert "圣经研读工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，圣经研读"
        "工具数据根数据目录被绕过")


def test_2d_animation_manga_painting_tool_data_roots_rejected_all_faces() -> None:
    """267C: 2D animation/manga painting tool data roots, all faces.

    %APPDATA%\\Toon Boom Animation (Harmony preferences
    and settings), %APPDATA%\\CELSYSUserData (Clip
    Studio Paint user data, materials and settings),
    %APPDATA%\\Pencil2D (presets and brushes) and
    %LOCALAPPDATA%\\FireAlpaca (config, brushes and
    presets) are in no exact set on any face. Chosen
    as program, data or backup dir, recursive deletion
    removes preferences, materials, presets and
    brushes, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十七批 C" in text, (
            f"{face} 2D动画与漫画绘画工具数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\toon boom animation",
        "c:\\users\\u\\appdata\\roaming\\celsysuserdata",
        "c:\\users\\u\\appdata\\roaming\\pencil2d",
        "c:\\users\\u\\appdata\\local\\firealpaca",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Toon Boom Animation")
    assert is_root(roaming + "\\CELSYSUserData\\")
    assert is_root(roaming + "\\Pencil2D")
    assert is_root(local + "\\FireAlpaca")
    assert not is_root(roaming + "\\Toon Boom Animation\\JarvisData")
    assert not is_root(roaming + "\\Pencil2D\\JarvisData")
    assert not is_root("D:\\Toon Boom Animation")
    assert not is_root("D:\\FireAlpaca")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Toon Boom Animation"),
        ("{userappdata}", "CELSYSUserData"),
        ("{userappdata}", "Pencil2D"),
        ("{localappdata}", "FireAlpaca"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺2D动画与漫画绘画"
                f"工具数据根{const} {leaf}")
        assert "2D动画与漫画绘画工具数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Toon Boom Animation"),
        ("APPDATA", "CELSYSUserData"),
        ("APPDATA", "Pencil2D"),
        ("LOCALAPPDATA", "FireAlpaca"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺2D动画与漫画绘画"
                f"工具数据根{env} {leaf}")
        assert "2D动画与漫画绘画工具数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十七批 C" in macro
    for var, leaf in (
            ("$R3", "Toon Boom Animation"),
            ("$R3", "CELSYSUserData"),
            ("$R3", "Pencil2D"),
            ("$R4", "FireAlpaca")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 2D动画与漫画绘画工具数据根宏缺 "
            f"{var} {leaf}")
    assert "2D动画与漫画绘画工具数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，2D动画与漫画绘画"
        "工具数据根数据目录被绕过")


def test_math_numerical_computing_tool_data_roots_rejected_all_faces() -> None:
    """268C: math/numerical computing tool data roots, all faces.

    %APPDATA%\\Mathematica (Wolfram user base directory:
    preferences, initialization and application packages),
    %APPDATA%\\MathWorks (MATLAB settings, layout and
    command history under MathWorks\\MATLAB\\<release>),
    %APPDATA%\\Scilab (SCIHOME preferences and history
    under Scilab\\<version>) and %APPDATA%\\octave (GNU
    Octave GUI settings and history) are in no exact set
    on any face. Chosen as program, data or backup dir,
    recursive deletion removes preferences, packages,
    settings and history, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十八批 C" in text, (
            f"{face} 数学与数值计算软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\mathematica",
        "c:\\users\\u\\appdata\\roaming\\mathworks",
        "c:\\users\\u\\appdata\\roaming\\scilab",
        "c:\\users\\u\\appdata\\roaming\\octave",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Mathematica")
    assert is_root(roaming + "\\MathWorks\\")
    assert is_root(roaming + "\\Scilab")
    assert is_root(roaming + "\\octave")
    assert not is_root(roaming + "\\Mathematica\\JarvisData")
    assert not is_root(roaming + "\\Scilab\\JarvisData")
    assert not is_root("D:\\Mathematica")
    assert not is_root("D:\\octave")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Mathematica"),
        ("{userappdata}", "MathWorks"),
        ("{userappdata}", "Scilab"),
        ("{userappdata}", "octave"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺数学与数值计算"
                f"软件数据根{const} {leaf}")
        assert "数学与数值计算软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Mathematica"),
        ("APPDATA", "MathWorks"),
        ("APPDATA", "Scilab"),
        ("APPDATA", "octave"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺数学与数值计算"
                f"软件数据根{env} {leaf}")
        assert "数学与数值计算软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十八批 C" in macro
    for var, leaf in (
            ("$R3", "Mathematica"),
            ("$R3", "MathWorks"),
            ("$R3", "Scilab"),
            ("$R3", "octave")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 数学与数值计算软件数据根宏缺 "
            f"{var} {leaf}")
    assert "数学与数值计算软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，数学与数值计算"
        "软件数据根数据目录被绕过")


def test_music_notation_tool_data_roots_rejected_all_faces() -> None:
    """269C: music notation tool data roots, all faces.

    %APPDATA%\\MakeMusic (Finale preferences, templates
    and configuration under MakeMusic\\Finale <version>),
    %APPDATA%\\Avid\\Sibelius (Sibelius house styles,
    manuscript papers, playback configurations and
    preferences), %APPDATA%\\tuxguitar (TuxGuitar
    configuration, history, tunings and templates) and
    %APPDATA%\\Steinberg\\Dorico 6 (Dorico user
    configuration) are in no exact set
    on any face. Chosen as program, data or backup dir,
    recursive deletion removes preferences, templates,
    styles, configurations and history, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百六十九批 C" in text, (
            f"{face} 乐谱制版软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\makemusic",
        "c:\\users\\u\\appdata\\roaming\\avid\\sibelius",
        "c:\\users\\u\\appdata\\roaming\\tuxguitar",
        "c:\\users\\u\\appdata\\roaming\\steinberg\\dorico 6",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\MakeMusic")
    assert is_root(roaming + "\\Avid\\Sibelius\\")
    assert is_root(roaming + "\\tuxguitar")
    assert is_root(roaming + "\\Steinberg\\Dorico 6")
    assert not is_root(roaming + "\\MakeMusic\\JarvisData")
    assert not is_root(roaming + "\\tuxguitar\\JarvisData")
    assert not is_root("D:\\MakeMusic")
    assert not is_root("D:\\tuxguitar")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "MakeMusic"),
        ("{userappdata}", "Avid\\Sibelius"),
        ("{userappdata}", "tuxguitar"),
        ("{userappdata}", "Steinberg\\Dorico 6"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺乐谱制版"
                f"软件数据根{const} {leaf}")
        assert "乐谱制版软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "MakeMusic"),
        ("APPDATA", "Avid\\Sibelius"),
        ("APPDATA", "tuxguitar"),
        ("APPDATA", "Steinberg\\Dorico 6"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺乐谱制版"
                f"软件数据根{env} {leaf}")
        assert "乐谱制版软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百六十九批 C" in macro
    for var, leaf in (
            ("$R3", "MakeMusic"),
            ("$R3", "Avid\\Sibelius"),
            ("$R3", "tuxguitar"),
            ("$R3", "Steinberg\\Dorico 6")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 乐谱制版软件数据根宏缺 "
            f"{var} {leaf}")
    assert "乐谱制版软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，乐谱制版"
        "软件数据根数据目录被绕过")


def test_homebrewing_wine_cellar_tool_data_roots_rejected_all_faces() -> None:
    """270C: homebrewing and wine cellar tool data roots.

    %APPDATA%\\BeerSmith3 (BeerSmith recipes, profiles,
    ingredients and auto backups), %APPDATA%\\BeerTools Pro
    (BeerTools Pro Library.rsd custom ingredients,
    equipment, inventory, water profiles and styles),
    %APPDATA%\\brewtarget (Brewtarget database.sqlite
    recipes and options) and %APPDATA%\\winelib (WineLib
    cellar, tasting journal and database) are in no exact
    set on any face. Chosen as program, data or backup
    dir, recursive deletion removes recipes, profiles,
    ingredients, library data and cellar records, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十批 C" in text, (
            f"{face} 自酿与酒窖管理软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\beersmith3",
        "c:\\users\\u\\appdata\\roaming\\beertools pro",
        "c:\\users\\u\\appdata\\roaming\\brewtarget",
        "c:\\users\\u\\appdata\\roaming\\winelib",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\BeerSmith3")
    assert is_root(roaming + "\\BeerTools Pro\\")
    assert is_root(roaming + "\\brewtarget")
    assert is_root(roaming + "\\winelib")
    assert not is_root(roaming + "\\BeerSmith3\\JarvisData")
    assert not is_root(roaming + "\\brewtarget\\JarvisData")
    assert not is_root("D:\\BeerSmith3")
    assert not is_root("D:\\brewtarget")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "BeerSmith3"),
        ("{userappdata}", "BeerTools Pro"),
        ("{userappdata}", "brewtarget"),
        ("{userappdata}", "winelib"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺自酿与酒窖管理"
                f"软件数据根{const} {leaf}")
        assert "自酿与酒窖管理软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "BeerSmith3"),
        ("APPDATA", "BeerTools Pro"),
        ("APPDATA", "brewtarget"),
        ("APPDATA", "winelib"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺自酿与酒窖管理"
                f"软件数据根{env} {leaf}")
        assert "自酿与酒窖管理软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十批 C" in macro
    for var, leaf in (
            ("$R3", "BeerSmith3"),
            ("$R3", "BeerTools Pro"),
            ("$R3", "brewtarget"),
            ("$R3", "winelib")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 自酿与酒窖管理软件数据根宏缺 "
            f"{var} {leaf}")
    assert "自酿与酒窖管理软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，自酿与酒窖管理"
        "软件数据根数据目录被绕过")


def test_traffic_pedestrian_simulation_data_roots_rejected_all_faces() -> None:
    """271C: traffic and pedestrian simulation data roots.

    %APPDATA%\\Aimsun\\Aimsun Next (Aimsun Next table view
    configurations and logs), %APPDATA%\\PTV Vision\\PTV
    Vissim 2026 (Vissim defaults.inpx and defaults.layx),
    %APPDATA%\\PTV Vision\\PTV Visum 2023 (Visum license
    cache and user data) and %APPDATA%\\Pathfinder
    (Pathfinder.props user preferences) are in no exact
    set on any face. Chosen as program, data or backup
    dir, recursive deletion removes simulation settings,
    defaults, license cache and preferences, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十一批 C" in text, (
            f"{face} 交通仿真与行人疏散软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\aimsun\\aimsun next",
        "c:\\users\\u\\appdata\\roaming\\ptv vision\\ptv vissim 2026",
        "c:\\users\\u\\appdata\\roaming\\ptv vision\\ptv visum 2023",
        "c:\\users\\u\\appdata\\roaming\\pathfinder",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Aimsun\\Aimsun Next")
    assert is_root(roaming + "\\PTV Vision\\PTV Vissim 2026\\")
    assert is_root(roaming + "\\PTV Vision\\PTV Visum 2023")
    assert is_root(roaming + "\\Pathfinder")
    assert not is_root(roaming + "\\Aimsun\\Aimsun Next\\JarvisData")
    assert not is_root(roaming + "\\Pathfinder\\JarvisData")
    assert not is_root("D:\\Pathfinder")
    assert not is_root("D:\\Aimsun Next")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Aimsun\\Aimsun Next"),
        ("{userappdata}", "PTV Vision\\PTV Vissim 2026"),
        ("{userappdata}", "PTV Vision\\PTV Visum 2023"),
        ("{userappdata}", "Pathfinder"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺交通仿真与行人"
                f"疏散软件数据根{const} {leaf}")
        assert "交通仿真与行人疏散软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Aimsun\\Aimsun Next"),
        ("APPDATA", "PTV Vision\\PTV Vissim 2026"),
        ("APPDATA", "PTV Vision\\PTV Visum 2023"),
        ("APPDATA", "Pathfinder"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺交通仿真与行人"
                f"疏散软件数据根{env} {leaf}")
        assert "交通仿真与行人疏散软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十一批 C" in macro
    for var, leaf in (
            ("$R3", "Aimsun\\Aimsun Next"),
            ("$R3", "PTV Vision\\PTV Vissim 2026"),
            ("$R3", "PTV Vision\\PTV Visum 2023"),
            ("$R3", "Pathfinder")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 交通仿真与行人疏散软件数据根宏缺 "
            f"{var} {leaf}")
    assert "交通仿真与行人疏散软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，交通仿真与行人"
        "疏散软件数据根数据目录被绕过")


def test_photogrammetry_reality_capture_data_roots_rejected_all_faces() -> None:
    """272C: photogrammetry and reality-capture data roots.

    %LOCALAPPDATA%\\Agisoft\\Metashape Pro (Metashape Pro
    user scripts and settings), %LOCALAPPDATA%\\pix4d
    (PIX4Dmapper user data and license state),
    %APPDATA%\\DJI Terra (DJI Terra cache and logs) and
    %LOCALAPPDATA%\\Autodesk\\Autodesk ReCap (ReCap user
    data, cache and import temp) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes scripts, settings,
    license state, cache and logs, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十二批 C" in text, (
            f"{face} 摄影测量与实景三维重建软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\agisoft\\metashape pro",
        "c:\\users\\u\\appdata\\local\\pix4d",
        "c:\\users\\u\\appdata\\roaming\\dji terra",
        "c:\\users\\u\\appdata\\local\\autodesk\\autodesk recap",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\Agisoft\\Metashape Pro")
    assert is_root(local + "\\pix4d\\")
    assert is_root(roaming + "\\DJI Terra")
    assert is_root(local + "\\Autodesk\\Autodesk ReCap")
    assert not is_root(local + "\\Agisoft\\Metashape Pro\\JarvisData")
    assert not is_root(roaming + "\\DJI Terra\\JarvisData")
    assert not is_root("D:\\DJI Terra")
    assert not is_root("D:\\Metashape Pro")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "Agisoft\\Metashape Pro"),
        ("{localappdata}", "pix4d"),
        ("{userappdata}", "DJI Terra"),
        ("{localappdata}", "Autodesk\\Autodesk ReCap"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺摄影测量与实景"
                f"三维重建软件数据根{const} {leaf}")
        assert "摄影测量与实景三维重建软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA", "Agisoft\\Metashape Pro"),
        ("LOCALAPPDATA", "pix4d"),
        ("APPDATA", "DJI Terra"),
        ("LOCALAPPDATA", "Autodesk\\Autodesk ReCap"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺摄影测量与实景"
                f"三维重建软件数据根{env} {leaf}")
        assert "摄影测量与实景三维重建软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十二批 C" in macro
    for var, leaf in (
            ("$R4", "Agisoft\\Metashape Pro"),
            ("$R4", "pix4d"),
            ("$R3", "DJI Terra"),
            ("$R4", "Autodesk\\Autodesk ReCap")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 摄影测量与实景三维重建软件数据根宏缺 "
            f"{var} {leaf}")
    assert "摄影测量与实景三维重建软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，摄影测量与实景"
        "三维重建软件数据根数据目录被绕过")


def test_surveying_geodesy_data_roots_rejected_all_faces() -> None:
    """273C: surveying and geodesy data-processing roots.

    %APPDATA%\\Trimble\\Trimble Business Center (TBC
    configuration, project templates and User.options),
    %APPDATA%\\Carlson Software (Carlson Survey support
    and user files), %APPDATA%\\MicroSurvey\\MSCAD
    (MicroSurvey CAD workspace and system settings) and
    %APPDATA%\\Blue Marble Geographics\\Geographic
    Calculator x64 (per-user workspace, settings and
    custom geodetic datasource) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes configuration, templates,
    symbol libraries, workspace settings and custom
    coordinate-system data, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十三批 C" in text, (
            f"{face} 测绘与大地测量数据处理软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\trimble\\"
        "trimble business center",
        "c:\\users\\u\\appdata\\roaming\\carlson software",
        "c:\\users\\u\\appdata\\roaming\\microsurvey\\mscad",
        "c:\\users\\u\\appdata\\roaming\\blue marble "
        "geographics\\geographic calculator x64",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Trimble\\Trimble Business Center")
    assert is_root(roaming + "\\Carlson Software\\")
    assert is_root(roaming + "\\MicroSurvey\\MSCAD")
    assert is_root(
        roaming + "\\Blue Marble Geographics\\"
        "Geographic Calculator x64")
    assert not is_root(
        roaming + "\\Trimble\\Trimble Business Center\\JarvisData")
    assert not is_root(roaming + "\\Carlson Software\\JarvisData")
    assert not is_root("D:\\Carlson Software")
    assert not is_root("D:\\Trimble\\Trimble Business Center")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Trimble\\Trimble Business Center"),
        ("{userappdata}", "Carlson Software"),
        ("{userappdata}", "MicroSurvey\\MSCAD"),
        ("{userappdata}",
         "Blue Marble Geographics\\Geographic Calculator x64"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺测绘与大地测量"
                f"数据处理软件数据根{const} {leaf}")
        assert "测绘与大地测量数据处理软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Trimble\\Trimble Business Center"),
        ("APPDATA", "Carlson Software"),
        ("APPDATA", "MicroSurvey\\MSCAD"),
        ("APPDATA",
         "Blue Marble Geographics\\Geographic Calculator x64"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺测绘与大地测量"
                f"数据处理软件数据根{env} {leaf}")
        assert "测绘与大地测量数据处理软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十三批 C" in macro
    for var, leaf in (
            ("$R3", "Trimble\\Trimble Business Center"),
            ("$R3", "Carlson Software"),
            ("$R3", "MicroSurvey\\MSCAD"),
            ("$R3",
             "Blue Marble Geographics\\Geographic Calculator x64")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 测绘与大地测量数据处理软件数据根宏缺 "
            f"{var} {leaf}")
    assert "测绘与大地测量数据处理软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，测绘与大地测量"
        "数据处理软件数据根数据目录被绕过")


def test_display_color_calibration_data_roots_rejected_all_faces() -> None:
    """274C: display colour calibration / ICC profiling roots.

    %APPDATA%\\DisplayCAL (configuration ini, storage and
    logs), %LOCALAPPDATA%\\Datacolor (Spyder software
    Common settings data), %LOCALAPPDATA%\\Calibrite\\
    calibrite PROFILER (profiles and presets) and
    %PROGRAMDATA%\\X-Rite\\i1Profiler (ColorSpaceRGB
    workflows and measurement reference files) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes calibration
    settings, ICC profiles, presets and measurement
    workflows, with no recovery. Reject exactly on all
    faces; dedicated subdirs and ordinary same-name dirs
    stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十四批 C" in text, (
            f"{face} 显示器色彩校准与ICC特性文件软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\displaycal",
        "c:\\users\\u\\appdata\\local\\datacolor",
        "c:\\users\\u\\appdata\\local\\calibrite\\"
        "calibrite profiler",
        "c:\\programdata\\x-rite\\i1profiler",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\DisplayCAL")
    assert is_root(local + "\\Datacolor\\")
    assert is_root(local + "\\Calibrite\\calibrite PROFILER")
    assert is_root("C:\\ProgramData\\X-Rite\\i1Profiler")
    assert not is_root(roaming + "\\DisplayCAL\\JarvisData")
    assert not is_root(local + "\\Datacolor\\JarvisData")
    assert not is_root("D:\\DisplayCAL")
    assert not is_root("D:\\X-Rite\\i1Profiler")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "DisplayCAL"),
        ("{localappdata}", "Datacolor"),
        ("{localappdata}", "Calibrite\\calibrite PROFILER"),
        ("{commonappdata}", "X-Rite\\i1Profiler"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺显示器色彩校准与ICC"
                f"特性文件软件数据根{const} {leaf}")
        assert "显示器色彩校准与ICC特性文件软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "DisplayCAL"),
        ("LOCALAPPDATA", "Datacolor"),
        ("LOCALAPPDATA", "Calibrite\\calibrite PROFILER"),
        ("ProgramData", "X-Rite\\i1Profiler"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺显示器色彩校准与ICC"
                f"特性文件软件数据根{env} {leaf}")
        assert "显示器色彩校准与ICC特性文件软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十四批 C" in macro
    for var, leaf in (
            ("$R3", "DisplayCAL"),
            ("$R4", "Datacolor"),
            ("$R4", "Calibrite\\calibrite PROFILER"),
            ("$R7", "X-Rite\\i1Profiler")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 显示器色彩校准与ICC特性文件软件数据根宏缺 "
            f"{var} {leaf}")
    assert "显示器色彩校准与ICC特性文件软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，显示器色彩校准与ICC"
        "特性文件软件数据根数据目录被绕过")



def test_text_expansion_snippet_data_roots_rejected_all_faces() -> None:
    """275C: text expansion / snippet manager roots.

    %APPDATA%\\PhraseExpress (phrases.pexdb snippet library
    and config.xml), %APPDATA%\\espanso (config and match
    YAML), %APPDATA%\\Beeftext (comboList.json snippet
    library) and %PROGRAMDATA%\\PhraseExpress (all-users
    default config.xml) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes snippet libraries, triggers and
    expansion settings, with no recovery. Reject exactly
    on all faces; dedicated subdirs and ordinary same-name
    dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十五批 C" in text, (
            f"{face} 文本扩展与片段管理软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\phraseexpress",
        "c:\\users\\u\\appdata\\roaming\\espanso",
        "c:\\users\\u\\appdata\\roaming\\beeftext",
        "c:\\programdata\\phraseexpress",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\PhraseExpress")
    assert is_root(roaming + "\\espanso\\")
    assert is_root(roaming + "\\Beeftext")
    assert is_root("C:\\ProgramData\\PhraseExpress")
    assert not is_root(roaming + "\\espanso\\JarvisData")
    assert not is_root(roaming + "\\PhraseExpress\\JarvisData")
    assert not is_root("D:\\espanso")
    assert not is_root("D:\\PhraseExpress")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "PhraseExpress"),
        ("{userappdata}", "espanso"),
        ("{userappdata}", "Beeftext"),
        ("{commonappdata}", "PhraseExpress"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺文本扩展与片段管理"
                f"软件数据根{const} {leaf}")
        assert "文本扩展与片段管理软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "PhraseExpress"),
        ("APPDATA", "espanso"),
        ("APPDATA", "Beeftext"),
        ("ProgramData", "PhraseExpress"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺文本扩展与片段管理"
                f"软件数据根{env} {leaf}")
        assert "文本扩展与片段管理软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十五批 C" in macro
    for var, leaf in (
            ("$R3", "PhraseExpress"),
            ("$R3", "espanso"),
            ("$R3", "Beeftext"),
            ("$R7", "PhraseExpress")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 文本扩展与片段管理软件数据根宏缺 "
            f"{var} {leaf}")
    assert "文本扩展与片段管理软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，文本扩展与片段管理"
        "软件数据根数据目录被绕过")




def test_game_engine_editor_data_roots_rejected_all_faces() -> None:
    """276C: game engine / editor data roots.

    %APPDATA%\\Godot (editor data and settings, export
    templates, app_userdata), %APPDATA%\\Unity (Asset Store
    downloaded packages), %APPDATA%\\GameMakerStudio2 (user
    settings and preferences) and %PROGRAMDATA%\\
    GameMakerStudio2 (system settings, runtimes and build
    tools) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion removes
    editor settings, export templates, downloaded asset
    packages, preferences and runtimes, with no recovery.
    Reject exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十六批 C" in text, (
            f"{face} 游戏开发引擎与编辑器软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\godot",
        "c:\\users\\u\\appdata\\roaming\\unity",
        "c:\\users\\u\\appdata\\roaming\\gamemakerstudio2",
        "c:\\programdata\\gamemakerstudio2",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Godot")
    assert is_root(roaming + "\\Unity\\")
    assert is_root(roaming + "\\GameMakerStudio2")
    assert is_root("C:\\ProgramData\\GameMakerStudio2")
    assert not is_root(roaming + "\\Godot\\JarvisData")
    assert not is_root(roaming + "\\Unity\\JarvisData")
    assert not is_root("D:\\Godot")
    assert not is_root("D:\\Unity")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Godot"),
        ("{userappdata}", "Unity"),
        ("{userappdata}", "GameMakerStudio2"),
        ("{commonappdata}", "GameMakerStudio2"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺游戏开发引擎与编辑器"
                f"软件数据根{const} {leaf}")
        assert "游戏开发引擎与编辑器软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Godot"),
        ("APPDATA", "Unity"),
        ("APPDATA", "GameMakerStudio2"),
        ("ProgramData", "GameMakerStudio2"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺游戏开发引擎与编辑器"
                f"软件数据根{env} {leaf}")
        assert "游戏开发引擎与编辑器软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十六批 C" in macro
    for var, leaf in (
            ("$R3", "Godot"),
            ("$R3", "Unity"),
            ("$R3", "GameMakerStudio2"),
            ("$R7", "GameMakerStudio2")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 游戏开发引擎与编辑器软件数据根宏缺 "
            f"{var} {leaf}")
    assert "游戏开发引擎与编辑器软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，游戏开发引擎与编辑器"
        "软件数据根数据目录被绕过")


def test_latex_typesetting_data_roots_rejected_all_faces() -> None:
    """277C: LaTeX typesetting tool data roots.

    %APPDATA%\\MiKTeX (per-user configuration and install
    tree), %LOCALAPPDATA%\\MiKTeX (per-user data tree),
    %APPDATA%\\texstudio (editor settings, sessions and
    completion data) and %APPDATA%\\TUG\\TeXworks (resource
    folder: completion, configuration, dictionaries and
    templates) are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion removes
    the TeX configuration, installed packages, editor
    settings and templates, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十七批 C" in text, (
            f"{face} LaTeX 排版工具软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\miktex",
        "c:\\users\\u\\appdata\\local\\miktex",
        "c:\\users\\u\\appdata\\roaming\\texstudio",
        "c:\\users\\u\\appdata\\roaming\\tug\\texworks",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\MiKTeX")
    assert is_root(local + "\\MiKTeX\\")
    assert is_root(roaming + "\\texstudio")
    assert is_root(roaming + "\\TUG\\TeXworks")
    assert not is_root(roaming + "\\MiKTeX\\JarvisData")
    assert not is_root(roaming + "\\texstudio\\JarvisData")
    assert not is_root("D:\\MiKTeX")
    assert not is_root("D:\\texstudio")
    assert not is_root("D:\\TeXworks")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "MiKTeX"),
        ("{localappdata}", "MiKTeX"),
        ("{userappdata}", "texstudio"),
        ("{userappdata}", "TUG\\TeXworks"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺 LaTeX 排版工具"
                f"软件数据根 {const} {leaf}")
        assert "LaTeX 排版工具软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "MiKTeX"),
        ("LOCALAPPDATA", "MiKTeX"),
        ("APPDATA", "texstudio"),
        ("APPDATA", "TUG\\TeXworks"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺 LaTeX 排版工具"
                f"软件数据根 {env} {leaf}")
        assert "LaTeX 排版工具软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十七批 C" in macro
    for var, leaf in (
            ("$R3", "MiKTeX"),
            ("$R4", "MiKTeX"),
            ("$R3", "texstudio"),
            ("$R3", "TUG\\TeXworks")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI LaTeX 排版工具软件数据根宏缺 "
            f"{var} {leaf}")
    assert "LaTeX 排版工具软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，LaTeX 排版工具"
        "软件数据根数据目录被绕过")



def test_disk_space_analyzer_data_roots_rejected_all_faces() -> None:
    """278C: disk space analyzer tool data roots.

    %APPDATA%\\WizTree3 (WizTree3.ini settings),
    %APPDATA%\\JAM Software\\TreeSize (ScanHistory.xml
    scan history), %APPDATA%\\JAM Software\\TreeSize
    Professional (XML configuration file) and
    %APPDATA%\\JAM Software\\TreeSize Free (settings)
    are in no exact set on any face. Chosen as program,
    data or backup dir, recursive deletion removes the
    analyzer settings, scan history and configuration,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十八批 C" in text, (
            f"{face} 磁盘空间分析工具软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\wiztree3",
        "c:\\users\\u\\appdata\\roaming\\jam software\\treesize",
        "c:\\users\\u\\appdata\\roaming\\jam software"
        "\\treesize professional",
        "c:\\users\\u\\appdata\\roaming\\jam software"
        "\\treesize free",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\WizTree3")
    assert is_root(roaming + "\\JAM Software\\TreeSize\\")
    assert is_root(
        roaming + "\\JAM Software\\TreeSize Professional")
    assert is_root(roaming + "\\JAM Software\\TreeSize Free")
    assert not is_root(roaming + "\\WizTree3\\JarvisData")
    assert not is_root(
        roaming + "\\JAM Software\\TreeSize\\JarvisData")
    assert not is_root("D:\\WizTree3")
    assert not is_root("D:\\TreeSize")
    assert not is_root("D:\\JAM Software\\TreeSize Free")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "WizTree3"),
        ("{userappdata}", "JAM Software\\TreeSize"),
        ("{userappdata}", "JAM Software\\TreeSize Professional"),
        ("{userappdata}", "JAM Software\\TreeSize Free"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺磁盘空间分析工具"
                f"软件数据根 {const} {leaf}")
        assert "磁盘空间分析工具软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "WizTree3"),
        ("APPDATA", "JAM Software\\TreeSize"),
        ("APPDATA", "JAM Software\\TreeSize Professional"),
        ("APPDATA", "JAM Software\\TreeSize Free"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺磁盘空间分析工具"
                f"软件数据根 {env} {leaf}")
        assert "磁盘空间分析工具软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十八批 C" in macro
    for var, leaf in (
            ("$R3", "WizTree3"),
            ("$R3", "JAM Software\\TreeSize"),
            ("$R3", "JAM Software\\TreeSize Professional"),
            ("$R3", "JAM Software\\TreeSize Free")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 磁盘空间分析工具软件数据根宏缺 "
            f"{var} {leaf}")
    assert "磁盘空间分析工具软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，磁盘空间分析工具"
        "软件数据根数据目录被绕过")




def test_karaoke_software_data_roots_rejected_all_faces() -> None:
    """279C: karaoke software data roots.

    %APPDATA%\\Doblon\\Siglos Karaoke Professional
    (settings traces), %LOCALAPPDATA%\\Doblon\\Siglos
    Karaoke Professional (siglos.db song database),
    %APPDATA%\\Doblon\\Siglos Karaoke Player
    (Visualizations plugins) and %APPDATA%\\Doblon\\
    Karaoke Video Creator (Backgrounds) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes the song
    database, settings, plugins and backgrounds, with
    no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百七十九批 C" in text, (
            f"{face} 卡拉OK软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\doblon"
        "\\siglos karaoke professional",
        "c:\\users\\u\\appdata\\local\\doblon"
        "\\siglos karaoke professional",
        "c:\\users\\u\\appdata\\roaming\\doblon"
        "\\siglos karaoke player",
        "c:\\users\\u\\appdata\\roaming\\doblon"
        "\\karaoke video creator",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(
        roaming + "\\Doblon\\Siglos Karaoke Professional")
    assert is_root(
        local + "\\Doblon\\Siglos Karaoke Professional\\")
    assert is_root(
        roaming + "\\Doblon\\Siglos Karaoke Player")
    assert is_root(
        roaming + "\\Doblon\\Karaoke Video Creator")
    assert not is_root(
        roaming + "\\Doblon\\Siglos Karaoke Professional"
        "\\JarvisData")
    assert not is_root(
        local + "\\Doblon\\Siglos Karaoke Professional"
        "\\JarvisData")
    assert not is_root("D:\\Siglos Karaoke Professional")
    assert not is_root("D:\\Karaoke Video Creator")
    assert not is_root(
        "D:\\Doblon\\Siglos Karaoke Player")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Doblon\\Siglos Karaoke Professional"),
        ("{localappdata}", "Doblon\\Siglos Karaoke Professional"),
        ("{userappdata}", "Doblon\\Siglos Karaoke Player"),
        ("{userappdata}", "Doblon\\Karaoke Video Creator"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺卡拉OK"
                f"软件数据根 {const} {leaf}")
        assert "卡拉OK软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Doblon\\Siglos Karaoke Professional"),
        ("LOCALAPPDATA", "Doblon\\Siglos Karaoke Professional"),
        ("APPDATA", "Doblon\\Siglos Karaoke Player"),
        ("APPDATA", "Doblon\\Karaoke Video Creator"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺卡拉OK"
                f"软件数据根 {env} {leaf}")
        assert "卡拉OK软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百七十九批 C" in macro
    for var, leaf in (
            ("$R3", "Doblon\\Siglos Karaoke Professional"),
            ("$R4", "Doblon\\Siglos Karaoke Professional"),
            ("$R3", "Doblon\\Siglos Karaoke Player"),
            ("$R3", "Doblon\\Karaoke Video Creator")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 卡拉OK软件数据根宏缺 "
            f"{var} {leaf}")
    assert "卡拉OK软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，卡拉OK"
        "软件数据根数据目录被绕过")
def test_astrology_software_data_roots_rejected_all_faces() -> None:
    """280C: astrology software data roots.

    %APPDATA%\\Astrolabe\\SolarFireX (roaming profile),
    %LOCALAPPDATA%\\Astrolabe\\SolarFireX (local
    profile), %LOCALAPPDATA%\\TimePassages (logs and
    crash dumps) and %LOCALAPPDATA%\\HorosaDesktop
    (desktop runtime data) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes chart profiles,
    settings, logs and runtime data, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十批 C" in text, (
            f"{face} 占星软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\astrolabe"
        "\\solarfirex",
        "c:\\users\\u\\appdata\\local\\astrolabe"
        "\\solarfirex",
        "c:\\users\\u\\appdata\\local\\timepassages",
        "c:\\users\\u\\appdata\\local\\horosadesktop",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\Astrolabe\\SolarFireX")
    assert is_root(local + "\\Astrolabe\\SolarFireX\\")
    assert is_root(local + "\\TimePassages")
    assert is_root(local + "\\HorosaDesktop")
    assert not is_root(
        roaming + "\\Astrolabe\\SolarFireX\\JarvisData")
    assert not is_root(local + "\\TimePassages\\JarvisData")
    assert not is_root("D:\\SolarFireX")
    assert not is_root("D:\\TimePassages")
    assert not is_root("D:\\Astrolabe\\SolarFireX")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Astrolabe\\SolarFireX"),
        ("{localappdata}", "Astrolabe\\SolarFireX"),
        ("{localappdata}", "TimePassages"),
        ("{localappdata}", "HorosaDesktop"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺占星"
                f"软件数据根 {const} {leaf}")
        assert "占星软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("APPDATA", "Astrolabe\\SolarFireX"),
        ("LOCALAPPDATA", "Astrolabe\\SolarFireX"),
        ("LOCALAPPDATA", "TimePassages"),
        ("LOCALAPPDATA", "HorosaDesktop"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺占星"
                f"软件数据根 {env} {leaf}")
        assert "占星软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十批 C" in macro
    for var, leaf in (
            ("$R3", "Astrolabe\\SolarFireX"),
            ("$R4", "Astrolabe\\SolarFireX"),
            ("$R4", "TimePassages"),
            ("$R4", "HorosaDesktop")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 占星软件数据根宏缺 "
            f"{var} {leaf}")
    assert "占星软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，占星"
        "软件数据根数据目录被绕过")
def test_planetarium_star_chart_data_roots_rejected_all_faces() -> None:
    """281C: planetarium/star-chart software data roots.

    %LOCALAPPDATA%\\Simulation Curriculum\\Starry
    Night Prefs (Starry Night 7 Sky Data overrides and
    preferences), %LOCALAPPDATA%\\Simulation
    Curriculum\\Starry Night 8 Prefs (Starry Night 8
    Sky Data overrides and preferences),
    %LOCALAPPDATA%\\skychart (Cartes du Ciel config
    and database) and %APPDATA%\\Knightware\\Deep-Sky
    Planner 9 (application data and orbital elements)
    are in no exact set on any face. Chosen as
    program, data or backup dir, recursive deletion
    removes sky data, preferences, config, database
    and observing data, with no recovery. Reject
    exactly on all faces; dedicated subdirs and
    ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十一批 C" in text, (
            f"{face} 天文馆星图软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\simulation curriculum"
        "\\starry night prefs",
        "c:\\users\\u\\appdata\\local\\simulation curriculum"
        "\\starry night 8 prefs",
        "c:\\users\\u\\appdata\\local\\skychart",
        "c:\\users\\u\\appdata\\roaming\\knightware"
        "\\deep-sky planner 9",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(
        local + "\\Simulation Curriculum\\Starry Night Prefs")
    assert is_root(
        local + "\\Simulation Curriculum\\Starry Night 8 Prefs\\")
    assert is_root(local + "\\skychart")
    assert is_root(roaming + "\\Knightware\\Deep-Sky Planner 9")
    assert not is_root(
        local + "\\Simulation Curriculum\\Starry Night Prefs"
        "\\JarvisData")
    assert not is_root(local + "\\skychart\\JarvisData")
    assert not is_root("D:\\Starry Night Prefs")
    assert not is_root("D:\\skychart")
    assert not is_root("D:\\Knightware\\Deep-Sky Planner 9")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}",
         "Simulation Curriculum\\Starry Night Prefs"),
        ("{localappdata}",
         "Simulation Curriculum\\Starry Night 8 Prefs"),
        ("{localappdata}", "skychart"),
        ("{userappdata}", "Knightware\\Deep-Sky Planner 9"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺天文馆星图"
                f"软件数据根 {const} {leaf}")
        assert "天文馆星图软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_roots = (
        ("LOCALAPPDATA",
         "Simulation Curriculum\\Starry Night Prefs"),
        ("LOCALAPPDATA",
         "Simulation Curriculum\\Starry Night 8 Prefs"),
        ("LOCALAPPDATA", "skychart"),
        ("APPDATA", "Knightware\\Deep-Sky Planner 9"),
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for env, leaf in ps_roots:
            assert f'Join-Path $env:{env} "{leaf}"' in pred, (
                f"PS1 {label}危险根集缺天文馆星图"
                f"软件数据根 {env} {leaf}")
        assert "天文馆星图软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十一批 C" in macro
    for var, leaf in (
            ("$R4", "Simulation Curriculum\\Starry Night Prefs"),
            ("$R4", "Simulation Curriculum\\Starry Night 8 Prefs"),
            ("$R4", "skychart"),
            ("$R3", "Knightware\\Deep-Sky Planner 9")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 天文馆星图软件数据根宏缺 "
            f"{var} {leaf}")
    assert "天文馆星图软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，天文馆星图"
        "软件数据根数据目录被绕过")
def test_acoustic_measurement_room_correction_data_roots_rejected_all_faces() -> None:
    """282C: acoustic measurement/room correction data roots.

    %USERPROFILE%\\REW (REW diagnostic logs, temporary
    measurement copies and rewprefs.txt preferences),
    Documents\\Smaart Suite (Smaart configuration and
    microphone correction curves),
    %LOCALAPPDATA%\\Sonarworks\\SoundID Reference
    (speaker/headphone calibration profiles, microphone
    profiles and Systemwide config) and
    %LOCALAPPDATA%\\ARC Genesis (ARC Genesis microphone
    calibration files) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes measurement logs, configuration,
    calibration profiles and correction data, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十二批 C" in text, (
            f"{face} 声学测量与房间校正软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\rew",
        "c:\\users\\u\\documents\\smaart suite",
        "c:\\users\\u\\appdata\\local\\sonarworks"
        "\\soundid reference",
        "c:\\users\\u\\appdata\\local\\arc genesis",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root("C:\\Users\\u\\REW")
    assert is_root("C:\\Users\\u\\Documents\\Smaart Suite\\")
    assert is_root(local + "\\Sonarworks\\SoundID Reference")
    assert is_root(local + "\\ARC Genesis")
    assert not is_root("C:\\Users\\u\\REW\\JarvisData")
    assert not is_root(
        "C:\\Users\\u\\Documents\\Smaart Suite\\JarvisData")
    assert not is_root("D:\\REW")
    assert not is_root("D:\\Smaart Suite")
    assert not is_root("D:\\Sonarworks\\SoundID Reference")
    assert not is_root("D:\\ARC Genesis")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", "REW"),
        ("{userdocs}", "Smaart Suite"),
        ("{localappdata}", "Sonarworks\\SoundID Reference"),
        ("{localappdata}", "ARC Genesis"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺声学测量与房间"
                f"校正软件数据根 {const} {leaf}")
        assert "声学测量与房间校正软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:USERPROFILE "REW"',
        'Join-Path (Join-Path $env:USERPROFILE "Documents")'
        ' "Smaart Suite"',
        'Join-Path $env:LOCALAPPDATA'
        ' "Sonarworks\\SoundID Reference"',
        'Join-Path $env:LOCALAPPDATA "ARC Genesis"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺声学测量与房间"
                f"校正软件数据根 {needle}")
        assert "声学测量与房间校正软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十二批 C" in macro
    for var, leaf in (
            ("$PROFILE", "REW"),
            ("$DOCUMENTS", "Smaart Suite"),
            ("$R4", "Sonarworks\\SoundID Reference"),
            ("$R4", "ARC Genesis")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 声学测量与房间校正软件数据根宏缺 "
            f"{var} {leaf}")
    assert "声学测量与房间校正软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，声学测量与房间"
        "校正软件数据根数据目录被绕过")
def test_git_gui_client_data_roots_rejected_all_faces() -> None:
    """283C: Git GUI client data roots, all faces.

    %APPDATA%\\.gitkraken (GitKraken Desktop profiles,
    preferences and integration state),
    %LOCALAPPDATA%\\Atlassian\\SourceTree (SourceTree
    bookmarks, open tabs, hosted accounts, custom actions
    and log), %APPDATA%\\GitHub Desktop (GitHub Desktop
    user data and logs) and %APPDATA%\\syntevo\\SmartGit
    (SmartGit per-major-version settings directories,
    license and logs) are in no exact set on any face.
    Chosen as program, data or backup dir, recursive
    deletion removes profiles, preferences, bookmarks,
    repository lists, settings and logs, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十三批 C" in text, (
            f"{face} Git图形客户端软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\.gitkraken",
        "c:\\users\\u\\appdata\\local\\atlassian\\sourcetree",
        "c:\\users\\u\\appdata\\roaming\\github desktop",
        "c:\\users\\u\\appdata\\roaming\\syntevo\\smartgit",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\.gitkraken")
    assert is_root(local + "\\Atlassian\\SourceTree\\")
    assert is_root(roaming + "\\GitHub Desktop")
    assert is_root(roaming + "\\syntevo\\SmartGit")
    assert not is_root(roaming + "\\.gitkraken\\JarvisData")
    assert not is_root(
        local + "\\Atlassian\\SourceTree\\JarvisData")
    assert not is_root("D:\\.gitkraken")
    assert not is_root("D:\\Atlassian\\SourceTree")
    assert not is_root("D:\\GitHub Desktop")
    assert not is_root("D:\\syntevo\\SmartGit")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", ".gitkraken"),
        ("{localappdata}", "Atlassian\\SourceTree"),
        ("{userappdata}", "GitHub Desktop"),
        ("{userappdata}", "syntevo\\SmartGit"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺Git图形客户端"
                f"软件数据根 {const} {leaf}")
        assert "Git图形客户端软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:APPDATA ".gitkraken"',
        'Join-Path $env:LOCALAPPDATA'
        ' "Atlassian\\SourceTree"',
        'Join-Path $env:APPDATA "GitHub Desktop"',
        'Join-Path $env:APPDATA "syntevo\\SmartGit"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺Git图形客户端"
                f"软件数据根 {needle}")
        assert "Git图形客户端软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十三批 C" in macro
    for var, leaf in (
            ("$R3", ".gitkraken"),
            ("$R4", "Atlassian\\SourceTree"),
            ("$R3", "GitHub Desktop"),
            ("$R3", "syntevo\\SmartGit")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI Git图形客户端软件数据根宏缺 "
            f"{var} {leaf}")
    assert "Git图形客户端软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，Git图形客户端"
        "软件数据根数据目录被绕过")
def test_network_capture_proxy_debug_data_roots_rejected() -> None:
    """284C: network capture/proxy debug data roots, all faces.

    %APPDATA%\\Wireshark (Wireshark personal configuration:
    profiles, preferences, filters and plugins),
    Documents\\Fiddler2 (Fiddler Classic Captures history,
    Scripts and Inspectors), %APPDATA%\\Charles (Charles
    charles.config) and %USERPROFILE%\\.mitmproxy
    (mitmproxy config.yaml and CA files) are in no exact
    set on any face. Chosen as program, data or backup
    dir, recursive deletion removes profiles, capture
    history, scripts, configuration and certificates,
    with no recovery. Reject exactly on all faces;
    dedicated subdirs and ordinary same-name dirs stay
    allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十四批 C" in text, (
            f"{face} 网络抓包与代理调试软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\wireshark",
        "c:\\users\\u\\documents\\fiddler2",
        "c:\\users\\u\\appdata\\roaming\\charles",
        "c:\\users\\u\\.mitmproxy",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    docs = "C:\\Users\\u\\Documents"
    assert is_root(roaming + "\\Wireshark")
    assert is_root(docs + "\\Fiddler2\\")
    assert is_root(roaming + "\\Charles")
    assert is_root("C:\\Users\\u\\.mitmproxy")
    assert not is_root(roaming + "\\Wireshark\\JarvisData")
    assert not is_root(docs + "\\Fiddler2\\JarvisData")
    assert not is_root("D:\\Wireshark")
    assert not is_root("D:\\Fiddler2")
    assert not is_root("D:\\Charles")
    assert not is_root("D:\\.mitmproxy")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Wireshark"),
        ("{userdocs}", "Fiddler2"),
        ("{userappdata}", "Charles"),
        ("{%USERPROFILE}", ".mitmproxy"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺网络抓包与代理"
                f"调试软件数据根 {const} {leaf}")
        assert "网络抓包与代理调试软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:APPDATA "Wireshark"',
        'Join-Path (Join-Path $env:USERPROFILE "Documents")'
        ' "Fiddler2"',
        'Join-Path $env:APPDATA "Charles"',
        'Join-Path $env:USERPROFILE ".mitmproxy"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺网络抓包与代理"
                f"调试软件数据根 {needle}")
        assert "网络抓包与代理调试软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十四批 C" in macro
    for var, leaf in (
            ("$R3", "Wireshark"),
            ("$DOCUMENTS", "Fiddler2"),
            ("$R3", "Charles"),
            ("$PROFILE", ".mitmproxy")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 网络抓包与代理调试软件数据根宏缺 "
            f"{var} {leaf}")
    assert "网络抓包与代理调试软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，网络抓包与代理"
        "调试软件数据根数据目录被绕过")
def test_circuit_simulation_data_roots_rejected() -> None:
    """285C: circuit simulation data roots, all faces.

    %LOCALAPPDATA%\\LTspice (LTspice libraries, symbols
    and examples), %PROGRAMDATA%\\National Instruments\\
    Circuit Design Suite (Multisim master component
    database), %PROGRAMDATA%\\Labcenter Electronics\\
    Proteus 9 Professional (Proteus libraries, samples
    and MCAD models) and %APPDATA%\\SIMetrix
    Technologies\\SIMetrix800 (SIMetrix user device
    catalog and configuration) are in no exact set on
    any face. Chosen as program, data or backup dir,
    recursive deletion removes libraries, symbols,
    component databases, models and configuration, with
    no recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十五批 C" in text, (
            f"{face} 电路仿真软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local\\ltspice",
        "c:\\programdata\\national instruments"
        "\\circuit design suite",
        "c:\\programdata\\labcenter electronics"
        "\\proteus 9 professional",
        "c:\\users\\u\\appdata\\roaming"
        "\\simetrix technologies\\simetrix800",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(local + "\\LTspice")
    assert is_root(
        "C:\\ProgramData\\National Instruments"
        "\\Circuit Design Suite\\")
    assert is_root(
        "C:\\ProgramData\\Labcenter Electronics"
        "\\Proteus 9 Professional")
    assert is_root(
        roaming + "\\SIMetrix Technologies\\SIMetrix800")
    assert not is_root(local + "\\LTspice\\JarvisData")
    assert not is_root(
        roaming + "\\SIMetrix Technologies"
        "\\SIMetrix800\\JarvisData")
    assert not is_root("D:\\LTspice")
    assert not is_root("D:\\Circuit Design Suite")
    assert not is_root("D:\\Proteus 9 Professional")
    assert not is_root("D:\\SIMetrix800")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "LTspice"),
        ("{commonappdata}",
         "National Instruments\\Circuit Design Suite"),
        ("{commonappdata}",
         "Labcenter Electronics\\Proteus 9 Professional"),
        ("{userappdata}",
         "SIMetrix Technologies\\SIMetrix800"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺电路仿真"
                f"软件数据根 {const} {leaf}")
        assert "电路仿真软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:LOCALAPPDATA "LTspice"',
        'Join-Path $env:ProgramData "National Instruments'
        '\\Circuit Design Suite"',
        'Join-Path $env:ProgramData "Labcenter Electronics'
        '\\Proteus 9 Professional"',
        'Join-Path $env:APPDATA "SIMetrix Technologies'
        '\\SIMetrix800"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺电路仿真"
                f"软件数据根 {needle}")
        assert "电路仿真软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十五批 C" in macro
    for var, leaf in (
            ("$R4", "LTspice"),
            ("$R7",
             "National Instruments\\Circuit Design Suite"),
            ("$R7",
             "Labcenter Electronics\\Proteus 9 Professional"),
            ("$R3", "SIMetrix Technologies\\SIMetrix800")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 电路仿真软件数据根宏缺 "
            f"{var} {leaf}")
    assert "电路仿真软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，电路仿真"
        "软件数据根数据目录被绕过")


def test_chemistry_molecular_modeling_data_roots_rejected() -> None:
    """286C: chemistry structure/molecular modeling roots.

    %LOCALAPPDATA%\\OpenChemistry\\Avogadro (Avogadro
    user plugins and data), %USERPROFILE%\\chemaxon
    (MarvinSketch configuration, templates and homology
    definitions), %PROGRAMDATA%\\PerkinElmerInformatics
    (ChemDraw Items preferences, templates, nicknames
    and hotkeys under ChemOffice) and
    %LOCALAPPDATA%\\UCSF\\ChimeraX (ChimeraX
    preferences, history and user bundles) are in no
    exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes plugins,
    templates, preferences, nicknames and bundles, with
    no recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十六批 C" in text, (
            f"{face} 化学结构与分子建模软件数据根处"
            "未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\local"
        "\\openchemistry\\avogadro",
        "c:\\users\\u\\chemaxon",
        "c:\\programdata\\perkinelmerinformatics",
        "c:\\users\\u\\appdata\\local\\ucsf\\chimerax",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(local + "\\OpenChemistry\\Avogadro")
    assert is_root("C:\\Users\\u\\chemaxon\\")
    assert is_root("C:\\ProgramData\\PerkinElmerInformatics")
    assert is_root(local + "\\UCSF\\ChimeraX")
    assert not is_root(
        local + "\\OpenChemistry\\Avogadro\\JarvisData")
    assert not is_root("C:\\Users\\u\\chemaxon\\JarvisData")
    assert not is_root(
        "C:\\ProgramData\\PerkinElmerInformatics\\JarvisData")
    assert not is_root(local + "\\UCSF\\ChimeraX\\JarvisData")
    assert not is_root("D:\\Avogadro")
    assert not is_root("D:\\chemaxon")
    assert not is_root("D:\\PerkinElmerInformatics")
    assert not is_root("D:\\ChimeraX")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{localappdata}", "OpenChemistry\\Avogadro"),
        ("{%USERPROFILE}", "chemaxon"),
        ("{commonappdata}", "PerkinElmerInformatics"),
        ("{localappdata}", "UCSF\\ChimeraX"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺化学结构与"
                f"分子建模软件数据根 {const} {leaf}")
        assert "化学结构与分子建模软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:LOCALAPPDATA "OpenChemistry'
        '\\Avogadro"',
        'Join-Path $env:USERPROFILE "chemaxon"',
        'Join-Path $env:ProgramData '
        '"PerkinElmerInformatics"',
        'Join-Path $env:LOCALAPPDATA "UCSF\\ChimeraX"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺化学结构与"
                f"分子建模软件数据根 {needle}")
        assert "化学结构与分子建模软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十六批 C" in macro
    for var, leaf in (
            ("$R4", "OpenChemistry\\Avogadro"),
            ("$PROFILE", "chemaxon"),
            ("$R7", "PerkinElmerInformatics"),
            ("$R4", "UCSF\\ChimeraX")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 化学结构与分子建模软件数据根宏缺 "
            f"{var} {leaf}")
    assert "化学结构与分子建模软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，化学结构与"
        "分子建模软件数据根数据目录被绕过")


def test_microscopy_bioimage_analysis_data_roots_rejected() -> None:
    """287C: microscopy/bioimage analysis data roots.

    %USERPROFILE%\\.imagej (ImageJ/Fiji IJ_Prefs
    preferences), %APPDATA%\\QuPath (QuPath per-version
    extensions and user data), %LOCALAPPDATA%\\napari
    (napari per-environment settings.yaml) and
    %LOCALAPPDATA%\\Micro-Manager (Micro-Manager user
    profiles and acquisition settings) are in no exact
    set on any face. Chosen as program, data or backup
    dir, recursive deletion removes preferences,
    extensions, settings and profiles, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十七批 C" in text, (
            f"{face} 显微成像与生物图像分析软件数据根"
            "处未登记三面口径")
    roots = (
        "c:\\users\\u\\.imagej",
        "c:\\users\\u\\appdata\\roaming\\qupath",
        "c:\\users\\u\\appdata\\local\\napari",
        "c:\\users\\u\\appdata\\local\\micro-manager",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root("C:\\Users\\u\\.imagej")
    assert is_root(roaming + "\\QuPath\\")
    assert is_root(local + "\\napari")
    assert is_root(local + "\\Micro-Manager")
    assert not is_root("C:\\Users\\u\\.imagej\\JarvisData")
    assert not is_root(roaming + "\\QuPath\\JarvisData")
    assert not is_root(local + "\\napari\\JarvisData")
    assert not is_root(local + "\\Micro-Manager\\JarvisData")
    assert not is_root("D:\\.imagej")
    assert not is_root("D:\\QuPath")
    assert not is_root("D:\\napari")
    assert not is_root("D:\\Micro-Manager")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{%USERPROFILE}", ".imagej"),
        ("{userappdata}", "QuPath"),
        ("{localappdata}", "napari"),
        ("{localappdata}", "Micro-Manager"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺显微成像与生物"
                f"图像分析软件数据根 {const} {leaf}")
        assert "显微成像与生物图像分析软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:USERPROFILE ".imagej"',
        'Join-Path $env:APPDATA "QuPath"',
        'Join-Path $env:LOCALAPPDATA "napari"',
        'Join-Path $env:LOCALAPPDATA "Micro-Manager"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺显微成像与生物"
                f"图像分析软件数据根 {needle}")
        assert "显微成像与生物图像分析软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十七批 C" in macro
    for var, leaf in (
            ("$PROFILE", ".imagej"),
            ("$R3", "QuPath"),
            ("$R4", "napari"),
            ("$R4", "Micro-Manager")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 显微成像与生物图像分析软件数据根"
            f"宏缺 {var} {leaf}")
    assert "显微成像与生物图像分析软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，显微成像与生物"
        "图像分析软件数据根数据目录被绕过")


def test_remote_sensing_geospatial_imaging_data_roots_rejected() -> None:
    """288C: remote sensing/geospatial imaging data roots.

    %APPDATA%\\SNAP (ESA SNAP Desktop configuration,
    preferences and extension modules), %USERPROFILE%\\.idl
    (ENVI preferences, extensions and custom code),
    %LOCALAPPDATA%\\GlobalMapper (Global Mapper custom
    settings, shaders and online sources) and
    %APPDATA%\\ESRI\\ArcGISPro (ArcGIS Pro roaming
    favorites and settings) are in no exact set on any
    face. Chosen as program, data or backup dir,
    recursive deletion removes configuration, preferences,
    extensions and settings, with no recovery. Reject
    exactly on all faces; dedicated subdirs and ordinary
    same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十八批 C" in text, (
            f"{face} 遥感与地理空间影像处理软件数据根"
            "处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\snap",
        "c:\\users\\u\\.idl",
        "c:\\users\\u\\appdata\\local\\globalmapper",
        "c:\\users\\u\\appdata\\roaming\\esri\\arcgispro",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    local = "C:\\Users\\u\\AppData\\Local"
    assert is_root(roaming + "\\SNAP")
    assert is_root("C:\\Users\\u\\.idl\\")
    assert is_root(local + "\\GlobalMapper")
    assert is_root(roaming + "\\ESRI\\ArcGISPro")
    assert not is_root(roaming + "\\SNAP\\JarvisData")
    assert not is_root("C:\\Users\\u\\.idl\\JarvisData")
    assert not is_root(local + "\\GlobalMapper\\JarvisData")
    assert not is_root(roaming + "\\ESRI\\ArcGISPro\\JarvisData")
    assert not is_root("D:\\SNAP")
    assert not is_root("D:\\.idl")
    assert not is_root("D:\\GlobalMapper")
    assert not is_root("D:\\ESRI\\ArcGISPro")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "SNAP"),
        ("{%USERPROFILE}", ".idl"),
        ("{localappdata}", "GlobalMapper"),
        ("{userappdata}", "ESRI\\ArcGISPro"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺遥感与地理空间"
                f"影像处理软件数据根 {const} {leaf}")
        assert "遥感与地理空间影像处理软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:APPDATA "SNAP"',
        'Join-Path $env:USERPROFILE ".idl"',
        'Join-Path $env:LOCALAPPDATA "GlobalMapper"',
        'Join-Path $env:APPDATA "ESRI\\ArcGISPro"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺遥感与地理空间"
                f"影像处理软件数据根 {needle}")
        assert "遥感与地理空间影像处理软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十八批 C" in macro
    for var, leaf in (
            ("$R3", "SNAP"),
            ("$PROFILE", ".idl"),
            ("$R4", "GlobalMapper"),
            ("$R3", "ESRI\\ArcGISPro")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 遥感与地理空间影像处理软件数据根"
            f"宏缺 {var} {leaf}")
    assert "遥感与地理空间影像处理软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，遥感与地理空间"
        "影像处理软件数据根数据目录被绕过")



def test_motion_capture_movement_analysis_data_roots_rejected() -> None:
    """289C: motion capture/movement analysis data roots.

    %APPDATA%\\Kinovea (Kinovea preferences, plugins and
    calibration), %APPDATA%\\Vicon (Vicon Nexus private
    configurations), %APPDATA%\\Qualisys (Qualisys QTM
    project presets) and %ProgramData%\\OptiTrack\\Motive
    (OptiTrack Motive presets and device profiles) are in
    no exact set on any face. Chosen as program, data or
    backup dir, recursive deletion removes preferences,
    configurations, presets and profiles, with no
    recovery. Reject exactly on all faces; dedicated
    subdirs and ordinary same-name dirs stay allowed.
    """
    for face, text in (("PS1", PS1), ("ISS", ISS), ("NSI", NSI)):
        assert "第二百八十九批 C" in text, (
            f"{face} 动作捕捉与运动分析软件数据根"
            "处未登记三面口径")
    roots = (
        "c:\\users\\u\\appdata\\roaming\\kinovea",
        "c:\\users\\u\\appdata\\roaming\\vicon",
        "c:\\users\\u\\appdata\\roaming\\qualisys",
        "c:\\programdata\\optitrack\\motive",
    )

    def is_root(path: str) -> bool:
        return path.rstrip("\\").lower() in roots

    roaming = "C:\\Users\\u\\AppData\\Roaming"
    assert is_root(roaming + "\\Kinovea")
    assert is_root(roaming + "\\Vicon\\")
    assert is_root(roaming + "\\Qualisys")
    assert is_root("C:\\ProgramData\\OptiTrack\\Motive")
    assert not is_root(roaming + "\\Kinovea\\JarvisData")
    assert not is_root(roaming + "\\Vicon\\JarvisData")
    assert not is_root(roaming + "\\Qualisys\\JarvisData")
    assert not is_root("C:\\ProgramData\\OptiTrack\\Motive\\JarvisData")
    assert not is_root("D:\\Kinovea")
    assert not is_root("D:\\Vicon")
    assert not is_root("D:\\Qualisys")
    assert not is_root("D:\\OptiTrack\\Motive")
    dedicated = ISS[ISS.index("function IsDangerousDedicatedDir"):]
    dedicated = dedicated[:dedicated.index(
        "function IsDangerousProgramDir")]
    program = ISS[ISS.index("function IsDangerousProgramDir"):]
    program = program[:program.index("function DriveKindHint")]
    iss_roots = (
        ("{userappdata}", "Kinovea"),
        ("{userappdata}", "Vicon"),
        ("{userappdata}", "Qualisys"),
        ("{commonappdata}", "OptiTrack\\Motive"),
    )
    for label, pred in (("数据/备份", dedicated), ("程序", program)):
        for const, leaf in iss_roots:
            assert (f"ExpandConstant('{const}') +\n"
                    f"      '\\{leaf}')") in pred, (
                f"ISS {label}危险根集缺动作捕捉与运动"
                f"分析软件数据根 {const} {leaf}")
        assert "动作捕捉与运动分析软件数据根" in pred
    install = PS1[PS1.index("function Assert-SafeInstallDir"):]
    install = install[:install.index(
        "function Test-HasShortNameSegment")]
    dedicated_ps = PS1[PS1.index("function Assert-SafeDedicatedDir"):]
    dedicated_ps = dedicated_ps[:dedicated_ps.index(
        "function Assert-FreeSpaceMB")]
    ps_needles = (
        'Join-Path $env:APPDATA "Kinovea"',
        'Join-Path $env:APPDATA "Vicon"',
        'Join-Path $env:APPDATA "Qualisys"',
        'Join-Path $env:ProgramData "OptiTrack\\Motive"',
    )
    for label, pred in (("程序", install), ("数据/备份", dedicated_ps)):
        for needle in ps_needles:
            assert needle in pred, (
                f"PS1 {label}危险根集缺动作捕捉与运动"
                f"分析软件数据根 {needle}")
        assert "动作捕捉与运动分析软件数据根" in pred
    macro = NSI[NSI.index("共享系统根精确拒绝（第一百三十八批"):]
    macro = macro[:macro.index("!macroend")]
    assert "第二百八十九批 C" in macro
    for var, leaf in (
            ("$R3", "Kinovea"),
            ("$R3", "Vicon"),
            ("$R3", "Qualisys"),
            ("$R7", "OptiTrack\\Motive")):
        assert f'"{var}\\{leaf}"' in macro, (
            f"NSI 动作捕捉与运动分析软件数据根"
            f"宏缺 {var} {leaf}")
    assert "动作捕捉与运动分析软件数据根" in macro
    guard = NSI[NSI.index("!macro JarvisGuardInstDir"):]
    guard = guard[:guard.index("!macroend")]
    assert "JarvisRejectSharedRootExact $JarvisGuardDir" in guard
    offer = NSI[NSI.index("Function un.JarvisOfferDeleteData"):]
    offer = offer[:offer.index("FunctionEnd")]
    assert "JarvisRejectSharedRootExact $JarvisDataDir" in offer
    assert offer.index(
        "JarvisRejectSharedRootExact $JarvisDataDir") < offer.index(
        'RMDir /r "$JarvisDataDir"')
    preflight = NSI[NSI.index("-SkipCopy -PreflightOnly"):]
    assert "$JarvisDataArg" in preflight[:200], (
        "NSI /DATA= 未进 PS1 预检，动作捕捉与运动"
        "分析软件数据根数据目录被绕过")
