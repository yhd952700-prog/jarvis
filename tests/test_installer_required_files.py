"""安装器必备文件清单五处一致性测试。

单一来源：``src/desktop/diagnostics.py`` 的 ``_INSTALL_REQUIRED_ENTRIES``。
另四处必须与它逐项一致：
  * ``Install-Jarvis.ps1`` 的 ``$RequiredFiles`` 数组；
  * ``installer/jarvis-setup.nsi`` 解压后核对块（REQUIRED-FILES-CHECK 标记内，
  LogicLib ``${IfNot} ${FileExists}`` 结构化判定，第六十六批 C）
    的 ``IfFileExists "$INSTDIR\\..."`` 路径；
  * ``installer/jarvis.iss`` 装后核对块（REQUIRED-FILES-CHECK 标记内，
    第二十批 C 补：Inno 是 CI 真安装器，此前无装后核对）；
  * ``packaging/stage_payload.py`` 的 ``_INSTALL_REQUIRED_PATHS``（打包时对
    这 19 项逐项算 SHA256 写进随包的 ``install-manifest.json``）。

另钉住双引擎根传播（第二十批 C）：升级器 INSTALL_ROOTS 覆盖升级包
全部根、双引擎三根严格剪枝、ISS [InstallDelete] 整根清、生命周期
E2E L01 验双引擎六件；第二十一批 C 补齐其余安装面同口径：NSI
解压前清根（先过目录护栏）、PS1 zip 覆盖复制前清根（同目录护栏）、
ISS [UninstallDelete] 卸载整根删、L07/L11 种旧件真机核对。

另钉住两处防护：
  * NSI ``.onInit`` 的注册表旧路径探测用 src/__init__.py +
    runtime/pythonw.exe + 前端标志任一（ui2-workbench/index.html
    或旧 console/index.html，外部兼容）；
  * NSI 不再含 ``InstallDirRegKey``（盲目沿用旧值是 0.8.0 真机首装失败
    的根因之一），且有 ``.onVerifyInstDir`` 拦截 D:\\JarvisData；
  * PS1 的缺失报错必须提示检查杀毒软件隔离区。

解析只用 ast / 正则，不 import 业务模块，跑得快、无副作用。
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIAGNOSTICS = ROOT / "src" / "desktop" / "diagnostics.py"
PS1 = ROOT / "Install-Jarvis.ps1"
NSI = ROOT / "installer" / "jarvis-setup.nsi"
STAGE_PAYLOAD = ROOT / "packaging" / "stage_payload.py"

#: .onInit 注册表旧路径探测（第三十一批步3：前端标志任一，
#: 旧 console 标志只作外部兼容识别、不在必备清单内）。
ONINIT_PROBE = {
    "src/__init__.py",
    "runtime/pythonw.exe",
    "ui2-workbench/index.html",
    "console/index.html",
}


def _canonical_paths() -> list[str]:
    """从 diagnostics.py 用 AST 取 _INSTALL_REQUIRED_ENTRIES 的路径列。"""
    tree = ast.parse(DIAGNOSTICS.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "_INSTALL_REQUIRED_ENTRIES":
                    entries = ast.literal_eval(node.value)
                    assert isinstance(entries, (tuple, list)) and entries, "清单为空"
                    paths = []
                    for entry in entries:
                        assert isinstance(entry, (tuple, list)) and len(entry) == 2, entry
                        path, kind = entry
                        assert isinstance(path, str) and path, entry
                        assert kind == "file", entry
                        assert "\\" not in path, f"清单须用 / 分隔：{path}"
                        paths.append(path)
                    assert len(paths) == len(set(paths)), "清单有重复项"
                    return paths
    raise AssertionError("diagnostics.py 里找不到 _INSTALL_REQUIRED_ENTRIES")


def _ps1_paths() -> list[str]:
    """PS1 标记块内的 $RequiredFiles 数组，\\ 归一化为 /。"""
    text = PS1.read_text(encoding="utf-8-sig")
    begin = text.index("# REQUIRED-FILES-LIST-BEGIN")
    end = text.index("# REQUIRED-FILES-LIST-END", begin)
    block = text[begin:end]
    match = re.search(r"\$RequiredFiles\s*=\s*@\((.*?)\)", block, re.S)
    assert match, "PS1 标记块内找不到 $RequiredFiles 数组"
    paths = [p.replace("\\", "/") for p in re.findall(r'"([^"]+)"', match.group(1))]
    assert paths, "PS1 清单为空"
    return paths


def _nsi_check_paths() -> list[str]:
    """NSI 装后核对块内的 ${FileExists} 路径，\\ 归一化为 /。"""
    text = NSI.read_text(encoding="utf-8")
    begin = text.index("; REQUIRED-FILES-CHECK-BEGIN")
    end = text.index("; REQUIRED-FILES-CHECK-END", begin)
    block = text[begin:end]
    paths = [
        p.replace("\\", "/")
        for p in re.findall(
            r'(?:IfFileExists|\$\{FileExists\})\s+"\$INSTDIR\\([^"]+)"', block
        )
    ]
    assert paths, "NSI 核对块内找不到 IfFileExists 路径"
    return paths


def _nsi_oninit_probe_paths() -> list[str]:
    """NSI .onInit 对注册表旧值的探测路径（$R0\\...），\\ 归一化为 /。

    第二十五批 C 起探测在 JarvisAdoptIfValid 宏内（四登记源共用，
    .onInit 逐源调用），解析宏体 + .onInit 调用面。"""
    text = NSI.read_text(encoding="utf-8")
    start = text.index("Function .onInit")
    stop = text.index("FunctionEnd", start)
    block = text[start:stop]
    assert "JarvisAdoptIfValid" in block, ".onInit 未调用登记沿用宏"
    macro_start = text.index("!macro JarvisAdoptIfValid")
    macro_stop = text.index("!macroend", macro_start)
    block += text[macro_start:macro_stop]
    return [
        p.replace("\\", "/")
        for p in re.findall(
            r'(?:IfFileExists|\$\{FileExists\})\s+"\$R0\\([^"]+)"', block)
    ]


def test_canonical_list_matches_ps1():
    canonical = _canonical_paths()
    ps1 = _ps1_paths()
    assert sorted(ps1) == sorted(canonical), (
        f"PS1 清单与 diagnostics.py 不一致：\nPS1 独有：{sorted(set(ps1) - set(canonical))}\n"
        f"清单独有：{sorted(set(canonical) - set(ps1))}"
    )


def test_canonical_list_matches_nsi():
    canonical = _canonical_paths()
    nsi = _nsi_check_paths()
    assert sorted(nsi) == sorted(canonical), (
        f"NSI 清单与 diagnostics.py 不一致：\nNSI 独有：{sorted(set(nsi) - set(canonical))}\n"
        f"清单独有：{sorted(set(canonical) - set(nsi))}"
    )


def _stage_payload_paths() -> list[str]:
    """stage_payload.py 的 _INSTALL_REQUIRED_PATHS 字面量（打包时算哈希的清单）。"""
    tree = ast.parse(STAGE_PAYLOAD.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        # 注解赋值（_INSTALL_REQUIRED_PATHS: Tuple[...] = (...)）是 AnnAssign
        if isinstance(node, ast.AnnAssign):
            target = node.target
            if isinstance(target, ast.Name) and target.id == "_INSTALL_REQUIRED_PATHS":
                paths = ast.literal_eval(node.value)
                assert isinstance(paths, (tuple, list)), "打包清单不是元组/列表"
                assert paths, "打包清单为空"
                assert all(isinstance(p, str) for p in paths), paths
                assert all(p and "\\" not in p for p in paths), paths
                assert len(paths) == len(set(paths)), "打包清单有重复项"
                return list(paths)
    raise AssertionError("stage_payload.py 里找不到 _INSTALL_REQUIRED_PATHS")


def test_canonical_list_matches_stage_payload():
    canonical = _canonical_paths()
    staged = _stage_payload_paths()
    assert sorted(staged) == sorted(canonical), (
        f"stage_payload 清单与 diagnostics.py 不一致：\n"
        f"打包独有：{sorted(set(staged) - set(canonical))}\n"
        f"清单独有：{sorted(set(canonical) - set(staged))}"
    )


def test_nsi_oninit_probe_is_subset():
    canonical = set(_canonical_paths())
    probe = _nsi_oninit_probe_paths()
    assert set(probe) == ONINIT_PROBE, f".onInit 探测不符：{sorted(probe)}"
    # 除旧 console 兼容标志外，探测项须在必备清单内。
    assert set(probe) - {"console/index.html"} <= canonical, ".onInit 探测项超出清单"


def test_nsi_registry_guards():
    text = NSI.read_text(encoding="utf-8")
    # 指令行（行首 InstallDirRegKey）必须消失；注释里提及该词不算。
    assert not re.search(r"(?m)^InstallDirRegKey\b", text), "NSI 仍含 InstallDirRegKey 指令（盲目沿用旧值）"
    assert "Function .onVerifyInstDir" in text, "NSI 缺 .onVerifyInstDir"
    start = text.index("Function .onVerifyInstDir")
    stop = text.index("FunctionEnd", start)
    block = text[start:stop]
    assert "D:\\JarvisData" in block, ".onVerifyInstDir 未拦截 D:\\JarvisData"
    # AUDIT2 A2-04：拦截逻辑收进 JarvisGuardInstDir 宏（安装/卸载共用，
    # 另拦盘根/系统目录/用户目录根）；Abort 在宏展开的拒绝宏里。
    assert "JarvisGuardInstDir" in block, ".onVerifyInstDir 未调用目录护栏宏"
    macro_start = text.index("!macro JarvisGuardInstDir")
    macro = text[macro_start:text.index("!macroend", macro_start)]
    assert 'JarvisRejectDirUnder "D:\\JarvisData"' in macro, "护栏宏未拦截数据目录树"
    assert "Abort" in text[:macro_start], "拒绝宏拦截后未 Abort"


def test_ps1_missing_files_hint():
    text = PS1.read_text(encoding="utf-8-sig")
    assert "隔离" in text, "PS1 缺失报错未提示检查杀毒软件隔离区"
    assert "Test-RequiredFiles" in text, "PS1 缺 Test-RequiredFiles 自检函数"


# ---------------------------------------------------------------------------
# 第二十批 C：双引擎根传播到升级/安装生命周期面。
# 十九批 C 把 go-engine 二进制带进 payload/升级包/required17，但升级器
# 白名单、严格剪枝、Inno 安装器、生命周期 E2E 四面未同步——升级包会被
# 白名单整包拒绝，Inno 装后隔离缺件静默。以下探针钉住四面同口径。
# ---------------------------------------------------------------------------

ISS = ROOT / "installer" / "jarvis.iss"
LIFECYCLE = ROOT / "scripts" / "acceptance" / "install_lifecycle_e2e.ps1"
UPGRADE_MANAGER = ROOT / "src" / "upgrade" / "manager.py"
MAKE_RELEASE = ROOT / "packaging" / "make_release.py"

#: 双引擎随包根（组装门精确集，整根由构建产物决定、无用户数据）。
DUAL_ENGINE_ROOTS = {"sidecar", "go-engine", "runtime-node"}

#: manifest payload_paths 六项在安装树里的代表件（sidecar/ 以入口代表）。
DUAL_ENGINE_REQUIRED = {
    "sidecar/src/server.ts",
    "go-engine/bin/jarvis-go-engine.exe",
    "runtime-node/node.exe",
    "runtime-node/LICENSE",
    "packaging/dual-engine-manifest.json",
    "compliance/DUAL-ENGINE-SBOM.json",
}


def _ast_tuple(path: Path, name: str) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        for target in targets:
            if isinstance(target, ast.Name) and target.id == name:
                values = ast.literal_eval(node.value)
                assert isinstance(values, (tuple, list)), name
                assert values, name
                assert all(isinstance(v, str) for v in values), name
                return list(values)
    raise AssertionError(f"{path.name} 里找不到 {name}")


def test_upgrade_install_roots_cover_release_tree():
    """升级包每个根都必须在升级器白名单内，否则整包被拒绝。"""
    roots = set(_ast_tuple(UPGRADE_MANAGER, "INSTALL_ROOTS"))
    app_dirs = set(_ast_tuple(MAKE_RELEASE, "APP_TREE_DIRS"))
    assert app_dirs <= roots, (
        f"升级包根不在 INSTALL_ROOTS 白名单（整包会被拒绝）："
        f"{sorted(app_dirs - roots)}"
    )
    for rel in _ast_tuple(MAKE_RELEASE, "REQUIRED_RELEASE_FILES"):
        assert rel.split("/")[0] in roots, f"必备件 {rel} 的根不在白名单"


def test_upgrade_zip_with_go_engine_validates(tmp_path):
    """功能探针：带 go-engine 二进制的升级包必须通过白名单校验。"""
    import io
    import zipfile

    from src.upgrade.archive import validate_release_zip
    from src.upgrade.manager import INSTALL_ROOTS

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("go-engine/bin/jarvis-go-engine.exe", b"MZ")
        zf.writestr("sidecar/src/server.ts", b"// sidecar")
        zf.writestr("runtime-node/node.exe", b"MZ")
    buf.seek(0)
    with zipfile.ZipFile(buf) as zf:
        members = validate_release_zip(
            zf, install_roots=INSTALL_ROOTS, protected_prefixes=()
        )
    assert {rel for rel, _ in members} == {
        "go-engine/bin/jarvis-go-engine.exe",
        "sidecar/src/server.ts",
        "runtime-node/node.exe",
    }


def test_dual_engine_roots_strict_prune():
    """双引擎三根是精确集，升级后旧件必须严格清（同 console/ui2）。"""
    strict = set(_ast_tuple(UPGRADE_MANAGER, "_STRICT_PRUNE_ROOTS"))
    assert strict >= DUAL_ENGINE_ROOTS, (
        f"双引擎根未入严格剪枝，升级残留旧件："
        f"{sorted(DUAL_ENGINE_ROOTS - strict)}"
    )


def _iss_check_paths() -> list[str]:
    text = ISS.read_text(encoding="utf-8-sig")
    begin = text.index("; REQUIRED-FILES-CHECK-BEGIN")
    end = text.index("; REQUIRED-FILES-CHECK-END", begin)
    block = text[begin:end]
    # 标记块内只放数组字面量（消息文案在块外），逐个引号串即清单。
    paths = [p.replace("\\", "/") for p in re.findall(r"'([^']+)'", block)]
    assert paths, "ISS 核对块内找不到路径"
    return paths


def test_canonical_list_matches_iss():
    """Inno 真安装器装后核对必须与 required 清单逐项一致。"""
    canonical = _canonical_paths()
    iss = _iss_check_paths()
    assert sorted(iss) == sorted(canonical), (
        f"ISS 清单与 diagnostics.py 不一致：\nISS 独有："
        f"{sorted(set(iss) - set(canonical))}\n清单独有："
        f"{sorted(set(canonical) - set(iss))}"
    )
    text = ISS.read_text(encoding="utf-8-sig")
    assert "隔离" in text, "ISS 缺失报错未提示检查杀毒软件隔离区"


def test_iss_install_delete_clears_dual_engine_roots():
    """覆盖升级前整根清双引擎三根，旧 sidecar/二进制不残留混跑。"""
    text = ISS.read_text(encoding="utf-8-sig")
    # 锚行首节头:注释里提及 [UninstallDelete] 等节名时裸 index
    # 会命中注释(E2:ISS 319行注释先于348行真节头,三根实物在
    # 443行却判未清)。
    start = text.index("\n[InstallDelete]\n")
    stop = text.index("\n[Dirs]\n", start)
    block = text[start:stop]
    cleared = set(
        re.findall(
            r'Type:\s*filesandordirs;\s*Name:\s*"\{app\}\\([A-Za-z0-9_\-]+)"',
            block,
        )
    )
    assert cleared >= DUAL_ENGINE_ROOTS, (
        f"ISS [InstallDelete] 未清双引擎根："
        f"{sorted(DUAL_ENGINE_ROOTS - cleared)}"
    )


def test_lifecycle_e2e_checks_dual_engine_files():
    """生命周期 E2E L01 装后必须验双引擎六件（真安装面）。"""
    text = LIFECYCLE.read_text(encoding="utf-8-sig")
    begin = text.index("# DUAL-ENGINE-REQUIRED-BEGIN")
    end = text.index("# DUAL-ENGINE-REQUIRED-END", begin)
    block = text[begin:end]
    paths = {
        p.replace("\\", "/")
        for p in re.findall(r"'([A-Za-z0-9_.\-\\]+\\[A-Za-z0-9_.\-\\]+)'", block)
    }
    assert paths == DUAL_ENGINE_REQUIRED, (
        f"L01 双引擎核对集不符：独有 {sorted(paths - DUAL_ENGINE_REQUIRED)}"
        f"，缺 {sorted(DUAL_ENGINE_REQUIRED - paths)}"
    )


def test_nsi_clears_dual_engine_roots_before_extract():
    """NSIS 覆盖升级解压前整根清双引擎三根（同 ISS [InstallDelete]）。

    此前 NSI 只 File /r 覆盖：新版已删除的旧 TS 核心/旧 Go 二进制/
    runtime-node 多余件会残留与新版混跑，精确集在 NSI 面破功。
    清理是递归删，须先过目录护栏（静默 /D= 不走目录页校验）。
    """
    text = NSI.read_text(encoding="utf-8")
    section = text.index('Section "Jarvis 程序文件"')
    extract = text.index('File /r "../dist/Jarvis-${VERSION}/*.*"', section)
    block = text[section:extract]
    cleared = set(re.findall(r'RMDir /r "\$INSTDIR\\([A-Za-z0-9_\-]+)"', block))
    assert cleared >= DUAL_ENGINE_ROOTS, (
        f"NSI 解压前未清双引擎根：{sorted(DUAL_ENGINE_ROOTS - cleared)}"
    )
    guard = block.index("!insertmacro JarvisGuardInstDir")
    first_rmdir = block.index("RMDir /r")
    assert guard < first_rmdir, "NSI 递归清根前未过目录护栏"


def test_ps1_zip_overlay_clears_dual_engine_roots_before_copy():
    """zip 面 PS1 覆盖复制前整根清双引擎三根（同 ISS/NSI）。

    此前 Copy-Item -Recurse -Force 直接覆盖旧安装：旧 TS 核心/旧
    二进制/runtime-node 多余件残留。清理只在非 SkipCopy 复制面、
    且来源目录 != 程序目录时执行（同目录运行时清根即删来源）。
    """
    text = PS1.read_text(encoding="utf-8-sig")
    begin = text.index("# OVERLAY-CLEAR-BEGIN")
    end = text.index("# OVERLAY-CLEAR-END", begin)
    block = text[begin:end]
    roots = set(re.findall(r'"(sidecar|go-engine|runtime-node)"', block))
    assert roots == DUAL_ENGINE_ROOTS, f"PS1 清根集不符：{sorted(roots)}"
    assert "Remove-Item" in block and "-Recurse" in block
    copy_loop = text.index("Copy-Item -LiteralPath $item.FullName")
    assert begin < copy_loop, "PS1 清根不在复制之前"
    skip_branch = text.index("if ($SkipCopy) {")
    assert skip_branch < begin, "PS1 清根不在非 SkipCopy 分支内"
    assert "$SourceDir" in block and "$InstallDir" in block, (
        "PS1 清根缺来源/程序目录同目录护栏"
    )


def test_iss_uninstall_delete_clears_dual_engine_roots():
    """Inno 卸载整根删双引擎三根，运行期多余件不残留。

    卸载器只删安装清单内的文件：sidecar/runtime-node 里运行期
    产生的多余件（缓存/旧件）不在清单内，此前卸载后整根残留。
    程序目录无用户数据（数据在数据目录）。
    """
    text = ISS.read_text(encoding="utf-8-sig")
    start = text.index("\n[UninstallDelete]\n")
    stop = text.index("\n[", start + len("\n[UninstallDelete]\n"))
    block = text[start:stop]
    cleared = set(
        re.findall(
            r'Type:\s*filesandordirs;\s*Name:\s*"\{app\}\\([A-Za-z0-9_\-]+)"',
            block,
        )
    )
    assert cleared >= DUAL_ENGINE_ROOTS, (
        f"ISS [UninstallDelete] 未清双引擎根："
        f"{sorted(DUAL_ENGINE_ROOTS - cleared)}"
    )


def test_lifecycle_plants_stale_dual_engine_on_upgrade_and_uninstall():
    """L07 覆盖升级与 L11 卸载都种双引擎旧件并核对已清（真机面）。

    此前 L07 只种旧前端资产/旧配置、L11 只核 python/入口残留：
    ISS 清根/卸载删根在真安装面无证据，回归了 E2E 仍报 PASS。
    """
    text = LIFECYCLE.read_text(encoding="utf-8-sig")
    stale = {
        "sidecar/src/lifecycle-stale.ts",
        "go-engine/bin/lifecycle-stale.exe",
        "runtime-node/lifecycle-stale.dll",
    }
    for label, start_marker, stop_marker in (
        ("L07", "# L07 覆盖升级", "# L08 端口占用"),
        ("L11", "# L11 卸载", "# L12 卸载重装"),
    ):
        start = text.index(start_marker)
        stop = text.index(stop_marker, start)
        block = text[start:stop]
        paths = {
            p.replace("\\", "/")
            for p in re.findall(r"'([A-Za-z0-9_.\-\\]+lifecycle-stale[A-Za-z0-9_.\-\\]*)'", block)
        }
        assert paths == stale, (
            f"{label} 双引擎旧件集不符：独有 {sorted(paths - stale)}"
            f"，缺 {sorted(stale - paths)}"
        )
    # 种件必须在动作之前（种在卸载之后再核对恒 FAIL，真机假红）
    l07 = text[text.index("# L07 覆盖升级"):text.index("# L08 端口占用")]
    assert l07.index("lifecycle-stale") < l07.index(
        "$upgrade = Invoke-Installer"), "L07 种件不在覆盖升级之前"
    l11 = text[text.index("# L11 卸载"):text.index("# L12 卸载重装")]
    assert l11.index("lifecycle-stale") < l11.index(
        "$uninstall = Invoke-Uninstall"), "L11 种件不在卸载之前"


def test_rollback_strict_roots_wired_and_ci_triggered():
    """回滚精确集面接线（第二十二批 C）：manager 传 strict 根、CI 触发。

    restore_code 的 strict_roots 只有 manager 真传才生效；此前
    backups.py 不在双引擎契约工作流触发路径内，改回滚剪枝可
    静默合入不跑契约门。功能探针在 test_upgrade_disaster_
    recovery / test_upgrade_integrity_guard。
    """
    manager = UPGRADE_MANAGER.read_text(encoding="utf-8")
    assert "strict_roots=_STRICT_PRUNE_ROOTS" in manager, (
        "manager 回滚未传 strict_roots，双引擎根回滚残留"
    )
    workflow = (
        ROOT / ".github" / "workflows" / "dual-engine-contract.yml"
    ).read_text(encoding="utf-8")
    # push 与 pull_request 两面触发路径都要含 backups.py
    assert workflow.count('"src/upgrade/backups.py"') == 2, (
        "契约工作流触发路径缺 src/upgrade/backups.py（须 push/PR 双面）"
    )


def test_nsi_and_ps1_stop_running_jarvis_before_clearing_dual_roots():
    """覆盖升级/卸载先停服再清双引擎根（第二十三批 C）。

    ISS 有 CloseApplications + 卸载 stop；NSI 此前直接 RMDir /r 三根
    再 File /r 解压、卸载直接 RMDir /r 整树，PS1 zip 覆盖直接
    Remove-Item 三根——Jarvis 运行时 node.exe/go 二进制被锁，清根
    静默失败/复制撞锁，新旧混跑或半装。两面都须在清根前用已装
    runtime 调 src.desktop stop（幂等、无旧装跳过），停不干净
    fail-closed 中止，不带锁硬清。
    """
    nsi = NSI.read_text(encoding="utf-8")
    section = nsi[nsi.index('Section "Jarvis 程序文件"'):]
    section = section[:section.index("SectionEnd")]
    assert "src.desktop stop" in section, "NSI 覆盖升级未先停服"
    assert section.index("src.desktop stop") < section.index("RMDir /r"), (
        "NSI 停服不在清双引擎根之前")
    macro = nsi[nsi.index("!macro JarvisStopRunning"):]
    macro = macro[:macro.index("!macroend")]
    assert '${FileExists} "$INSTDIR\\runtime\\python.exe"' in macro, (
        "NSI 停服未守卫旧 runtime 在位（首装会误报）")
    uninstall = nsi[nsi.index('Section "Uninstall"'):]
    assert "src.desktop stop" in uninstall, "NSI 卸载未先停服"
    assert uninstall.index("src.desktop stop") < uninstall.index(
        'RMDir /r "$INSTDIR"'), "NSI 卸载停服不在删整树之前"

    ps1 = PS1.read_text(encoding="utf-8-sig")
    assert "src.desktop stop" in ps1, "PS1 覆盖复制未先停服"
    stop_at = ps1.index("src.desktop stop")
    assert stop_at < ps1.index("# OVERLAY-CLEAR-BEGIN"), (
        "PS1 停服不在清双引擎根之前")
    # SkipCopy 面文件已由 NSIS 解压（NSI 已停服），PS1 不得再停
    assert ps1.index("if ($SkipCopy)") < stop_at, (
        "PS1 停服不在非 SkipCopy 复制面内")
    workflow = (
        ROOT / ".github" / "workflows" / "dual-engine-contract.yml"
    ).read_text(encoding="utf-8")
    assert workflow.count('"src/desktop/stop.py"') == 2, (
        "契约工作流触发路径缺 src/desktop/stop.py（须 push/PR 双面）")
    assert "tests/test_desktop_stop_dual_engine.py" in workflow, (
        "契约工作流 pytest 清单缺 stop 双引擎测")


def test_iss_prepare_to_install_stops_running_jarvis_before_installdelete():
    """ISS 覆盖升级 PrepareToInstall 先停服（第二十三批 C）。

    CloseApplications 只对将被替换的文件走 Restart Manager，
    [InstallDelete] 整根清 sidecar/go-engine/runtime-node 时孤儿
    node.exe/go 二进制锁根不在其保证内。此前 ISS 只在卸载面调
    src.desktop stop，升级面不清停。PrepareToInstall 在写盘前
    调用（交互/静默都走），停不干净返回错误串中止、零改动。
    """
    iss = ISS.read_text(encoding="utf-8")
    start = iss.index("function PrepareToInstall")
    block = iss[start:iss.index("procedure CurPageChanged", start)]
    assert "src.desktop stop" in block, "ISS PrepareToInstall 未先停服"
    assert "runtime\\python.exe" in block, "ISS 停服未用已装 runtime"
    assert "FileExists" in block, "ISS 停服未守卫旧 runtime 在位（首装误报）"
