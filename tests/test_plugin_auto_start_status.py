"""插件后台 auto_start 状态暴露（batch s）：真值计数 + /v1/startup 契约。

旧状态源 ``plugin_auto_start_status()`` 无任何消费者，且计数误报：
activate_plugin 加载失败不抛错（返回 FAILED info），旧代码无条件
activated+=1。本文件钉住：

1. 计数按 ACTIVE 真值，失败原因进 failures，pending 为派生计数；
2. 流程本身异常 → status="failed"（不许卡 running）；auto_start 关闭
   → status="disabled"（与 idle 可分）；
3. 不兼容插件激活返回 FAILED + 真实原因（旧代码 PluginStatus.ERROR
   不存在，AttributeError 掩盖原因）；
4. ``GET /v1/startup`` 加法暴露 ``plugins`` 字段且脱敏；桌面启动门
   同源显示。
"""

from __future__ import annotations

import copy
import threading

import pytest
from fastapi.testclient import TestClient

import src.kernels.plugin as plugin_mod
from src.gateway.main import get_app


@pytest.fixture(autouse=True)
def _restore_auto_start_state():
    # shard23 (CI 53317482584): a previous test's real auto-start
    # thread (TestClient lifespan, shutdown join timed out) still
    # owned the singleton when the next test scheduled its fake
    # generation, so that generation never started and the failure
    # read as a bare started.wait timeout. Establish the isolation
    # precondition explicitly: inherited generation stopped and
    # truly exited before each test, with an attributable failure
    # if it is genuinely hung. The tests' own waits are unchanged.
    inherited = plugin_mod._auto_start_thread
    if inherited is not None and inherited.is_alive():
        plugin_mod.stop_plugin_auto_start(timeout=30.0)
        assert not inherited.is_alive(), (
            "inherited plugin-auto-start thread still alive 30s "
            "after stop; it leaks into this test's generation")
    with plugin_mod._auto_start_lock:
        saved = copy.deepcopy(plugin_mod._auto_start_state)
    yield
    with plugin_mod._auto_start_lock:
        plugin_mod._auto_start_state.clear()
        plugin_mod._auto_start_state.update(saved)


class _Info:
    def __init__(self, plugin_id, status=None, error=None):
        self.plugin_id = plugin_id
        self.kernel_type = "plugin"
        self.status = status or plugin_mod.PluginStatus.REGISTERED
        self.error = error


def test_mixed_activation_counts_by_truth_and_records_failures():
    infos = [_Info("ok-1"), _Info("bad-load"), _Info("bad-raise")]

    class FakeRegistry:
        def list_plugins(self):
            return list(infos)

        def activate_plugin(self, plugin_id):
            if plugin_id == "ok-1":
                return _Info(plugin_id, plugin_mod.PluginStatus.ACTIVE)
            if plugin_id == "bad-load":
                # 真实 load_plugin 失败形态：不抛错，FAILED + error。
                return _Info(
                    plugin_id,
                    plugin_mod.PluginStatus.FAILED,
                    error="无法导入插件模块 x：boom",
                )
            raise RuntimeError("activate exploded")

    plugin_mod._activate_disk_plugins(FakeRegistry())
    status = plugin_mod.plugin_auto_start_status()

    assert status["status"] == "done"
    assert status["total"] == 3
    assert status["activated"] == 1
    assert status["failed"] == 2
    assert status["pending"] == 0
    failures = {item["plugin_id"]: item["error"] for item in status["failures"]}
    assert "boom" in failures["bad-load"]
    assert "activate exploded" in failures["bad-raise"]
    assert status["started_at"] and status["finished_at"]

    # 快照是副本：改它不污染内部状态。
    status["failures"].append({"plugin_id": "x", "error": "y"})
    assert len(plugin_mod.plugin_auto_start_status()["failures"]) == 2


