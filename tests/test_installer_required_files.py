"""安装器必备文件清单四处一致性测试。

单一来源：``src/desktop/diagnostics.py`` 的 ``_INSTALL_REQUIRED_ENTRIES``。
另三处必须与它逐项一致：
  * ``Install-Jarvis.ps1`` 的 ``$RequiredFiles`` 数组；
  * ``installer/jarvis-setup.nsi`` 解压后核对块（REQUIRED-FILES-CHECK 标记内）
    的 ``IfFileExists "$INSTDIR\\..."`` 路径；
  * ``packaging/stage_payload.py`` 的 ``_INSTALL_REQUIRED_PATHS``（打包时对
    这 16 项逐项算 SHA256 写进随包的 ``install-manifest.json``）。

另钉住两处防护：
  * NSI ``.onInit`` 的注册表旧路径探测只用三件（src/__init__.py、
    runtime/pythonw.exe、console/index.html），且是清单的子集；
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

#: .onInit 注册表旧路径探测的三件（任务书指定）。
ONINIT_PROBE = {
    "src/__init__.py",
    "runtime/pythonw.exe",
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
    """NSI 装后核对块内的 IfFileExists 路径，\\ 归一化为 /。"""
    text = NSI.read_text(encoding="utf-8")
    begin = text.index("; REQUIRED-FILES-CHECK-BEGIN")
    end = text.index("; REQUIRED-FILES-CHECK-END", begin)
    block = text[begin:end]
    paths = [
        p.replace("\\", "/")
        for p in re.findall(r'IfFileExists\s+"\$INSTDIR\\([^"]+)"', block)
    ]
    assert paths, "NSI 核对块内找不到 IfFileExists 路径"
    return paths


def _nsi_oninit_probe_paths() -> list[str]:
    """NSI .onInit 内对注册表旧值的探测路径（$R0\\...），\\ 归一化为 /。"""
    text = NSI.read_text(encoding="utf-8")
    start = text.index("Function .onInit")
    stop = text.index("FunctionEnd", start)
    block = text[start:stop]
    return [
        p.replace("\\", "/")
        for p in re.findall(r'IfFileExists\s+"\$R0\\([^"]+)"', block)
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
    assert set(probe) == ONINIT_PROBE, f".onInit 探测三件不符：{sorted(probe)}"
    assert set(probe) <= canonical, ".onInit 探测项超出清单"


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
