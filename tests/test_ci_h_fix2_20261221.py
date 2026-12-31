"""H片D 两项真修回归（First-Run 50895201617 / Deployed 50895190387）。

① First-Run [7] 重启：旧端口未释放，网关自动顺延 53133->53134 并在
日志打印实际端口，脚本仍轮询旧 base 60s 超时。脚本须解析实际端口
再轮询，重启前确认旧进程退出且旧端点不再应答；不靠加长超时。
② Deployed 24/25：判定仍期望 prebuilt Jarvis bot，页面实为单人空
状态（尚未连接模型…创建第一位员工）。判定跟单人空状态契约。
"""
from __future__ import annotations

import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_first_run_parses_gateway_actual_port_from_log():
    mod = _load("first_run_hfix2", "scripts/verify_first_run_e2e.py")
    log = (
        "[port] 端口 53133 被占用，已自动改用 53134。"
        "（控制台地址 http://127.0.0.1:53134/）\n"
        "贾维斯网关启动： http://127.0.0.1:53134  (log_level=warning)\n"
    )
    assert mod._parse_actual_port(log, 53133) == 53134
    assert mod._parse_actual_port(
        "贾维斯网关启动： http://127.0.0.1:53133  (log_level=warning)\n",
        53133) == 53133
    assert mod._parse_actual_port("", 53133) == 53133


def test_first_run_start_polls_actual_port_not_requested(monkeypatch, tmp_path):
    mod = _load("first_run_hfix2b", "scripts/verify_first_run_e2e.py")
    log_path = tmp_path / "gateway-restart.log"
    log_path.write_text(
        "[port] 端口 53133 被占用，已自动改用 53134。"
        "（控制台地址 http://127.0.0.1:53134/）\n", encoding="utf-8")

    class _Proc:
        returncode = None

        def poll(self):
            return None

    monkeypatch.setattr(mod.subprocess, "Popen", lambda *a, **kw: _Proc())
    polled = []

    def fake_request(base, path, **kw):
        polled.append(base)
        return 200, {}

    monkeypatch.setattr(mod, "_request", fake_request)
    gw = mod.Gateway({}, log_path)
    checks = mod.Checks()
    base = gw.start("http://127.0.0.1:53133", checks)
    assert base == "http://127.0.0.1:53134"
    assert polled and polled[0].endswith(":53134"), polled
    assert not checks.failures


def test_first_run_stop_confirms_old_endpoint_down(monkeypatch, tmp_path):
    mod = _load("first_run_hfix2c", "scripts/verify_first_run_e2e.py")

    class _Proc:
        returncode = 0

        def poll(self):
            return 0

    gw = mod.Gateway({}, tmp_path / "g.log")
    gw._proc = _Proc()
    calls = []

    def fake_request(base, path, **kw):
        calls.append(base)
        raise ConnectionError("refused")

    monkeypatch.setattr(mod, "_request", fake_request)
    gw.stop("http://127.0.0.1:53133")
    assert calls == ["http://127.0.0.1:53133"]


def test_deployed_no_prebuilt_bot_expectation():
    src = _read("scripts/verify_deployed_product_closure.py")
    assert "prebuilt Jarvis bot workbench is open" not in src
    assert "创建第一位员工" in src
    assert "single-user empty state" in src


class _FakeBrowser:
    kind = "fake"
    source = "fake"
    BODY = "尚未连接模型，去菜单「连接模型」添加\n全部空间\n＋ 创建第一位员工\n创建员工"

    def __init__(self, binary=None):
        self._body = self.BODY

    def get(self, url):
        pass

    def text(self):
        return self._body

    def dom_text(self, selector):
        # drive_console polls #attachChipsDesk textContent; the
        # fake's uploaded-artifact line lives in the same body.
        return self._body

    def wait_for_text(self, needle, timeout=30.0):
        return needle in self._body

    def screenshot(self, path):
        pass

    def set_file_input(self, selector, path, timeout=20.0):
        self._body += "\n附件已上传 " + path.rsplit("/", 1)[-1]

    def quit(self):
        pass


def test_deployed_drive_console_passes_empty_state(monkeypatch, tmp_path):
    mod = _load("closure_hfix2", "scripts/verify_deployed_product_closure.py")
    monkeypatch.setattr(mod, "Browser", _FakeBrowser)
    rep = mod.Report()
    mod.drive_console(rep, "pw", "content", tmp_path)
    rows = {name: status for name, status, _ in rep.rows}
    empty_rows = [n for n in rows if "empty state" in n]
    assert empty_rows, rows
    assert all(rows[n] == "PASS" for n in empty_rows), rows
    assert not rep.failed, rep.rows


def test_deployed_drive_console_fails_without_create_entry(monkeypatch, tmp_path):
    mod = _load("closure_hfix2b", "scripts/verify_deployed_product_closure.py")

    class _NoEntry(_FakeBrowser):
        BODY = "尚未连接模型，去菜单「连接模型」添加\n全部空间\n创建员工"

    monkeypatch.setattr(mod, "Browser", _NoEntry)
    rep = mod.Report()
    mod.drive_console(rep, "pw", "content", tmp_path)
    rows = {name: status for name, status, _ in rep.rows}
    empty_rows = [n for n in rows if "empty state" in n]
    assert empty_rows and all(rows[n] == "FAIL" for n in empty_rows), rows