def test_pending_count_while_running():
    started = threading.Event()
    release = threading.Event()
    infos = [_Info("a"), _Info("b")]

    class FakeRegistry:
        def list_plugins(self):
            return list(infos)

        def activate_plugin(self, plugin_id):
            if plugin_id == "a":
                started.set()
                release.wait(timeout=10)
            return _Info(plugin_id, plugin_mod.PluginStatus.ACTIVE)

    thread = threading.Thread(
        target=plugin_mod._activate_disk_plugins,
        args=(FakeRegistry(),),
        daemon=True,
    )
    thread.start()
    assert started.wait(timeout=5)
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "running"
    assert status["total"] == 2 and status["pending"] == 2
    release.set()
    thread.join(timeout=5)
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "done"
    assert status["activated"] == 2 and status["pending"] == 0


def test_flow_exception_marks_failed_not_stuck_running():
    class BrokenRegistry:
        def list_plugins(self):
            raise RuntimeError("registry unreadable")

    plugin_mod._activate_disk_plugins(BrokenRegistry())
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "failed"
    assert status["failures"][0]["plugin_id"] is None
    assert "registry unreadable" in status["failures"][0]["error"]
    assert status["finished_at"]


def test_auto_start_disabled_is_visible(monkeypatch, tmp_path):
    registry = plugin_mod.PluginRegistry(
        registry_path=str(tmp_path / "plugins"))
    monkeypatch.setattr(plugin_mod, "get_plugin_registry", lambda: registry)
    monkeypatch.setattr(
        plugin_mod, "discover_disk_plugins",
        lambda reg: {"discovered": 0, "skipped": 0, "failed": {},
                     "plugin_ids": [], "roots": []},
    )
    monkeypatch.setattr(
        plugin_mod, "_read_plugins_config", lambda: {"auto_start": False})

    plugin_mod.register_builtin_plugins(auto_start_background=True)
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "disabled"
    assert status["total"] == 0 and status["pending"] == 0


def test_disabled_supersedes_inflight_activation(monkeypatch, tmp_path):
    """在途后台激活不得挡住/覆盖 disabled（代次取代）。

    2026-12-18 全量回归 flaky：同批前置用例起的真后台激活仍在
    running，disabled 分支旧守卫（pending/running 不覆盖）让
    disabled 不可见；旧线程完成后的 done 同样不得覆盖。
    """
    started = threading.Event()
    release = threading.Event()
    infos = [_Info("a"), _Info("b")]

    class BlockingRegistry:
        def list_plugins(self):
            return list(infos)

        def activate_plugin(self, plugin_id):
            started.set()
            release.wait(timeout=10)
            return _Info(plugin_id, plugin_mod.PluginStatus.ACTIVE)

    thread = threading.Thread(
        target=plugin_mod._activate_disk_plugins,
        args=(BlockingRegistry(),),
        daemon=True,
    )
    thread.start()
    assert started.wait(timeout=5)
    assert plugin_mod.plugin_auto_start_status()["status"] == "running"

    registry = plugin_mod.PluginRegistry(
        registry_path=str(tmp_path / "plugins"))
    monkeypatch.setattr(plugin_mod, "get_plugin_registry", lambda: registry)
    monkeypatch.setattr(
        plugin_mod, "discover_disk_plugins",
        lambda reg: {"discovered": 0, "skipped": 0, "failed": {},
                     "plugin_ids": [], "roots": []},
    )
    monkeypatch.setattr(
        plugin_mod, "_read_plugins_config", lambda: {"auto_start": False})

    plugin_mod.register_builtin_plugins(auto_start_background=True)
    assert plugin_mod.plugin_auto_start_status()["status"] == "disabled"

    release.set()
    thread.join(timeout=5)
    assert not thread.is_alive()
    # 过期线程完成不得把状态改回 running/done。
    assert plugin_mod.plugin_auto_start_status()["status"] == "disabled"


