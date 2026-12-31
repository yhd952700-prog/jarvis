"""打包工具链钉死表（packaging/toolchain.py）的单元测试。

只测钉死逻辑本身（版本解析/匹配/显性失败），不依赖本机是否装了全部工具：
凡是读本机状态的检查都用 monkeypatch 替掉 ``_run`` / ``_which``。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load_toolchain():
    spec = importlib.util.spec_from_file_location(
        "repro_toolchain", REPO / "packaging" / "toolchain.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["repro_toolchain"] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def toolchain():
    return _load_toolchain()


def test_pinned_table_complete(toolchain):
    names = [spec.name for spec in toolchain.TOOLCHAIN]
    assert len(names) == len(set(names)), "钉死表有重名工具"
    for spec in toolchain.TOOLCHAIN:
        assert spec.required and spec.acquire and spec.check, spec.name
        assert spec.platforms, spec.name
        assert spec.name in toolchain._CHECKS, f"{spec.name} 没有自检函数"
    assert toolchain.NOT_USED, "明确不用的工具清单不得为空"


def test_makensis_version_matching(toolchain, monkeypatch):
    monkeypatch.setattr(toolchain, "_which", lambda name: "/usr/bin/makensis")
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "v3.09-4")
    assert toolchain.check_makensis()[0] == "ok"
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "v3.10")
    assert toolchain.check_makensis()[0] == "mismatch"
    monkeypatch.setattr(toolchain, "_which", lambda name: None)
    assert toolchain.check_makensis()[0] == "missing"


def test_uv_exact_pin(toolchain, monkeypatch):
    monkeypatch.setattr(toolchain, "_which", lambda name: "/home/x/.local/bin/uv")
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "uv 0.13.13 (x86_64-unknown-linux-gnu)")
    assert toolchain.check_uv() == ("ok", "0.13.13")
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "uv 0.14.0 (x86_64-unknown-linux-gnu)")
    assert toolchain.check_uv()[0] == "mismatch"


def test_osslsigncode_and_openssl_pins(toolchain, monkeypatch):
    monkeypatch.setattr(toolchain, "_which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "osslsigncode 2.8, using:\n\tOpenSSL 3.0.13")
    assert toolchain.check_osslsigncode()[0] == "ok"
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "OpenSSL 3.0.13 30 Jan 2024")
    assert toolchain.check_openssl() == ("ok", "3.0.13")


def test_require_raises_on_failure(toolchain, monkeypatch):
    monkeypatch.setattr(toolchain, "_which", lambda name: "/usr/bin/x")
    monkeypatch.setattr(toolchain, "_run", lambda cmd: "uv 9.9.9")
    report = toolchain.check_all("linux")
    assert not report.ok
    assert any(item.name == "uv" for item in report.failures)
    with pytest.raises(SystemExit, match="工具链自检未通过"):
        toolchain.require("linux")


def test_python_check_runs_on_this_interpreter(toolchain):
    status, found = toolchain.check_python()
    assert status == "ok", f"本解释器须满足 >=3.12,<3.13，实测 {found}"
    assert found.startswith("3.12.")


def test_windows_only_tools_not_failures_on_linux(toolchain):
    report = toolchain.check_all("linux")
    for item in report.items:
        if item.name in ("powershell", "iscc"):
            assert item.status in ("windows-only", "not-applicable")
    assert not any(
        item.status in ("missing", "mismatch")
        for item in report.items
        if item.name in ("powershell", "iscc")
    )