def test_stop_plugin_auto_start_stops_thread_at_next_boundary(
        monkeypatch):
    """网关关停停插件后台激活：当前插件完即停手，线程真退出。

    CI shard3 实测根因：endpoint 用例关停后 plugin-auto-start
    线程继续 activate_plugin，policy 裁定首触 identity 单例，
    在下一用例（kernel snapshot）内按其 tmp 环境重建，干净
    状态断言被打红。stop 必须代次取代 + join 到线程退出，
    且状态如实报 stopped（pending 留真值，不假装 done）。
    """
    started = threading.Event()
    release = threading.Event()
    activated = []
    infos = [_Info("a"), _Info("b")]

    class FakeRegistry:
        _plugins = {}

        def get_plugin(self, plugin_id):
            return None

        def list_plugins(self):
            return list(infos)

        def activate_plugin(self, plugin_id):
            activated.append(plugin_id)
            if plugin_id == "a":
                started.set()
                release.wait(timeout=10)
            return _Info(plugin_id, plugin_mod.PluginStatus.ACTIVE)

    monkeypatch.setattr(
        plugin_mod, "get_plugin_registry", lambda: FakeRegistry())
    monkeypatch.setattr(
        plugin_mod, "discover_disk_plugins",
        lambda reg: {"discovered": 0, "skipped": 0, "failed": {},
                     "plugin_ids": [], "roots": []},
    )
    monkeypatch.setattr(
        plugin_mod, "_read_plugins_config", lambda: {"auto_start": True})

    plugin_mod.register_builtin_plugins(auto_start_background=True)
    assert started.wait(timeout=5), (
        "fake generation never entered activate_plugin; status="
        f"{plugin_mod.plugin_auto_start_status()}")
    assert plugin_mod.plugin_auto_start_status()["status"] == "running"

    stop_result = []
    stopper = threading.Thread(
        target=lambda: stop_result.append(
            plugin_mod.stop_plugin_auto_start(timeout=5.0)),
        daemon=True,
    )
    stopper.start()
    release.set()
    stopper.join(timeout=10)

    assert stop_result == [True]
    # 第二个插件永不激活；线程已退出，关停后无首触单例的残留线程。
    assert activated == ["a"]
    assert not plugin_mod._auto_start_thread.is_alive()
    status = plugin_mod.plugin_auto_start_status()
    assert status["status"] == "stopped"
    # 过期线程不写计数（防污染下一轮调度）：两项都留在 pending，
    # stopped 状态本身说明未跑完，不假装 done。
    assert status["pending"] == 2
    assert status["finished_at"]


def test_incompatible_plugin_fails_with_real_reason(tmp_path):
    registry = plugin_mod.PluginRegistry(
        registry_path=str(tmp_path / "plugins"))
    registry.register_plugin(
        name="future-plugin",
        version="1.0.0",
        kernel_type="plugin",
        capabilities=[],
        scope="L1",
        compatibility={"min_kernel_version": "9999.0.0"},
        plugin_id="future-plugin",
        module_path="src.plugins.builtin.example_capability_plugin",
    )
    info = registry.activate_plugin("future-plugin")
    assert info is not None
    assert info.status == plugin_mod.PluginStatus.FAILED
    assert "需要内核版本" in (info.error or "")


def test_discover_config_root_has_no_nameerror_failure(monkeypatch, tmp_path):
    """配置根（src/plugins）发现曾因 repo_root 未定义全记 NameError 失败。"""
    from pathlib import Path

    registry = plugin_mod.PluginRegistry(
        registry_path=str(tmp_path / "plugins"))
    src_plugins = Path(plugin_mod.__file__).resolve().parents[2] / "plugins"
    monkeypatch.setattr(
        plugin_mod, "_disk_plugin_roots", lambda: [src_plugins])
    result = plugin_mod.discover_disk_plugins(registry)
    assert "repo_root" not in str(result["failed"])
    assert result["failed"] == {}


def test_startup_endpoint_exposes_plugins_additively():
    with TestClient(get_app()) as client:
        response = client.get("/v1/startup")
    assert response.status_code == 200
    body = response.json()
    # 旧契约字段一个不少（只增不破）。
    assert {"state", "core_ready", "elapsed_ms", "started_at_unix",
            "stages", "background", "degraded", "startup_check"} <= set(body)
    plugins = body["plugins"]
    assert plugins["status"] in (
        "idle", "disabled", "pending", "running", "done", "failed",
        "stopped", "unknown",
    )
    assert plugins["total"] >= plugins["activated"] + plugins["failed"]
    assert plugins["pending"] == max(
        0, plugins["total"] - plugins["activated"] - plugins["failed"])
    assert isinstance(plugins["failures"], list)
    # 插件有失败时不许报全就绪。
    if plugins["failed"] > 0 or plugins["status"] in ("failed", "unknown"):
        assert body["state"] == "degraded"
        assert body["core_ready"] is True


def test_startup_sanitize_redacts_plugin_failure_secrets():
    from src.gateway.startup import _sanitize

    dirty = {
        "status": "done",
        "failures": [{
            "plugin_id": "p1",
            "error": "load /home/someuser/secret/plugin.py "
                     "key=sk-1234567890abcdefghij failed",
        }],
    }
    clean = _sanitize(dirty)
    text = clean["failures"][0]["error"]
    assert "someuser" not in text
    assert "sk-1234567890abcdefghij" not in text
    assert "p1" == clean["failures"][0]["plugin_id"]


def test_desktop_gate_describes_plugin_state():
    from src.desktop.startup import _build_result, describe_startup

    running = describe_startup({
        "state": "ready", "elapsed": 1.2,
        "plugins": {"status": "running", "total": 60,
                    "activated": 12, "failed": 0, "failures": []},
    })
    assert "插件后台激活中（12/60）" in running

    degraded = describe_startup({
        "state": "degraded", "elapsed": 1.2, "errors": [],
        "plugins": {
            "status": "done", "total": 60, "activated": 59, "failed": 1,
            "failures": [{"plugin_id": "p1", "error": "导入失败"}],
        },
    })
    assert "插件激活失败 1/60" in degraded
    assert "p1" in degraded and "导入失败" in degraded

    result = _build_result(
        {"body": {"plugins": {"status": "done", "total": 1},
                  "background": {}, "stages": []},
         "reachable": True, "legacy": False},
        state="ready", elapsed=0.5, polls=1, timeout=60.0,
        log_dir=None,
    )
    assert result["plugins"] == {"status": "done", "total": 1}


# ---------------------------------------------------------------------------
# batch t：discover 失败明细（插件名/阶段/脱敏原因）进 startup
# ---------------------------------------------------------------------------

_FAKE_SECRET = "sk-testsecretvalue123456"


def _write_discover_fixture(root):
    """tmp 配置根：一个好插件 + 导入失败 + 坏 manifest，各一。"""
    good = root / "goodone"
    good.mkdir(parents=True)
    (good / "goodone_plugin.py").write_text(
        "from src.plugins.base import Plugin, PluginMetadata\n"
        "\n"
        "class GoodOnePlugin(Plugin):\n"
        "    def __init__(self, metadata=None):\n"
        "        super().__init__(metadata or PluginMetadata(\n"
        "            name='goodone', version='1.0.0'))\n"
        "    async def initialize(self): pass\n"
        "    async def start(self): pass\n"
        "    async def stop(self): pass\n"
        "    async def reload(self): pass\n"
        "    async def execute(self, context): return {}\n",
        encoding="utf-8",
    )
    bad_import = root / "badimport"
    bad_import.mkdir(parents=True)
    (bad_import / "badimport_plugin.py").write_text(
        "raise RuntimeError(\n"
        f"    'import boom at {root}/badimport/badimport_plugin.py "
        f"api_key={_FAKE_SECRET}'\n"
        "    '\\nTraceback (most recent call last): fake stack line')\n",
        encoding="utf-8",
    )
    bad_manifest = root / "badmanifest"
    bad_manifest.mkdir(parents=True)
    (bad_manifest / "badmanifest_plugin.py").write_text(
        "from src.plugins.base import Plugin, PluginMetadata\n"
        "\n"
        "class BadManifestPlugin(Plugin):\n"
        "    def __init__(self, metadata=None):\n"
        "        super().__init__(metadata or PluginMetadata(\n"
        "            name='badmanifest', version='1.0.0'))\n"
        "    @property\n"
        "    def metadata(self):\n"
        "        raise ValueError(\n"
        f"            'bad manifest at {root}/badmanifest/manifest.json "
        f"api_key={_FAKE_SECRET}'\n"
        "            '\\nTraceback (most recent call last): fake stack')\n"
        "    @metadata.setter\n"
        "    def metadata(self, value):\n"
        "        self._metadata = value\n"
        "    async def initialize(self): pass\n"
        "    async def start(self): pass\n"
        "    async def stop(self): pass\n"
        "    async def reload(self): pass\n"
        "    async def execute(self, context): return {}\n",
        encoding="utf-8",
    )
    return root


def _run_discover_fixture(monkeypatch, tmp_path):
    root = _write_discover_fixture(tmp_path / "disk-plugins")
    registry = plugin_mod.PluginRegistry(
        registry_path=str(tmp_path / "registry"))
    monkeypatch.setattr(plugin_mod, "_disk_plugin_roots", lambda: [root])
    result = plugin_mod.discover_disk_plugins(registry)
    return root, registry, result


def test_discover_failures_recorded_with_stage_and_sanitized(
        monkeypatch, tmp_path):
    root, registry, result = _run_discover_fixture(monkeypatch, tmp_path)

    # 成功路径不变：好插件照常发现，两个坏插件不中断发现。
    assert result["discovered"] == 1
    assert result["plugin_ids"] == ["goodone"]
    assert set(result["failed"]) == {
        "badimport/badimport_plugin.py",
        "badmanifest/badmanifest_plugin.py",
    }

    status = plugin_mod.plugin_auto_start_status()
    discover = status["discover"]
    assert discover["discovered"] == 1
    assert discover["failed"] == 2
    by_plugin = {item["plugin"]: item for item in discover["failures"]}
    assert by_plugin["badimport"]["stage"] == "import"
    assert by_plugin["badmanifest"]["stage"] == "manifest"
    for item in discover["failures"]:
        error = item["error"]
        # 脱敏：无本机路径、无密钥、无堆栈原文（只剩类型+首行）。
        assert str(root) not in error
        assert str(tmp_path) not in error
        assert _FAKE_SECRET not in error
        assert "Traceback" not in error
        assert "fake stack" not in error
        assert "\n" not in error
    assert "RuntimeError" in by_plugin["badimport"]["error"]
    assert "ValueError" in by_plugin["badmanifest"]["error"]

    # 返回值 failures 与状态同源；快照是副本，改它不污染内部状态。
    assert result["failures"] == discover["failures"]
    discover["failures"].append({"plugin": "x", "stage": "import",
                                  "error": "y"})
    assert plugin_mod.plugin_auto_start_status()["discover"]["failed"] == 2

    # 幂等早退不覆盖已记录明细。
    again = plugin_mod.discover_disk_plugins(registry)
    assert again["discovered"] == 0
    assert len(again["failures"]) == 2
    assert plugin_mod.plugin_auto_start_status()["discover"]["failed"] == 2


def test_startup_exposes_discover_failures_without_500(
        monkeypatch, tmp_path):
    root, _registry, _result = _run_discover_fixture(monkeypatch, tmp_path)
    # lifespan 里 register_builtin_plugins 会对全局注册表再 discover；
    # 标记已发现，避免真实扫描覆盖本测试记录的明细（幂等早退保留明细）。
    global_registry = plugin_mod.get_plugin_registry()
    monkeypatch.setattr(
        global_registry, "_disk_plugins_discovered", True, raising=False)

    with TestClient(get_app()) as client:
        response = client.get("/v1/startup")
    assert response.status_code == 200
    body = response.json()
    discover = body["plugins"]["discover"]
    assert discover["failed"] == 2
    stages = {item["plugin"]: item["stage"]
              for item in discover["failures"]}
    assert stages == {"badimport": "import", "badmanifest": "manifest"}
    # 整份响应脱敏：路径与密钥 nowhere。
    assert str(root) not in response.text
    assert _FAKE_SECRET not in response.text
    assert "Traceback" not in response.text
    # discover 失败是非关键后台失败：degraded，但核心可用。
    assert body["state"] == "degraded"
    assert body["core_ready"] is True


def test_desktop_gate_describes_discover_failures():
    from src.desktop.startup import describe_startup

    text = describe_startup({
        "state": "degraded", "elapsed": 1.2, "errors": [],
        "plugins": {
            "status": "done", "total": 1, "activated": 1, "failed": 0,
            "failures": [],
            "discover": {
                "discovered": 1, "skipped": 0, "failed": 2,
                "failures": [{
                    "plugin": "badimport", "stage": "import",
                    "error": "RuntimeError: import boom",
                }],
            },
        },
    })
    assert "插件发现失败 2 个" in text
    assert "badimport（import）" in text
