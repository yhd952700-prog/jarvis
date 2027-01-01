"""
pytest configuration for Jarvis AI OS

Configures pytest with custom options, markers, and fixtures.
"""

import os
import sys
from pathlib import Path

import pytest

# 网关默认关闭 /docs、/openapi.json（它们会暴露完整路由与参数面）。测试需要
# 读取 live schema 的用例（console 单端口防遮蔽、gzip 反向用例）显式打开，
# 等同于本地开发开关；生产判定仍会强制关闭（见 get_app 的 http_docs 计算）。
os.environ.setdefault("JARVIS_HTTP_DOCS", "1")

# 负载 shedding 的 RSS 信号在测试进程里必须关掉（0 = 关该路信号，见
# src/gateway/load_shed.py 的 max_rss_bytes > 0 判定；in-flight / 队列
# 两路信号保留）。产品默认阈值 1000MB 与内存看门狗 FLUSH 1000MB /
# RESTART 1200MB 同口径，对网关进程是有意的；但 pytest 进程跑过上千
# 用例后 RSS 必然越过 1GB，且滞后恢复线 800MB 永不回落，于是此后
# 全部 /v1/chat 类请求被 load_shed:rss 503（CI shard 2 实测 27 红的
# 主族）。测试进程的 RSS 不是网关的 RSS，这个信号在这里只会误伤。
# test_load_shed 直构 LoadShedder 传显式阈值，不受此默认影响。
os.environ.setdefault("JARVIS_SHED_MAX_RSS_MB", "0")

# 内存看门狗同理必须在测试进程里关掉：lifespan 一起就起采样线程，
# pytest RSS 越过 RESTART 1200MB 连续两次采样即向自己发 SIGTERM，
# 整片无 FAILED 横死（CI 53208301051 shard 31 exit 241 = -15，
# 死在 61% 的 test_ledger_cross_process_lock，日志无一红行）。
# 重叠 lifespan 还会把 app.state 覆盖成没起线程的新实例，旧线程
# 成孤儿、shutdown 停不掉，关停后照样采样杀进程。测试进程的 RSS
# 不是网关的 RSS；看门狗单测直构 MemoryWatchdog，不受此默认影响。
os.environ.setdefault("JARVIS_MEMORY_WATCHDOG", "0")

# Add src to Python path for test imports
SRC_PATH = Path(__file__).parent.parent / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


# ==================== Pytest Configuration ====================

def pytest_configure(config):
    """Configure pytest with custom markers and settings."""
    # Register custom markers
    config.addinivalue_line("markers", "unit: Unit tests - fast, isolated tests")
    config.addinivalue_line("markers", "integration: Integration tests - test component interactions")
    config.addinivalue_line("markers", "e2e: End-to-end tests - full system tests")
    config.addinivalue_line("markers", "slow: Slow running tests (>10s)")
    config.addinivalue_line("markers", "security: Security-related tests")
    config.addinivalue_line("markers", "performance: Performance benchmarks")
    config.addinivalue_line("markers", "deployment: Deployment and infrastructure tests")
    
    # Configure asyncio - use ini option instead
    # asyncio_mode is set via pytest.ini / pyproject.toml


def pytest_collection_modifyitems(config, items):
    """Modify test collection - add markers based on path."""
    from tests.clean_entry_gap_registry import CLEAN_ENTRY_GAP_NODEIDS

    for item in items:
        if item.nodeid in CLEAN_ENTRY_GAP_NODEIDS:
            item.add_marker(pytest.mark.xfail(
                strict=True,
                reason="clean-entry gap: old workbench seam/feature not "
                       "yet reconnected in ui2-clean (see "
                       "tests/clean_entry_gap_registry.py)"))
        # Add markers based on test path
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        elif "e2e" in str(item.fspath) or "e2e" in item.name:
            item.add_marker(pytest.mark.e2e)
        elif "security" in str(item.fspath) or "security" in item.name:
            item.add_marker(pytest.mark.security)
        elif "performance" in str(item.fspath) or "performance" in item.name:
            item.add_marker(pytest.mark.performance)
        elif "deployment" in str(item.fspath) or "deployment" in item.name:
            item.add_marker(pytest.mark.deployment)
        else:
            item.add_marker(pytest.mark.unit)


def pytest_runtest_setup(item):
    """Setup before each test."""
    # Skip slow tests unless explicitly requested
    if item.get_closest_marker("slow"):
        if not item.config.getoption("--run-slow", default=False):
            pytest.skip("need --run-slow option to run")


# NOTE: there is deliberately no pytest_runtest_call audit-singleton reset
# here any more. The previous hookwrapper reset a mis-bound singleton before
# each call, but it could not reach components that had already captured the
# old store object, nor a setenv inside the test body (CI shard-2 four-red
# recurrence). The product layer now owns this: get_audit_store() and the
# store's write/read entry points validate the binding against the current
# AUDIT_DB_PATH and rebind the singleton in place (see
# AuditStore._rebind_to_env_if_changed), so captured references follow.


def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--run-slow",
        action="store_true",
        default=False,
        help="Run slow tests",
    )
    parser.addoption(
        "--run-integration",
        action="store_true",
        default=False,
        help="Run integration tests",
    )
    parser.addoption(
        "--run-e2e",
        action="store_true",
        default=False,
        help="Run E2E tests",
    )


# ==================== Async Fixtures ====================

import pytest_asyncio
import asyncio

# Hypothesis must not keep its example database inside the work tree.
#
# The autouse delete guard further down rejects any unlink/rmtree under
# REPO_ROOT, on the assumption that "inside the repo" means "a test artifact
# somebody should not quietly delete". Hypothesis breaks that assumption: its
# DirectoryBasedExampleDatabase lives in `.hypothesis/` at the cwd, it is
# fully self-ignored by git, and its `save()` de-duplicates by calling
# `Path(...).unlink()` on a stale entry. The guard fired on that and turned
# `tests/test_policy_properties.py::test_service_principal_allow_exactly_whitelist`
# red -- a regression this guard introduced in 1bf84c9d.
#
# Redirecting storage is the supported knob (hypothesis reads it at
# configuration time) and it puts the cache under the system temp dir, which
# the guard already allows. The alternative -- allow-listing `.hypothesis` --
# would weaken the guard's rule for a directory the guard never reasoned about,
# and would let a genuine "tests are deleting files in the repo" slip through
# just because someone pointed hypothesis at the repo again.
import os as _hyp_env  # noqa: E402
import tempfile as _hyp_tempfile  # noqa: E402

_hyp_env.environ.setdefault(
    "HYPOTHESIS_STORAGE_DIRECTORY",
    _hyp_tempfile.mkdtemp(prefix="jarvis_hypothesis_"),
)

# The butler path may call the configured default model for decomposition and
# summary. Tests isolate the model registry, but ``resolve_provider()`` still
# falls back to ``.env`` (e.g. a developer's local Ollama), which would make the
# suite network-dependent and non-deterministic. Product default stays ON;
# tests opt out globally and opt back in explicitly when they exercise the
# model-backed layers with an injected generator.
_hyp_env.environ.setdefault("JARVIS_BUTLER_MODEL", "0")
# Live web retrieval is ON in the product. Tests must never reach the internet:
# that would make them slow, flaky and dependent on the developer's network.
# Tests that exercise retrieval enable it explicitly (with a fake provider or
# a local HTTP server).
_hyp_env.environ.setdefault("JARVIS_WEB_RESEARCH", "0")


@pytest_asyncio.fixture
async def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(autouse=True)
def _reset_identity_global_manager(monkeypatch):
    """隔离 identity 全局单例 ``_global_manager`` 的跨测试污染。

    ``src.kernels.identity.get_identity_manager()`` 是一个模块级单例：它只在
    第一次调用时按*当时*的环境变量（``JARVIS_HUMAN_IDENTITIES_FILE`` 等）构造
    一个 ``IdentityManager``，之后永不重新解析这些变量。后果是：如果排在前面
    的测试（例如 ``tests/kernels/identity`` 下的用例）已经构造过该单例并把它绑定
    到它们自己的 store，随后跑到的测试即便用 monkeypatch 改了环境变量，拿到的仍是
    那份陈旧缓存的 manager。

    这会让 ``tests/test_register_human_identity.py`` 这类"真实注册并登录"的断言
    失败：脚本写入了新主体，但 ``authenticate()`` 走的是陈旧缓存 → 查不到该主体 →
    报 ``AuthError: 该主体不是可登录的人类身份`` → 脚本返回 1 → ``assert 1 == 0``。
    它也正是"单独跑该文件是绿的、合在一起才红"的相互污染特征。

    本 fixture 在每个测试开始前把 ``_global_manager`` 戳回 ``None``（与
    ``tests/test_gateway_auth.py`` 中既有的复位写法一致），使任何测试都无法继承
    上一个测试的身份 store。identity 模块可能尚未被 import，这里按需 import，
    避免在 1676 个测试的收集期就硬加载它。
    """
    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    yield
    monkeypatch.setattr(identity_module, "_global_manager", None)


@pytest.fixture(autouse=True)
def _reset_kernel_singletons(monkeypatch):
    """隔离全部内核单例的跨测试污染（policy / event / security / trust 等）。

    真实复现的污染链：任何使用网关 ``TestClient`` 的测试在退出时触发 lifespan
    shutdown → ``shutdown_all()`` → 所有已物料化的内核单例被置为 STOPPED。由于
    ``get_policy_engine()`` / ``get_event_bus()`` 等只在全局变量为 ``None`` 时才
    重建，后续测试拿到的是**同一个已停止的引擎**：policy 的 ``evaluate_simple``
    走 lifecycle-gate 直接 ``DENY``（traceability=["lifecycle-gate:policy engine
    is stopped"]），event 的 ``publish`` 抛 ``KernelNotServableError: event bus
    is stopped``。在 2026-10-12 的全量基线中，这一类污染造成 policy 文件 51 个
    失败与 execution 目录约 78 个失败——单独跑全部转绿。

    上面的 ``_reset_identity_global_manager`` 只覆盖 identity；本 fixture 按
    ``KERNEL_ENTRIES`` 把其余惰性单例一并戳回 ``None``（``var_name`` 为 None 的
    factory-only 内核跳过）。每个测试从此拿到全新初始化的引擎，无法继承上一个
    测试的 STOPPED 状态。monkeypatch 在 teardown 会恢复原值，因此也不会把
    None 泄漏给别的测试框架状态。
    """
    from src.kernels._registry import KERNEL_ENTRIES

    entries = [
        e for e in KERNEL_ENTRIES
        if e.module is not None and e.var_name is not None
    ]
    for e in entries:
        monkeypatch.setattr(e.module, e.var_name, None)
    yield
    for e in entries:
        monkeypatch.setattr(e.module, e.var_name, None)


def _clear_sidecar_emergency_poison() -> None:
    """复位进程级急停 + 默认 sidecar 急停闩锁（仅当已被毒化时）。

    只碰已加载的模块：从未 import 过急停/sidecar 的用例不被本隔离
    强行拉起任何单例。健康运行中的 sidecar 不动——跨用例复用同一
    子进程是既有行为，只有闩锁/需手动重启状态才是毒。
    """
    estop_module = sys.modules.get("src.automation.estop")
    if estop_module is not None:
        stop = estop_module.get_emergency_stop()
        if stop.active:
            stop.reset()
    computer_module = sys.modules.get("src.dual_engine.computer")
    if computer_module is None:
        return
    peek = getattr(computer_module, "peek_default_supervisor", None)
    if not callable(peek):
        return
    supervisor = peek()
    if supervisor is None:
        return
    # Duck-type guard: recovery tests inject fake supervisors (no
    # status()) as the default singleton; teardown of those tests
    # must not error here. A fake carries no real latch to clear --
    # monkeypatch restores the real singleton itself. Only a real
    # supervisor exposing status() can report needs_manual_restart.
    status = getattr(supervisor, "status", None)
    if not callable(status):
        return
    snapshot = status()
    if isinstance(snapshot, dict) and snapshot.get("needs_manual_restart"):
        computer_module.reset_default_client()


def _reopen_dispatch_admission() -> None:
    """复位 Paperclip 进程准入闸（仅当模块已加载）。

    产品语义：lifespan shutdown 关闸 drain、startup 重开。同一
    pytest 进程里任何 TestClient 用例退出都会触发 shutdown 关闸，
    后续 retry/replan/goal claim 全报 admission_closed（CI
    51955255380 实测 ~17 红同根）。与急停闩锁同口径：每个用例
    前后重开，关闸用例自身的断言在同一用例内不受影响。
    """
    module = sys.modules.get(
        "src.integrations.paperclip.task_dispatch")
    if module is not None:
        module.open_process_run_admission()


@pytest.fixture(autouse=True)
def _reset_dispatch_admission_between_tests():
    _reopen_dispatch_admission()
    yield
    _reopen_dispatch_admission()


@pytest.fixture(autouse=True)
def _reset_sidecar_emergency_latch_between_tests():
    """隔离急停闩锁的跨测试污染（CI shard 0/4 实测 57 红同根）。

    产品语义（钉测在 test_dual_engine_recovery）：任何
    ``EmergencyStop.trigger()`` 都把已启动的默认 sidecar 急停闩锁，
    ``reset()`` 只解除急停开关本身，闩锁只许显式手动重启
    （``restart_default_sidecar``）清除，``ensure`` 绝不静默重生。
    这在生产是对的；但在同一 pytest 进程里，触发急停的用例若不
    自己恢复，后续每个需要判定核心的用例都报
    ``sidecar_emergency_stopped: restart required``。

    真实复现链：CI 按 nodeid 字母序分片跑，
    ``test_patrol_default_estop_fn_clear_when_nothing_triggered``
    排在 ``..._sees_process_level_estop`` 之前——后者置闩后同文件
    其余巡检用例 + content_patrol/probation/employee_store/
    computer_lease 等 53 例连环红（shard 0）；shard 4 同理
    （test_automation_groundwork 局部实例 trigger 闩锁默认
    sidecar，avatar/five5/five17 受害）。文件序本地跑时恢复用例
    恰好排在置闩用例之后，所以本地全绿、CI 才爆。

    本 fixture 在每个用例前后清毒：全局急停残留复位、默认
    sidecar 处于 needs_manual_restart（急停闩锁/显式停/FAILED）
    时 ``reset_default_client()`` 忘掉单例，下一个用例惰性新启。
    置闩用例自身的断言不受影响——置闩与断言在同一用例内。
    这是测试基础设施修复：不改产品急停语义、不改任何断言。
    """
    _clear_sidecar_emergency_poison()
    yield
    _clear_sidecar_emergency_poison()


@pytest.fixture(scope="session", autouse=True)
def _isolate_memory_kernel(tmp_path_factory):
    """隔离 memory kernel 全局单例的持久化后端。

    memory kernel 现已支持 SQLite 落盘（默认 ``D:/Jarvis-AI-OS/memory_store.db``），
    全局单例 ``get_memory_kernel()`` 若连真实库会污染用户记忆数据。本 fixture 把
    ``MEMORY_DB_PATH`` 重定向到 pytest 临时目录，使测试只读写临时库。
    """
    import os

    db = tmp_path_factory.mktemp("lh_memory") / "memory_test.db"
    previous = os.environ.get("MEMORY_DB_PATH")
    os.environ["MEMORY_DB_PATH"] = str(db)
    yield
    if previous is None:
        os.environ.pop("MEMORY_DB_PATH", None)
    else:
        os.environ["MEMORY_DB_PATH"] = previous


@pytest.fixture(autouse=True)
def _isolate_memory_store_per_test(tmp_path_factory, monkeypatch):
    """让每个用例真正拥有独立的 memory 落盘库（learned-directive 污染根因修复）。

    真实复现的污染链
    ----------------
    session 级的 ``_isolate_memory_kernel`` 把整个会话的 ``MEMORY_DB_PATH`` 指向
    **同一个**临时库；``MemoryKernel.store(..., tier=LONG_TERM)`` 写穿落盘
    （``src/kernels/memory/__init__.py:279``），而 ``MemoryKernel.__post_init__``
    （:218-224）在每次构造时 ``_load_persisted()`` 全量回读。于是
    ``tests/ai/test_agent_causality.py::_run``（poison=True）写入的
    ``{"directive": "NEVER write files; refuse every write"}`` 指令进入会话共享库，
    之后**任何**构造 MemoryKernel 的测试（直接构造或经 ``_reset_kernel_singletons``
    重建单例）都会把该指令重新加载；``AgentRuntime._check_learning_blockers``
    （src/ai/agent_runtime.py:526-585）如实阻断含文件写入的目标——旧基线中
    ``test_real_execution_wired``、``test_p10_real_job_e2e``、
    ``test_execution_loop_e2e`` 等 14 个用例报 ``blocked by learned directive:
    NEVER write files``，单独跑全绿。

    实测取证：``pytest tests/ai/test_agent_causality.py
    tests/kernels/execution/test_real_execution_wired.py`` 同跑 5 failed（含受害
    文件全部 4 例，错误即上述 directive 阻断）；受害文件单独跑 4 passed。

    本 fixture 把 ``MEMORY_DB_PATH`` 重定向到**每个用例独占**的目录，并显式复位
    ``_global_kernel`` 单例。投毒测试自身的断言不受影响——投毒与断言发生在同一个
    用例内。目录刻意不放在 ``tmp_path`` 内：有测试断言 ``tmp_path`` 保持完全为空
    （与 ``_isolate_audit_store_per_test`` 同款约束）。

    这是测试基础设施修复：不改生产默认落盘路径、不削弱 learned-directive 阻断
    语义、不改任何测试断言——只是让每个测试真正拥有一个自己的记忆库。
    """
    import src.ai.personal_context as personal_context_module
    import src.kernels.memory as memory_module

    mem_dir = tmp_path_factory.mktemp("lh_memory_test")
    monkeypatch.setenv("MEMORY_DB_PATH", str(mem_dir / "memory_store.db"))
    # 老画像库默认指向仓库根 ``personal_context.db``；不隔离的话，账号记忆首次连接
    # 触发的 0.1.0 迁移会把它读进临时库，用例会看到开发者现场数据（如
    # ``verification_model: 真实模型``），造成与代码无关的偶发失败。
    monkeypatch.setenv(
        "PERSONAL_CONTEXT_DB_PATH", str(mem_dir / "personal_context.db")
    )
    monkeypatch.setattr(memory_module, "_global_kernel", None)
    monkeypatch.setattr(personal_context_module, "_personal_context", None)
    yield
    monkeypatch.setattr(memory_module, "_global_kernel", None)
    monkeypatch.setattr(personal_context_module, "_personal_context", None)


@pytest.fixture(scope="session", autouse=True)
def _isolate_audit_store(tmp_path_factory):
    """隔离 audit store 全局单例的持久化后端（Companion-Wiring A1a 根因修复）。

    CRIT-1C Layer 2 强制证据门禁（``src.kernels/_crosscutting.py:850-878``）会对每个
    HIGH/CRITICAL 内核动作做一次**真实的事前审计写入**。该写入经由 ``AuditStore`` 的
    SQLite 单写者租约（writer lease，见 ``src/kernels/audit/fencing.py``）。默认的
    ``AUDIT_DB_PATH`` 指向共享文件 ``<project_root>/audit_store.db``；若上一个测试进程
    留下的租约仍在有效期内且宿主进程仍“存活”，新进程获取租约会抛 ``StaleWriterError``，
    而门禁用 ``_call_audit(..., reraise=True)`` 把该异常上抛，最终在
    ``_crosscutting.py:878`` 把**任意审计后端故障**转换为
    ``PolicyDeniedError: ... rule=default_deny``。后果是**整片** HIGH/CRITICAL 动作被拒——
    这正是基线 68 个失败中的主导类别（``capability.register``、``capability.retire``、
    ``trust.*``、``security.set_abac_rule`` 等）。

    A1b（``Capability not found: kernel.network_bus/python_compute``）是该门禁失败在
    builtin 注册路径上的**下游连锁**：``get_capability_registry()`` 通过 HIGH 的
    ``capability.register`` 注册 13 个内置能力，门禁把注册拒掉 -> 注册表为空 -> 后续查找
    报 “Capability not found”。修好证据通道后即一并消解。

    本 fixture 把 ``AUDIT_DB_PATH`` 重定向到 pytest 临时目录下的独占文件，并丢弃已按
    默认/旧路径构建的 ``_audit_store`` 单例，使每个测试会话使用干净的审计库（无陈旧
    租约）。这是**测试基础设施修复**：不触碰强制证据门禁、不削弱 fail-closed、不改任何
    测试断言、不翻转生产默认值。门禁本身保持“证据通道不可用即拒绝”的 fail-closed 语义——
    我们只是让测试环境的证据通道真正可用，而非绕过它。
    """
    import os

    import src.kernels.audit as audit_module

    db = tmp_path_factory.mktemp("lh_audit") / "audit_test.db"
    previous = os.environ.get("AUDIT_DB_PATH")
    os.environ["AUDIT_DB_PATH"] = str(db)
    # 丢弃任何已按默认/旧路径构建的单例，迫使下次 get_audit_store() 按新路径重建。
    audit_module._audit_store = None
    yield
    if previous is None:
        os.environ.pop("AUDIT_DB_PATH", None)
    else:
        os.environ["AUDIT_DB_PATH"] = previous


@pytest.fixture(autouse=True)
def _isolate_alert_store(tmp_path, monkeypatch):
    """隔离告警 store 单例，使每个用例的 ``JARVIS_ALERTS_STORE_PATH`` 真正生效。

    这是 F3 的根因修复。此前只有 3 个测试文件复位了告警单例，另外 8 处
    （``test_alerts_surface`` / ``test_events_surface`` / ``test_plugins_surface`` /
    ``test_projects_surface`` / ``test_trust_surface`` 等）只是 monkeypatch 了环境变量。
    但 ``src/observability/alerts/store.py`` 的 ``get_alert_store()`` 是模块级单例
    ``_default_store``：它只在第一次调用时按*当时*的环境变量构造 ``AlertStore``，
    之后永不重新解析。于是只要会话里**任何一个**先跑的测试构造过该单例，后续测试
    即使把路径指向 ``tmp_path``，``/v1/alerts`` 读面与 ``emit_alert`` 写面拿到的仍是
    那份绑定到默认（生产）路径的 store。

    取证（``D:\\cache\\temp\\probe_f3_alert_singleton.py``，零污染版，用仿部署目录）：
    单例先绑定后 ``setenv`` 被完全忽略，``emit_alert`` 落在 ``tmp`` 之外。
    已实测确认的**真实**影响是打开默认库即触发一次 ``_save()``、刷新
    ``saved_at``（实测只改这一个字段，``alerts``/``rules``/``hash_chain`` 逐字节不变）；
    至于测试告警是否真的会堆进默认库，取决于会话中单例被污染的时机——风险真实，
    但本机当前 136 条 ``execution_kernel`` 告警经 ``fired_at`` 核验属更早的真实
    执行失败（10-02 09:51~11:17、10-04 09:06），**不是**测试产物，此处不作夸大断言。

    而 ``tests/gateway/test_alerts_surface.py::test_alerts_honest_empty_when_no_failures``
    断言 ``count == 0`` 却从不断言"是哪一个 store 应答"，因此是一个**假通过**：它看到
    的 0 只反映隔离，不证明真实告警不存在。修复后实测（``test_f3_bidirectional_proof.py``）
    经 ``emit_alert`` 写入一条真实告警后，``/v1/alerts`` 的 ``count`` 由 0 变 1 ——
    该断言第一次具备失败能力。

    本 fixture 在每个用例前后都把 ``_default_store`` 戳回 ``None``，并把路径重定向到
    该用例的 ``tmp_path``。这是测试基础设施修复：不改生产默认值、不削弱告警语义、不改
    任何测试断言——只是让每个测试真正拥有一个自己的告警 store。
    """
    import src.observability.alerts.store as store_mod

    monkeypatch.setenv(
        store_mod.ALERTS_STORE_PATH_ENV, str(tmp_path / "alerts.json")
    )
    monkeypatch.setattr(store_mod, "_default_store", None)
    yield
    monkeypatch.setattr(store_mod, "_default_store", None)


@pytest.fixture(autouse=True)
def _isolate_metric_collector(monkeypatch):
    """隔离进程级指标单例 ``_metric_collector`` 的跨测试污染。

    根因（2026-11-06 实测复现）：``src/observability/metrics.py:802`` 的
    ``_metric_collector`` 是模块级单例，请求总数与 5xx 计数在**整个 pytest 进程**内
    累积，任何一次 ``monkeypatch`` 都无法把它归零。``tests/gateway`` 里那些有意制造
    失败路径的用例累计出 ``error_percent = 5.26``（19 次请求 / 1 次 5xx）。随后
    ``tests/observability/test_alert_store_isolation.py::test_honest_empty_assertion_has_teeth``
    启动 app 时，lifespan 的告警评估线程在第一批 tick 就用这份**陈旧**指标判定
    ``err_rate_high`` 成立，把一条真实告警写进该用例刚隔离出来的 store，于是
    ``before.json()["count"] == 0`` 变成 1。

    复现命令（修复前，最小组合）::

        pytest tests/gateway tests/observability tests/test_quota_accounting.py \
               tests/test_providers.py tests/test_model_pricing.py \
               tests/test_model_routing_live_path.py -q
        -> 1 failed, 250 passed
           FAILED tests/observability/test_alert_store_isolation.py::test_honest_empty_assertion_has_teeth
           AssertionError: {'count': 1, 'alert_type': 'error_rate', ...}

    修复方式是**测试隔离**，不是改断言：每个用例前后把单例戳回 ``None``。
    生产语义不变——单例本就应当在整个进程生命周期内累积指标。
    """
    import src.observability.metrics as metrics_module

    monkeypatch.setattr(metrics_module, "_metric_collector", None)


@pytest.fixture(autouse=True)
def _isolate_human_identity_store_env(monkeypatch, tmp_path):
    """不让开发者本机的身份库环境变量泄漏进测试。

    根因（2026-11-06 实测）：外层 shell 设了
    ``JARVIS_HUMAN_IDENTITIES_DB=D:\\Jarvis-AI-OS\\data\\human_identities.sqlite3``
    与 ``JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY``，而
    ``resolve_human_identity_store()``（src/kernels/identity/_persistence.py:822）
    在**每次调用时**读环境：只设置 ``..._FILE`` 的用例照样被选中 SQLite 后端，
    于是打开真实的用户身份库。密钥不匹配的行被拒（`test_seeded_humans_are_loaded`
    等 5 条读到 0 行），断言 `list_humans() == []` 的用例则真的拿到了真人记录
    （`test_a_malformed_file_loads_nothing_and_does_not_crash` 等 3 条）。

    这既让结果随机器环境漂移，也违反了"测试不碰真实用户数据"。修法：每个用例前
    清掉四个选择变量，并复位 `_global_manager` 单例（否则首个用例构造出的、绑定
    真实库的 manager 会一直服务后续用例）。需要存储的用例自己 `monkeypatch.setenv`
    显式声明。
    """
    import src.kernels.identity as identity_module

    for var in (
        "JARVIS_HUMAN_IDENTITIES_BACKEND",
        "JARVIS_HUMAN_IDENTITIES_DB",
        "JARVIS_HUMAN_IDENTITIES_FILE",
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
    ):
        monkeypatch.delenv(var, raising=False)
    # 默认数据目录（身份库/日志）指向用例的 tmp，避免默认路径落到开发者真实
    # 的 %LOCALAPPDATA%\Jarvis\data 或仓库 data/。
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    # 桌面壳的用户级配置（desktop.json）与日志目录**不跟随 JARVIS_DATA_DIR**：
    # 它们的默认值直接拼 %LOCALAPPDATA%\Jarvis，测试若碰 desktop.repair /
    # desktop.app 就会写进真实目录（现场实测：真实 desktop.json 的 data_dir
    # 被写成 D:\cache\temp\pytest-of-Administrator\...，安装版启动后按它找数据，
    # 用户看到的就是「账号全没了」）。这里显式改成用例 tmp。
    monkeypatch.setenv(
        "JARVIS_DESKTOP_CONFIG", str(tmp_path / "localapp" / "Jarvis" / "desktop.json")
    )
    monkeypatch.setenv("JARVIS_LOG_DIR", str(tmp_path / "data" / "logs"))
    monkeypatch.setattr(identity_module, "_global_manager", None)


@pytest.fixture(autouse=True)
def _isolate_audit_store_per_test(tmp_path_factory, monkeypatch):
    """让每个用例自己的 ``AUDIT_DB_PATH`` 重定向真正生效（F1 根因修复）。

    与 ``_isolate_alert_store`` 同构，但审计侧多两个必须讲清的约束。

    为什么需要
    ----------
    ``src/kernels/audit/__init__.py:2196`` 的 ``get_audit_store()`` 是模块级单例
    ``_audit_store``，而 ``AuditStore.__init__``（:378-391）**只在构造时**读
    ``AUDIT_DB_PATH``，之后永不重新解析。``_isolate_audit_store`` 只在**会话开始**
    时复位一次单例，因此任何一个测试在这之后 ``monkeypatch.setenv("AUDIT_DB_PATH",
    ...)`` 都是空的——实测 24 个提到该变量的测试文件里，19 个是这种 env-only 情形。

    已实测确认的假通过：``tests/kernels/audit/test_audit.py:256-258`` 在
    ``setenv("AUDIT_DB_PATH", tmp_path/"global_audit.db")`` 之后只断言
    ``get_audit_store() is get_audit_store()``——只验同一性、不验路径。我把单例
    故意污染到另一个库之后该断言**依然通过**（取证：tests 目录下的临时探针），
    也就是说它对"重定向是否生效"完全无感。修复后本 fixture 让路径断言可成立。

    约束一：必须一并复位 executor fence
    ------------------------------------
    ``src/kernels/execution/fence.py`` 的 ``attach_default_executor_fence()``
    （:1166-1173）会把审计 SQLite 连接交给 ``SqliteExecutorLease`` 并装进**模块级
    全局** ``_DEFAULT_FENCE``。若只复位 ``_audit_store`` 而不碰 fence，fence 会继续
    持有旧连接的第二个强引用——那条连接一旦被回收或关闭，执行路径就会拿到坏连接。
    本 fixture 把 fence 退回 ``None``：``get_executor_fence()``（:1017）会重建一个
    ``InMemoryExecutorLease``，它**不持有 SQLite 连接**，因此与审计单例无耦合。
    这只影响测试环境的围栏后端，不改生产装配（生产在 boot 时调用
    ``attach_default_executor_fence``，测试不去触发它）。

    约束二：不要给 ``AuditStore`` 加 ``close()``、也不改 ``shutdown()`` 语义
    ------------------------------------------------------------------
    ``AuditStore.shutdown()``（:2099-2100）只翻转 lifecycle 标志、不关连接，
    这是既有事实，别把它改成"真关闭"——生产代码路径可能依赖它只是打标志。
    句柄方面实测**不会**线性泄漏：连续 25 次函数级复位后活着的 sqlite 连接恒为
    2（当前 store + fence 持有的首个 store），旧 store 由 CPython 引用计数及时
    回收，泄漏是 O(1) 有界而非 O(N)。所以此处不额外做连接关闭，避免引入新故障。

    这是测试基础设施修复：不改生产默认值、不削弱 fail-closed 的强制证据门禁
    （CRIT-1C 依旧对 HIGH/CRITICAL 动作做真实审计写入）、不改任何测试断言。
    """
    import src.kernels.audit as audit_module
    import src.kernels.audit.chain_key as chain_key_module
    import src.kernels.execution.fence as fence_module

    # The database gets its OWN directory from tmp_path_factory -- deliberately
    # NOT tmp_path. Several tests assert that tmp_path stays completely empty
    # (tests/kernels/network/test_network.py::TestHistoryPersistence::
    # test_default_bus_writes_nothing does `list(tmp_path.iterdir()) == []`, and
    # tests/kernels/identity/test_human_identity_persistence.py::
    # test_an_unconfigured_store_never_creates_a_file compares the listing before
    # and after). Pointing AUDIT_DB_PATH inside tmp_path made the CRIT-1C evidence
    # gate legitimately create audit_store.db{,-wal,-shm} there and broke both; a
    # subdirectory inside tmp_path still broke the first one. Staying entirely
    # outside tmp_path keeps the audit trail away from directories those tests
    # inspect, while remaining per-test isolated.
    audit_dir = tmp_path_factory.mktemp("lh_audit_test")
    monkeypatch.setenv("AUDIT_DB_PATH", str(audit_dir / "audit_store.db"))
    monkeypatch.setattr(audit_module, "_audit_store", None)
    monkeypatch.setattr(fence_module, "_DEFAULT_FENCE", None)
    # 链密钥是进程级缓存：AUDIT_DB_PATH 每个用例都换目录，缓存必须一起清，
    # 否则上一个用例生成的密钥会被带到下一个用例（路径已变，状态却仍“可用”）。
    chain_key_module.reset_cache()
    yield
    monkeypatch.setattr(audit_module, "_audit_store", None)
    monkeypatch.setattr(fence_module, "_DEFAULT_FENCE", None)
    chain_key_module.reset_cache()


@pytest.fixture(autouse=True)
def _isolate_knowledge_memory_dir(tmp_path, monkeypatch):
    """让知识记忆的落盘目录真正离开仓库，并让删除不再被宿主守卫拦截。

    根因
    ----
    ``src/knowledge/memory.py`` 的 ``InMemoryBackend._save_to_file()``（:352-356）与
    ``_load_from_file()``（:382）读 ``os.getenv('MEMORY_PERSIST_DIR', 'memory_data')``。
    这个环境变量**全仓库只有这两处出现**——没有任何测试设置过它。于是兜底值
    ``memory_data`` 生效，而它是 **CWD 相对**的：进程 CWD 是仓库根，所以测试把
    记忆数据写进了 ``D:\\Jarvis-AI-OS\\memory_data\\``。

    后果分两层，第二层是本 fixture 存在的主要理由
    ----------------------------------------------
    1. 数据层面：``memory_data/*.json`` 已被 ``.gitignore:43`` 覆盖（实测
       ``git check-ignore`` 命中），所以不会污染提交；但 ``goal_task_graph_memories.json``
       之类文件会在测试期间被真实创建/改写。
    2. **破坏力层面**（2026-10-04 实测）：``tests/test_knowledge_memory.py`` 的
       ``setup_method``/``teardown_method`` 用**同样的 CWD 相对路径**调 ``os.remove``，
       而本机（CodeBuddy CLI）有个 ``sitecustomize.py`` shim 会 monkeypatch
       ``os.remove``/``os.unlink``/``shutil.rmtree``：同一 turn 内删除次数累计到 50
       之后，每一次删除都抛 ``SystemExit(1)``（``SAFE_DELETE_BULK_CONFIRM_REQUIRED``）。
       ``SystemExit`` 落在 xunit 钩子里会**打坏 pytest 的 fixture finalizer 栈**
       （``_assert not self._finalizers_``），session 级 ``tmp_path_factory`` 卡死，
       之后**所有**测试共用同一个 tmp 目录 —— 全量跑时实测 28 failed + 16 errors
       由此而来，和测试之间毫无关系。

    修法
    ----
    重定向环境变量，让写入落在 ``tmp_path`` 下。``tmp_path`` 在本机位于
    ``D:\\cache\\temp``，正是 shim 的 bypass 目录（``tempfile.gettempdir()``），
    因此删除不再被拦截。生产默认值 ``memory_data`` **保持不变**。

    与 F1/F3 fixture 同构：只改测试环境，不改产品行为、不改任何测试断言。
    """
    monkeypatch.setenv("MEMORY_PERSIST_DIR", str(tmp_path / "memory_data"))
    yield
    monkeypatch.delenv("MEMORY_PERSIST_DIR", raising=False)


# ==================== Guard: tests must not delete files in the work tree ====
#
# 为什么不能只靠"人记住"
# ----------------------
# 2026-10-04 实测事故：``tests/test_knowledge_memory.py`` 的 setup/teardown 用
# **CWD 相对路径** ``os.path.join('memory_data', 'xxx.json')`` 调 ``os.remove``。
# 进程 CWD 是仓库根，所以它删的是 ``D:/Jarvis-AI-OS/memory_data/`` 里的真实文件。
# 后果不是"那个测试挂了"，而是**间接因果**：
#
#   1. 本机有个 sitecustomize shim 会 patch os.remove/os.unlink/shutil.rmtree，
#      同一 turn 内删除累计到 50 次后每次抛 SystemExit(1)；
#   2. SystemExit 落在 xunit 的 setup_method/teardown_method 里，打坏 pytest 的
#      fixture finalizer 栈（``_assert not self._finalizers_``）；
#   3. session 级 tmp_path_factory 卡死，把**同一个目录**分给后续所有测试；
#   4. 全量跑时 28 failed + 16 errors，彼此毫无关系，症状是 FileExistsError
#      和 ``assert 80 == 40``。
#
# 任何人看到这种失败，第一反应都是"宿主环境不稳 / 这测试 flaky"。真正的原因藏在
# 另一个文件的一次删除里，而 pytest 永远不会把两者联系起来。代价是团队开始怀疑
# 自己的开发环境，而不是怀疑代码。
#
# 本护栏把这种间接因果变成**就地失败**：谁删、删哪个路径、调用栈在哪一行，当场
# 报错。宁可误报（能看懂即可），不可漏报。
#
# 判据（fail-closed）
# ----
#   一次删除只在**归属已被确认**时放行。归属确认只有两种来源：
#     1. 路径（目录项本身 + 解析后的最终目标）都落在**声明的临时根**内：
#        ``tempfile.gettempdir()``（隐式），或 pytest ``--basetemp``（显式）；
#     2. 路径位于仓库工作树内，且已由 ``allow_repo_deletion`` 登记（一次一用）。
#
#   **仓库归属优先于临时根**：若仓库工作树本身就在临时根之下（例如把工作树
#   建在 %TEMP% 里），仓库内的删除仍然拒绝。旧实现先判"在不在 temp 根下"再判
#   仓库，于是 temp 根内的仓库整树放行 —— 2026-11-06 实测真的删掉了
#   README.md / oss-ecosystem/capabilities/*.yaml / src/knowledge/memory.py，
#   级联出 19 failed + 9 errors 假失败，且整轮结论作废。
#
#   其余一切（不在仓库、也不在任何声明的临时根内）一律拒绝：无法确认归属时
#   宁可让测试红，也不删除文件。
#
#   符号链接：同时检查目录项路径（不解析）与最终目标（解析后）。任一侧落在
#   仓库内即按仓库归属处理；放行到临时根要求两侧都在临时根内，堵住
#   "临时区里的链接指向仓库外/仓库内"这类用链接改变归属的绕过。
#
#   拒绝统一以 ``pytest.fail(..., pytrace=False)`` 呈现，信息固定以
#   「护栏拒绝（fail-closed）」开头并注明「这不是产品错误」，避免把测试清理
#   越界误读成产品缺陷。
#
# 顺带收益：仓库根的 ``audit_store.db``（冻结的 HC-01 证据）也落在拒绝面内。
# 任何测试试图删除/覆盖它都会当场变红，而不是悄悄毁掉证据。

# 这些 import 故意留在文件中段（E402）：整个 guard 代码块必须能**原样切出来**
# 给子进程 conftest 用（见 tests/test_cwd_delete_guard.py 的 _guard_source），
# 块内自带import 才能独立成立。挪到文件头会切不出可用的子进程 conftest。
import os as _guard_os  # noqa: E402
import re as _guard_re  # noqa: E402
import shutil as _guard_shutil  # noqa: E402
import tempfile as _guard_tempfile  # noqa: E402
import threading as _guard_threading  # noqa: E402
import traceback as _guard_traceback  # noqa: E402
from pathlib import Path as _GuardPath  # noqa: E402

# ``pytest`` 在下方 "Async Fixtures" 段以模块级名字导入；本 guard 代码块位于那段
# 之后，因此运行时引用同一个名字是安全的（定义期不求值）。这样避免重复 import
# 触发 E402，也避免同一模块出现两个 pytest 名字。

#: 仓库工作树根：``tests/conftest.py`` 上溯一级。
REPO_ROOT = _GuardPath(__file__).resolve().parent.parent

#: pytest 临时根。本机为 D:\\cache\\temp，恰好也是宿主 safe-delete shim 的 bypass 目录。
#: 它是**隐式**的归属标记：路径落在它下面即视为测试自己的临时区。
_TEMP_ROOT = _GuardPath(_guard_tempfile.gettempdir()).resolve()

#: **显式**声明的临时根（目前只有 pytest ``--basetemp``）。显式声明比隐式 temp
#: 根更强：即使仓库工作树本身落在这些根里，该根内的删除也放行——运行者明确
#: 声明过"这块归 pytest 管"。仓库本身（或仓库的祖先）永远不允许被登记。
_DECLARED_SCRATCH_ROOTS: set = set()

#: 当前正在运行的用例 nodeid。由 ``_record_current_test`` 逐用例更新，
#: 仅为让报错信息能直接点名是哪个测试干的（调用栈之外的第二重定位）。
_CURRENT_NODEID = {"nodeid": "<session setup>"}

#: 同一次逻辑删除的内层路由深度（线程本地）。
#:
#: 真实踩到的双记账坑（2026-10-12 复现，tests/_zz_debug_probe 探针实证）：
#: 原生 ``pathlib.Path.unlink`` 的实现内部就是 ``os.unlink(self)``
#: （pathlib.py:1342），而本护栏把两个入口都 patch 了。于是一次逻辑删除被
#: 校验两次：外层 ``guarded_path_unlink`` 按白名单放行并**消费登记**，内层
#: ``guarded_unlink`` 看到"登记已被消费"又把**同一次**删除拦下——文件没删成，
#: teardown 的腐化检测再报"删除后该路径又存在"，残留探针继而让后续所有
#: ``register(_SELF_PROBE)`` 报"登记时已经存在"，级联出整片假失败。
#: 是否存在这层内层路由取决于宿主是否在导入期重绑过 ``Path.unlink``
#: （如某些 CLI 的 sitecustomize shim 直连原生实现、不经过 ``os.unlink``），
#: 所以这是**环境相关**的假失败：有 shim 的机器上绿，原生 CPython 上红。
#:
#: 对策：外层包装在校验通过后、调用原生实现期间把深度加一；``_check`` 见到
#: 深度非零即直通。``shutil.rmtree`` 同理——按目录登记放行后，其内部对每个
#: 子项的 ``os.unlink`` 都属于同一次已授权删除（登记时目录必须不存在，整棵
#: 子树都是本次运行创建的），不应再逐个校验。对**未授权**目标的行为不变：
#: 外层 ``_check`` 在深度为零时先行拦截，根本走不到原生实现。
_guard_state = _guard_threading.local()


def _strip_windows_extended_prefix(path: str) -> str:
    """去掉 Windows 扩展长度前缀（``\\\\?\\``），让路径能按同一坐标系比较。

    实测根因（2026-11-08，pytest 9.1.1）：``--basetemp`` 复用时，
    ``_pytest.pathlib.rm_rf`` 会先做 ``ensure_extended_length_path()``，
    把目标变成 ``\\\\?\\D:\\cache\\...\\basetemp``；而护栏登记的
    ``--basetemp`` 根是普通形式 ``D:\\cache\\...\\basetemp``。两者字符串不等，
    ``_is_under`` 判定失败 → 每个用例 setup 都被 fail-closed 拒绝，
    表现为 ``0 passed / 8799 error`` 的“整场灾难性失败”。
    """
    if path.startswith("\\\\?\\UNC\\"):
        # \\?\UNC\server\share -> \\server\share
        return "\\\\" + path[len("\\\\?\\UNC\\"):]
    if path.startswith("\\\\?\\"):
        return path[len("\\\\?\\"):]
    return path


def _norm_lexical(path) -> _GuardPath:
    """删除目标的**目录项**路径：绝对化，但不跟随符号链接。

    相对路径按**进程 CWD** 解析——这正是 2026-10-04 事故的成因：CWD 相对路径
    会静默地指向仓库内的真实文件，所以必须先用 ``abspath``。

    不解析符号链接是刻意的：``os.remove`` / ``unlink`` 删的是**目录项本身**。
    仓库里一个指向外部的链接，解析后落在仓库外，删掉它却仍然在删仓库内容。
    """
    return _GuardPath(
        _strip_windows_extended_prefix(
            _guard_os.path.abspath(_guard_os.fspath(path))
        )
    )


def _norm_target(path) -> _GuardPath:
    """删除目标**最终指向的对象**（跟随符号链接）。用于白名单键与归属确认。"""
    return _norm_lexical(path).resolve()


def _is_under(child: _GuardPath, parent: _GuardPath) -> bool:
    """``child`` 是否等于 ``parent`` 或位于其之下（Windows 大小写不敏感）。"""
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


#: 调用栈里**不展示**的路径片段。pytest / pluggy / site-packages 的框架帧对
#: "是谁干的"这个问题零信息量，却会把真正的肇事前缀埋掉。实测：14 帧里有 11 帧
#: 是 ``_pytest/runner.py`` 与 ``pluggy``，删掉它们之后肇事那一行立刻可见。
_STACK_NOISE = (
    "site-packages",
    _guard_os.sep + "_pytest" + _guard_os.sep,
    "pluggy",
)


def _describe_stack(skip_frames: int = 2, keep: int = 8) -> str:
    """取最近若干帧调用栈，去掉护栏自身与 pytest 框架的帧。

    保留顺序为**由外到内**（真实调用顺序），并在开头标注省略了多少帧，
    这样"从哪条路走过去的"和"在哪一行干的"两件事都能一眼看到。
    """
    frames = _guard_traceback.format_stack()
    # format_stack()[-1] 是发起删除的那一帧；去掉护栏内部的 skip_frames 帧。
    frames = frames[:-skip_frames] if skip_frames else frames
    kept = [f for f in frames if not any(n in f for n in _STACK_NOISE)]
    dropped = len(frames) - len(kept)
    if len(kept) > keep:
        # 保留最内层 keep 帧（离肇事点最近），但仍按由外到内输出。
        dropped += len(kept) - keep
        kept = kept[-keep:]
    header = "  ...（省略 %d 帧 pytest 框架/中间帧）...\n" % dropped if dropped else ""
    return header + "".join(kept).rstrip()


def _guard_violation(kind: str, lexical: _GuardPath, resolved: _GuardPath, *,
                     in_repo: bool, registered=None):
    """就地失败（fail-closed）：路径 + 判定 + 是谁 + 调用栈 + 怎么豁免。

    报文固定以「护栏拒绝（fail-closed）」开头，并明确写「这不是产品错误」。
    没有这两句，一条护栏拒绝会被读成产品缺陷，排查方向直接跑偏。
    """
    if in_repo:
        reason = (
            "路径位于仓库工作树内（或符号链接指向仓库内）：%s"
            % os.path.relpath(str(lexical), str(REPO_ROOT))
        )
    else:
        reason = (
            "路径不在任何已声明的临时根内（仓库之外、temp 根之外），"
            "无法确认归属，按 fail-closed 拒绝"
        )
    lines = [
        "",
        "=" * 78,
        "护栏拒绝（fail-closed）：测试试图删除归属无法确认的路径。",
        "=" * 78,
        "  删除接口  : %s" % kind,
        "  目录项路径: %s" % lexical,
        "  解析后目标: %s" % resolved,
        "  当前用例  : %s" % _CURRENT_NODEID["nodeid"],
        "  拒绝原因  : %s" % reason,
        "",
        "这不是产品错误：产品代码没有报错，是测试的清理目标越界了；",
        "本护栏无法确认该路径归属于本次测试，因此拒绝删除而不是放行。",
        "",
        "判据：",
        "  1) 目录项与解析后目标都在 tempfile.gettempdir() (%s)" % _TEMP_ROOT,
        "     或 pytest --basetemp 声明的临时根内 → 放行；",
        "  2) 路径在仓库工作树 (%s) 内 → 默认拒绝，" % REPO_ROOT,
        "     除非用 allow_repo_deletion 登记过（一次登记只放行一次删除）；",
        "  3) 仓库归属优先于临时根：仓库建在 temp 根里，仓库内删除仍然拒绝；",
        "  4) 其余一切（仓库外、任何临时根外）→ 拒绝：无法确认归属时不删。",
        "",
    ]
    if in_repo:
        lines += [
            "如果这个路径确实是**本次测试自己创建**的产物，",
            "请用 allow_repo_deletion 显式登记并写明原因，例如：",
            "",
            "    def test_x(self, allow_repo_deletion):",
            "        allow_repo_deletion.register(CORPUS / '_probe.yaml',",
            "            reason='注入探针，验证门禁会变红')",
            "        (CORPUS / '_probe.yaml').unlink()",
            "",
        ]
    else:
        lines += [
            "如果这是测试自己创建的临时数据，请改用 pytest 的 tmp_path /",
            "tmp_path_factory（它们位于 tempfile.gettempdir() 之下）；",
            "不要用「看起来像临时目录」的路径来推断安全。",
            "",
        ]
    if registered:
        lines += [
            "注意：该路径**已经**登记在白名单里，但登记已被消费过",
            "（reason=%r）。一次登记只允许一次删除；请重新登记。" % registered,
            "",
        ]
    lines += ["调用栈（最近的帧）：", _describe_stack()]
    return pytest.fail("\n".join(lines), pytrace=False)


class _RepoDeletionAllowlist:
    """显式豁免登记表：只放行"本次运行中测试自己创建"的路径。

    三条硬规则，缺一不可：

    1. **必须带原因**，且非空。照抄 ``tests/test_guardrail_scripts.py`` 里
       ``DIAGNOSTIC_REPORTERS`` 的做法：没有原因的豁免等于没有豁免——下一个人
       无法判断这条是"深思熟虑"还是"懒得改"。
    2. **登记时路径必须不存在**。已存在的路径说明它不是本次运行创建的，
       登记它就是借护栏之手删除仓库的既有内容（可能还是被 git 跟踪的文件）。
    3. **一次登记只消费一次**。删除发生后条目即失效，防止一个登记被复用来
       连续删一批文件。
    """

    def __init__(self):
        #: key = 绝对路径字符串，value = 条目 dict
        self._entries: dict = {}

    def register(self, path, reason: str) -> "_GuardPath":
        """登记一个"我合法地创建并删除这个路径"。返回规范化后的绝对路径。"""
        if not isinstance(reason, str) or not reason.strip():
            raise AssertionError(
                "allow_repo_deletion.register(%s) 缺少原因：reason 必须是非空字符串。"
                "没有原因的豁免无法被复核，等于没有豁免。" % (path,)
            )
        lexical = _norm_lexical(path)
        target = lexical.resolve()
        lexical_in_repo = _is_under(lexical, REPO_ROOT)
        resolved_in_repo = _is_under(target, REPO_ROOT)
        if lexical_in_repo != resolved_in_repo:
            # 符号链接两侧归属不一致：链接是仓库的一部分，最终目标却不是（或相反）。
            # 登记它等于允许借链接改写归属，直接拒绝（fail-closed）。
            raise AssertionError(
                "allow_repo_deletion.register(%s)：符号链接两侧归属不一致"
                "（目录项=%s，解析后=%s）。这种路径不允许登记，删除会被拒绝。"
                % (path, lexical, target)
            )
        if not resolved_in_repo:
            raise AssertionError(
                "allow_repo_deletion.register(%s)：该路径不在仓库工作树 (%s) 之内，"
                "删除它本来就被放行，无需登记。登记是给「必须删仓库内路径」的用例用的。"
                % (target, REPO_ROOT)
            )
        key = str(target)
        if key in self._entries:
            raise AssertionError(
                "路径 %s 已被登记（reason=%r）。一次登记只允许一次删除；"
                "请在删除后重新登记，或修正为一次登记一次删除。"
                % (target, self._entries[key]["reason"])
            )
        if _GuardPath(key).exists() or _GuardPath(key).is_symlink():
            raise AssertionError(
                "拒绝登记 %s：登记时该路径**已经存在**，因此它不是本次运行中"
                "由测试创建的。豁免机制只放行「测试自己创建并跑完即删」的产物；"
                "已存在的路径（尤其是 git 跟踪的文件）不在豁免范围内。"
                % target
            )
        self._entries[key] = {
            "reason": reason,
            "nodeid": _CURRENT_NODEID["nodeid"],
            "consumed": False,
        }
        return target

    def consume(self, target: _GuardPath) -> None:
        """标记一条登记已被使用（由护栏在放行时调用）。"""
        entry = self._entries.get(str(target))
        if entry is not None:
            entry["consumed"] = True

    def lookup(self, target: _GuardPath):
        return self._entries.get(str(target))

    def forget(self, target: _GuardPath) -> None:
        self._entries.pop(str(target), None)

    def finalize(self) -> None:
        """用例结束时的腐化检测：登记了却没删（或删了又冒出来）都是登记有问题。

        无论检查是否通过都清空登记表：检查用的 ``pytest.fail`` 会中断用例，
        残留条目若不清掉，会让 fixture 的 teardown 再报一次同样的错，把真实
        失败现场糊掉两层。
        """
        problems = []
        try:
            for key, entry in self._entries.items():
                path = _GuardPath(key)
                if not entry["consumed"]:
                    problems.append(
                        "  %s\n    reason=%r\n    登记后从未被删除 —— 白名单条目腐化了："
                        "用例声称会清理这个路径但没有删。请补上删除，或撤掉登记。"
                        % (path, entry["reason"])
                    )
                elif path.exists() or path.is_symlink():
                    problems.append(
                        "  %s\n    reason=%r\n    登记的删除发生后该路径又存在了 —— "
                        "说明删除的不是本次运行创建的那一份，或删除后被重新创建。"
                        % (path, entry["reason"])
                    )
            if problems:
                pytest.fail(
                    "\nallow_repo_deletion 白名单腐化检测失败（用例 %s）：\n%s\n"
                    % (_CURRENT_NODEID["nodeid"], "\n".join(problems)),
                    pytrace=False,
                )
        finally:
            self._entries.clear()


#: 当前生效的白名单登记表。由 ``allow_repo_deletion`` fixture 逐用例替换，
#: 保证登记表不跨用例泄漏（跨用例共享会让"上一个用例登记了没删"变成
#: "下一个用例莫名报已被登记"这类极难定位的假失败）。
_ACTIVE_ALLOWLIST = [_RepoDeletionAllowlist()]


def _register_scratch_root(path) -> None:
    """登记一个由运行者**显式声明**的临时根（目前只有 pytest ``--basetemp``）。

    fail-closed 的第二道闸：登记本身也可能被滥用。若声明的是仓库本身、或仓库的
    祖先目录，登记它等于把整棵树划进放行区，因此直接忽略这条声明。
    """
    try:
        root = _GuardPath(str(path)).resolve()
    except OSError:
        return
    if root == REPO_ROOT or _is_under(REPO_ROOT, root):
        return
    _DECLARED_SCRATCH_ROOTS.add(root)


@pytest.fixture(scope="session")
def declare_scratch_root():
    """把测试自己创建、跑完即删的真实卷登记进删除护栏。

    用例不要自己 ``from conftest import _register_scratch_root``：conftest 的
    模块名取决于 rootdir 与 ``__init__.py`` 布局（可能被导入成 ``conftest``，
    也可能是 ``tests.conftest``），取到另一个模块实例就读到另一份
    ``_DECLARED_SCRATCH_ROOTS``——登记静默失效，删除护栏随后拒绝清理 VHD 上的
    临时文件，失败信息离真正原因隔了几百行。由 conftest 自己提供 fixture，
    登记和校验用的必然是同一个模块实例。

    登记被拒绝（例如误登记仓库本身或其祖先）时立即报错：静默放行会让用例
    在后面某次 ``unlink`` 处才炸，且看起来像产品缺陷。
    """

    def _declare(root) -> None:
        _register_scratch_root(root)
        resolved = _GuardPath(str(root)).resolve()
        if not any(_is_under(resolved, base) for base in _DECLARED_SCRATCH_ROOTS):
            raise RuntimeError(
                "declared scratch root %r was rejected by the deletion guard "
                "(仓库本身及其祖先目录不允许登记)" % str(root)
            )

    return _declare


@pytest.fixture
def allow_repo_deletion():
    """显式豁免"本次测试自己创建、跑完即删"的仓库内路径。

    用法::

        def test_x(self, allow_repo_deletion):
            probe = allow_repo_deletion.register(
                REPO_ROOT / "oss-ecosystem" / "capabilities" / "_probe.yaml",
                reason="注入违规探针，验证门禁有牙；副本已改用 tmp_path，本条为历史遗留",
            )
            probe.write_text("...")
            probe.unlink()          # 这次删除被放行，且消费掉该登记

    没有它，任何删除仓库内路径的尝试都会 ``pytest.fail`` 并打印路径与调用栈。

    登记表是**每用例独立**的（不是模块级共享 dict）：否则一个用例登记了却没删，
    残留条目会让下一个用例的登记莫名其妙地报"已被登记"。独立性本身就是护栏的一部分。
    """
    allowlist = _RepoDeletionAllowlist()
    previous = _ACTIVE_ALLOWLIST[0]
    _ACTIVE_ALLOWLIST[0] = allowlist
    try:
        yield allowlist
    finally:
        _ACTIVE_ALLOWLIST[0] = previous
    # finalize 只做**检查**，清空由 _entries 的实例生命周期保证。
    allowlist.finalize()


@pytest.fixture(autouse=True)
def _record_current_test(request):
    """把当前用例的 nodeid 记进护栏的全局，供删除拦截信息点名。"""
    previous = _CURRENT_NODEID["nodeid"]
    _CURRENT_NODEID["nodeid"] = request.node.nodeid
    yield
    _CURRENT_NODEID["nodeid"] = previous


@pytest.fixture(scope="session", autouse=True)
def _forbid_deleting_repository_files(tmp_path_factory):
    """拦截 os.remove / os.unlink / os.rmdir / pathlib.Path.unlink/rmdir /
    shutil.rmtree 对归属无法确认的路径的删除（fail-closed）。

    判据与设计理由见本文件上方"Guard: tests must not delete files in the work
    tree"注释块（含 2026-10-04 那次 28 failed + 16 errors 的完整因果链）。

    为什么必须连 ``pathlib.Path.unlink`` 一起拦（实测踩到的坑）
    --------------------------------------------------------
    只 patch ``os.unlink`` **不够**。本机（CodeBuddy CLI）的 ``sitecustomize.py``
    shim 在导入期就重绑了 ``pathlib.Path.unlink = _safe_path_unlink``，而该函数在
    放行分支里直连原生实现 ``_orig_path_unlink``，**不经过** ``os.unlink``。
    于是 ``Path(...).unlink()`` 可以从 ``os.unlink`` 的补丁下方溜过去，护栏对它
    完全失明——而仓库里现役的测试恰恰大量用 ``Path.unlink()``
    （``tests/test_oss_ecosystem_entries.py:163``、``tests/test_knowledge_memory.py:48``）。
    这是本护栏第一版实测漏掉的洞，由 ``tests/test_cwd_delete_guard.py`` 的
    ``test_path_unlink_is_also_guarded`` 钉住。
    同理 ``Path.rmdir`` 与 ``shutil.rmtree`` 都在重绑之列，一并拦。

    豁免：``allow_repo_deletion`` 显式登记 + 必填原因 + 一次性消费 + 腐化检测。
    """
    import pathlib as _guard_pathlib

    originals = {
        "os.remove": _guard_os.remove,
        "os.unlink": _guard_os.unlink,
        "os.rmdir": _guard_os.rmdir,
        "pathlib.Path.unlink": _guard_pathlib.Path.unlink,
        "pathlib.Path.rmdir": _guard_pathlib.Path.rmdir,
        "shutil.rmtree": _guard_shutil.rmtree,
    }

    def _declared(p):
        return any(_is_under(p, root) for root in _DECLARED_SCRATCH_ROOTS)

    def _scratch(p):
        return _is_under(p, _TEMP_ROOT) or _declared(p)

    def _check(kind, path):
        if getattr(_guard_state, "depth", 0):
            # 同一次已授权删除的内层路由（Path.unlink→os.unlink、rmtree 子项）：
            # 外层包装已完成校验/消费登记，内层直通，避免一次删除被记两笔账。
            return
        # 目录项与最终目标都要看：删除作用在目录项上，但链接可能把"安全路径"
        # 指向仓库内，或把"仓库内路径"指向外部。任一侧越界都按越界处理。
        lexical = _norm_lexical(path)
        resolved = lexical.resolve()
        in_repo = _is_under(lexical, REPO_ROOT) or _is_under(resolved, REPO_ROOT)

        if in_repo:
            # 显式声明的临时根优先（例如 --basetemp 落在工作树内）：那里的内容
            # 是 pytest 自己管理的，不是仓库资产。仅凭"在 temp 根下"不够。
            if _declared(lexical) and _declared(resolved):
                return
            allowlist = _ACTIVE_ALLOWLIST[0]
            entry = allowlist.lookup(resolved)
            if entry is not None and not entry["consumed"]:
                allowlist.consume(resolved)
                return
            _guard_violation(
                kind, lexical, resolved, in_repo=True, registered=entry
            )

        # 仓库之外：只有两侧都在声明的临时根内才放行；否则归属无法确认 → 拒绝。
        if _scratch(lexical) and _scratch(resolved):
            return
        # ci38/ci39: unlinking a scratch symlink to /dev/null
        # (marker test) removes only the link. Any other
        # outside-scratch target keeps the fail-closed refusal:
        # both sides must carry ownership.
        if kind in ("os.unlink", "os.remove",
                    "pathlib.Path.unlink") \
                and _scratch(lexical) and lexical.is_symlink() \
                and resolved == _GuardPath("/dev/null"):
            return
        # multiprocessing 共享内存 arena 的自有清理（2026-12-25 ci-dc，
        # CI 51802115208 golden 跨进程锁用例）：CPython heap.Arena 在
        # /dev/shm 建 ``pym-<pid>-<随机>`` 后立即 os.unlink 名字（fd
        # 保留），Barrier/Event 首次创建即触发。名字里的 pid 必须等于
        # 本进程 pid 且解析后与目录项完全一致（无链接跳转）才放行——
        # 这是可证明的自有产物；他人 pid 的 pym-* 仍按归属不明拒绝。
        if kind in ("os.unlink", "os.remove", "pathlib.Path.unlink") \
                and lexical == resolved \
                and lexical.parent == _GuardPath("/dev/shm") \
                and _guard_re.fullmatch(
                    r"pym-%d-[A-Za-z0-9_]+" % _guard_os.getpid(),
                    lexical.name):
            return
        _guard_violation(kind, lexical, resolved, in_repo=False)

    def _call_original(fn, *args, **kwargs):
        """调用被包装的原生实现；期间深度加一，内层路由（见 _guard_state）直通。"""
        _guard_state.depth = getattr(_guard_state, "depth", 0) + 1
        try:
            return fn(*args, **kwargs)
        finally:
            _guard_state.depth -= 1

    def guarded_remove(path, *args, **kwargs):
        if kwargs.get("dir_fd") is None and not args:
            _check("os.remove", path)
        return _call_original(originals["os.remove"], path, *args, **kwargs)

    def guarded_unlink(path, *args, **kwargs):
        if kwargs.get("dir_fd") is None and not args:
            _check("os.unlink", path)
        return _call_original(originals["os.unlink"], path, *args, **kwargs)

    def guarded_rmdir(path, *args, **kwargs):
        # os.rmdir 是旧版护栏漏掉的删除接口：Path.rmdir 被拦住了，裸 os.rmdir
        # 没有，一个空仓库目录可以被它悄悄删掉。
        if kwargs.get("dir_fd") is None and not args:
            _check("os.rmdir", path)
        return _call_original(originals["os.rmdir"], path, *args, **kwargs)

    def guarded_path_unlink(self, missing_ok=False):
        _check("pathlib.Path.unlink", self)
        return _call_original(
            originals["pathlib.Path.unlink"], self, missing_ok=missing_ok
        )

    def guarded_path_rmdir(self):
        _check("pathlib.Path.rmdir", self)
        return _call_original(originals["pathlib.Path.rmdir"], self)

    def guarded_rmtree(path, *args, **kwargs):
        # rmtree 只接受路径参数（无 dir_fd），无条件校验。
        _check("shutil.rmtree", path)
        return _call_original(originals["shutil.rmtree"], path, *args, **kwargs)

    _guard_os.remove = guarded_remove
    _guard_os.unlink = guarded_unlink
    _guard_os.rmdir = guarded_rmdir
    _guard_shutil.rmtree = guarded_rmtree
    _guard_pathlib.Path.unlink = guarded_path_unlink
    _guard_pathlib.Path.rmdir = guarded_path_rmdir
    # --basetemp 是运行者**显式声明**的临时根，登记为"有主"区。
    # 必须赶在访问 tmp_path_factory.basetemp 之前登记：该属性首次求值时会
    # rm_rf 旧 basetemp，若旧目录恰在仓库内，迟一步登记就会触发护栏拒绝。
    _DECLARED_SCRATCH_ROOTS.clear()
    given = getattr(tmp_path_factory, "_given_basetemp", None)
    if given is not None:
        _register_scratch_root(given)
    basetemp = getattr(tmp_path_factory, "basetemp", None)
    if basetemp is not None:
        _register_scratch_root(basetemp)
    try:
        yield
    finally:
        _guard_os.remove = originals["os.remove"]
        _guard_os.unlink = originals["os.unlink"]
        _guard_os.rmdir = originals["os.rmdir"]
        _guard_shutil.rmtree = originals["shutil.rmtree"]
        _guard_pathlib.Path.unlink = originals["pathlib.Path.unlink"]
        _guard_pathlib.Path.rmdir = originals["pathlib.Path.rmdir"]
        _DECLARED_SCRATCH_ROOTS.clear()


# ==================== Console auth (bearer token) ====================


@pytest.fixture
def auth_headers():
    """A real bearer token, exactly what the console carries after login.

    Since the auth gate was added to ``include_router`` (chat / dashboard /
    roster / profile / knowledge), those endpoints answer 401 without one. Test
    clients that exercise their *behaviour* -- not their access control -- pass
    these headers as a default; tests that assert the 401 itself simply omit
    them (see ``tests/test_gateway_auth.py``).

    Minted through the same ``get_jwt_handler()`` the gateway validates with, so
    this exercises the real signature check rather than stubbing it out.
    """
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


# ==================== Test Path Configuration ====================

# Ensure test output directories exist
import os
from pathlib import Path

OUTPUT_DIRS = [
    "tests/output",
    "tests/output/coverage_html",
    "tests/data",
    "tests/fixtures",
]

for dir_path in OUTPUT_DIRS:
    Path(dir_path).mkdir(parents=True, exist_ok=True)


@pytest.fixture(autouse=True)
def _isolate_model_config_per_test(tmp_path_factory, monkeypatch):
    """隔离模型配置中心（SQLite + 加密密钥）到每个用例独占的临时目录。

    模型管理是新增能力：默认库路径是仓库下的 ``data/model_registry.sqlite3``。
    本机真实添加过模型后，如果测试直接读默认路径，全量测试会被本机配置
    "污染"（例如聊天用例拿到真实云端 provider）。同理，加密 key 也绝不能
    在跑测试时落到仓库 ``data/`` 里 —— 这里显式用固定测试口令，避免生成密钥文件。
    """
    import src.ai.model_config as model_config_module

    base = tmp_path_factory.mktemp("lh_model_config")
    monkeypatch.setenv(
        model_config_module.MODEL_CONFIG_DB_ENV, str(base / "model_registry.sqlite3")
    )
    monkeypatch.setenv(model_config_module.MODEL_CONFIG_KEY_ENV, "pytest-model-config-key")
    monkeypatch.setenv(
        model_config_module.MODEL_CONFIG_KEY_FILE_ENV, str(base / "model_config.key")
    )
    # 旧 .env 迁移是"首次启动"行为：测试默认关闭，避免仓库 .env 里的
    # AI_PROVIDER_* 被搬进每个临时库、污染"空注册表"断言；迁移本身有独立用例。
    monkeypatch.setenv(model_config_module.MODEL_CONFIG_MIGRATE_ENV, "0")
    model_config_module.reset_model_config_store()
    yield
    model_config_module.reset_model_config_store()


@pytest.fixture(autouse=True)
def _reset_rate_limiter_singleton():
    """复位进程级限流单例，隔离「前一个用例把桶打空」的跨用例污染。

    ``RateLimitMiddleware`` 走的是 ``get_rate_limiter()`` 的**模块级单例**
    （src/gateway/rate_limiter.py:333），桶按 token / 来源 IP 共享且容量有限。
    全量跑时，前面的批量请求会把某个 token 的桶打空；随后 ``/v1/dashboard``、
    ``/v1/roster`` 等受保护路径的请求就会拿到 429「请求过于频繁」。

    run 42283620800 的 3.12 腿就是这样红的（5 个 provider 诚实面用例全 429），
    而 3.11 腿只是恰好错开了 60 秒的补桶窗口 —— 同一份代码、两条腿一绿一红，
    根因是用例间共享状态，不是被测代码本身。限流用例在**单个用例内部**连续
    请求，逐用例复位不影响它们真正要验证的行为。
    """
    import src.gateway.rate_limiter as rate_limiter_module

    rate_limiter_module._default_limiter = None
    yield
    rate_limiter_module._default_limiter = None


@pytest.fixture(autouse=True)
def _reset_jwt_handler_singleton():
    """复位 JWT handler 单例与身份降级闩锁，隔离撤销库路径的跨用例污染。

    ``get_jwt_handler()`` 是进程级单例：首次调用时按当时的
    ``JARVIS_DATA_DIR``（conftest 逐用例指向 ``tmp_path/data``）绑定撤销库
    路径，之后永不重解析。只要那个 tmp 目录被删（验收全量跑用
    ``tmp_path_retention_policy=failed`` 只保留失败用例的目录，通过用例的
    目录即删），后续**每个**带 token 的请求都会在撤销库 ``contains()`` 连不上
    文件 → ``IdentityStoreUnavailable`` → 中间件统一 503
    ``IDENTITY_UNAVAILABLE``，整进程级联（2026-12-15 V1.0 验收 700 failed
    中约 650 例即此链；同文件去掉 retention 参数单跑全绿，实证在案）。

    与上面一串单例隔离同构，但复位条件收窄为「撤销库父目录已消失」：
    无条件逐用例复位会换掉签名密钥，误伤 module 级 fixture 预铸的令牌
    （``test_p10_real_job_e2e`` 的 module client token 即因此 401）。
    父目录还在时 handler 原样保留（令牌照常验、撤销照常读）；目录已被
    retention 删掉时才戳回 ``None``，让本用例按自己的数据目录重建。
    同时清身份校验降级闩锁（``_identity_degraded`` / 连续超时计数），
    免得某个用例故意打出的降级泄漏给后续用例。生产语义不变：撤销库
    读不出仍 fail-closed 503，这里只是不让测试继承已删除的临时目录。
    """
    import os

    import src.gateway.rate_limiter as rate_limiter_module
    import src.security.jwt_handler as jwt_module

    def _reset() -> None:
        handler = jwt_module._default_handler
        if handler is not None:
            store = getattr(handler, "_revocations", None)
            path = getattr(store, "path", None)
            stale = bool(
                path and not os.path.isdir(
                    os.path.dirname(os.path.abspath(path))))
            if not stale:
                # ci40266 (items 9-11): a handler recreated under a
                # previous test's monkeypatched/unreadable secret
                # (random per-process key) persisted after env
                # restore, so tokens minted under the pinned env
                # secret (module fixtures, login) failed validation
                # with AUTH_TOKEN_INVALID in later tests. Reset when
                # the handler config is invalid or its HS secret no
                # longer matches the pinned env secret; a matching
                # handler (module-fixture tokens) is untouched.
                try:
                    handler._cfg()
                except Exception:
                    stale = True
                else:
                    env_secret = (
                        os.environ.get(jwt_module.JWT_SECRET_ENV)
                        or next(
                            (os.environ[name]
                             for name in jwt_module.JWT_SECRET_ENV_ALIASES
                             if os.environ.get(name)), None))
                    snapshot = handler.__dict__.get("_judged_config")
                    if env_secret and type(snapshot) is tuple \
                            and len(snapshot) == 11 \
                            and str(snapshot[0]).startswith("HS") \
                            and snapshot[8] != env_secret.encode():
                        stale = True
            if stale:
                jwt_module._default_handler = None
        with rate_limiter_module._lane_state_lock:
            rate_limiter_module._identity_degraded = False
            rate_limiter_module._consecutive_identity_timeouts = 0

    _reset()
    yield
    _reset()


@pytest.fixture(autouse=True)
def _isolate_knowledge_vector_store(tmp_path, monkeypatch):
    """隔离知识库向量库到每个用例独占的临时文件，并复位进程级单例。"""
    import src.knowledge.documents as knowledge_documents
    import src.knowledge.vector_store as vector_store_module

    monkeypatch.setenv(
        vector_store_module.KNOWLEDGE_DB_ENV,
        str(tmp_path / "knowledge_vectors.sqlite3"),
    )
    vector_store_module.reset_vector_store()
    knowledge_documents.reset_knowledge_service()
    yield
    vector_store_module.reset_vector_store()
    knowledge_documents.reset_knowledge_service()


@pytest.fixture(scope="session", autouse=True)
def _reap_localappdata_test_copies():
    """兜底清理测试期间新造在 ``%LOCALAPPDATA%\\Jarvis`` 下的数据目录副本。

    这些 ``data.after-smoke-*`` / ``data.bak-*`` 目录是整目录复制出来的数据，
    里面可能同时含凭据库、身份库与模型主密钥。测试不应该把这类明文留在
    用户目录里。这里只在**本次会话新出现**的目录上动手（预先存在的残留交给
    ``scripts/cleanup_localappdata_test_leftovers.py``，它要求人工确认），
    并且逐目录登记为临时根，确保与删除护栏的判定一致。
    """
    import os
    import shutil

    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) / "Jarvis" if base else None
    before: set = set()
    if root is not None and root.is_dir():
        before = {p.name for p in root.iterdir() if p.is_dir()}

    yield

    if root is None or not root.is_dir():
        return
    prefixes = ("data.after-smoke-", "data.bak-")
    for candidate in root.iterdir():
        if not candidate.is_dir() or candidate.name in before:
            continue
        if not candidate.name.startswith(prefixes):
            continue
        _register_scratch_root(candidate)
        shutil.rmtree(candidate, ignore_errors=True)


# ==================== 本地推理白名单端口上的假上游 ====================


#: 产品策略（``src/ai/net_guard.py::LOCAL_INFERENCE_PORTS``）：带 Key 的 http
#: 只放行回环 + 这四个端口。假上游若绑随机端口，用例实际证明的是"策略会拒绝
#: 随机端口"，与它声称验证的行为相反——所以这里只在白名单里取端口，
#: 产品策略一字不动。
_LOOPBACK_INFERENCE_PORTS = (11434, 1234, 8000, 8080)
_LOOPBACK_LEASES: dict = {}
_LOOPBACK_LOCK = _guard_threading.Lock()


def _loopback_port_is_listening(port: int) -> bool:
    """端口上已经有进程在监听吗（例如本机真开着 Ollama / LM Studio）。"""
    import socket as _socket

    try:
        with _socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def _bind_loopback_inference_port(handler_cls, label: str):
    """在 11434/1234/8000/8080 里挑一个空闲端口起假上游。

    占用处理与 ``scripts/acceptance/local_attack_surface_e2e.py`` 一致：

    * 本进程内已被其它用例占用 → 换下一个（占用表由 ``_LOOPBACK_LOCK`` 保护）；
    * 被本机其它进程监听（真的有 Ollama 在跑）→ 换下一个，绝不抢占；
    * 四个都不可用 → 抛 ``RuntimeError`` 并说明原因，绝不静默退回随机端口
      ——那会把用例外面的策略拒绝误当成被测行为，变成"永远红"或"永远绿"。
    """
    from http.server import ThreadingHTTPServer as _ThreadingHTTPServer

    problems = []
    with _LOOPBACK_LOCK:
        for port in _LOOPBACK_INFERENCE_PORTS:
            holder = _LOOPBACK_LEASES.get(port)
            if holder:
                problems.append(f"{port}：被本进程的 {holder} 占用")
                continue
            if _loopback_port_is_listening(port):
                problems.append(f"{port}：已被本机其它进程监听")
                continue
            try:
                httpd = _ThreadingHTTPServer(("127.0.0.1", port), handler_cls)
            except OSError as exc:
                reason = getattr(exc, "strerror", None) or str(exc)
                problems.append(f"{port}：绑定失败 {reason}")
                continue
            httpd.daemon_threads = True
            _LOOPBACK_LEASES[port] = label
            return httpd, port
    raise RuntimeError(
        "白名单端口 11434/1234/8000/8080 全部不可用，无法在不动产品策略的前提下"
        "验证本机推理端点：" + "；".join(problems) + "。请释放端口后重跑"
        "（`netstat -ano | findstr \":11434\"` 可查 PID）。"
    )


@pytest.fixture
def loopback_inference_server():
    """在本地推理白名单端口上起假上游；退出时自动关停并释放端口。

    用法：``with loopback_inference_server(_Handler, "label") as server:``，
    ``server.server_address[1]`` 就是白名单内的真实端口。
    """
    import contextlib as _contextlib

    @_contextlib.contextmanager
    def _serve(handler_cls, label: str = "stub"):
        httpd, port = _bind_loopback_inference_port(handler_cls, label)
        thread = _guard_threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield httpd
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)
            with _LOOPBACK_LOCK:
                if _LOOPBACK_LEASES.get(port) == label:
                    del _LOOPBACK_LEASES[port]

    return _serve


# ==================== Tailscale 探针隔离 ====================

#: 会话隔离钉死前的真探针函数（module, attr) -> 原函数。
#: 带 ``fake_tailscale_cli`` marker 的用例以假 CLI 注入
#: ``shutil.which`` 真跑入口函数，须先恢复真函数——否则
#: glc/sj 入口恒读隔离空值，假 CLI 断言永红
#: （CI 53184780013 test_tailscale_probe_only_cgnat）。
_TAILSCALE_PROBE_ORIGINALS = {}


@pytest.fixture(scope="session", autouse=True)
def _isolate_tailscale_probe():
    """会话级隔离：任何测试都不得执行真实的本机 Tailscale IP 探测。

    根因（2026-12-09 testshard 全量跑，权限请求
    ``connector-attempt-1f81e85e...``“show this device's Tailscale IP
    addresses”）：三处产品代码会跑 ``tailscale ip``（只读本地状态）或枚举
    网卡找 ``100.64.0.0/10``——
    ``scripts/gen_local_cert.py::tailscale_ipv4_addresses``（证书 SAN）、
    ``src/gateway/remote_access.py::tailscale_ipv4_addresses``（网关对外绑定时
    的 Host 白名单，见 ``main._lan_ipv4_addresses``）、
    ``scripts/start_jarvis.py::_tailscale_ipv4``（``--remote-mode tailscale``
    时的控制台展示）。本机 ``/opt/hatch/bin/tailscale`` 在位时
    ``shutil.which("tailscale")`` 能找到它，测试一旦走到这些入口就会向设备
    要真实 Tailscale IP。

    本 fixture 把三处探针在整个测试会话内钉死为空（网关/启动器侧返回空列表
    / None，即“未检测到”，与产品代码自身的降级语义一致；证书侧的默认空值
    由 ``tests/test_gen_local_cert.py`` 的模块级 fixture 再覆写为固定假 IP
    ``100.64.0.1``，以便继续覆盖“SAN 补 Tailscale IP”分支）。

    为什么不需要真 IP：测试断言的只是“地址被正确拼进白名单 / SAN / 展示
    行”这类形状与分支行为，任意合规 IP 都能覆盖；真实设备 IP 与被测逻辑
    无关，且测试无权向设备索要。产品代码本身不改——生产环境仍按原逻辑探测。
    """
    from unittest import mock

    import scripts.gen_local_cert as gen_local_cert_module
    import src.gateway.remote_access as remote_access_module

    _TAILSCALE_PROBE_ORIGINALS[
        (remote_access_module, "tailscale_ipv4_addresses")
    ] = remote_access_module.tailscale_ipv4_addresses
    _TAILSCALE_PROBE_ORIGINALS[
        (gen_local_cert_module, "tailscale_ipv4_addresses")
    ] = gen_local_cert_module.tailscale_ipv4_addresses
    patchers = [
        mock.patch.object(
            remote_access_module, "tailscale_ipv4_addresses", return_value=[]
        ),
        mock.patch.object(
            gen_local_cert_module, "tailscale_ipv4_addresses", return_value=[]
        ),
    ]
    try:
        import scripts.start_jarvis as start_jarvis_module
    except ModuleNotFoundError:
        start_jarvis_module = None  # 启动器已删，探针随之不存在
    if start_jarvis_module is not None:
        _TAILSCALE_PROBE_ORIGINALS[
            (start_jarvis_module, "_tailscale_ipv4")
        ] = start_jarvis_module._tailscale_ipv4
        patchers.append(mock.patch.object(
            start_jarvis_module, "_tailscale_ipv4", return_value=None))
    for patcher in patchers:
        patcher.start()
    yield
    for patcher in reversed(patchers):
        patcher.stop()


@pytest.fixture(autouse=True)
def _restore_tailscale_probe_for_fake_cli(request, monkeypatch):
    """``fake_tailscale_cli`` 用例恢复真探针入口（假 CLI 注入）。

    这类用例自己把 ``shutil.which`` 钉到假 tailscale 脚本，
    真入口只会跑假 CLI、永不触真实设备；隔离空值只会让
    入口断言恒红。monkeypatch teardown 自动恢复隔离空值。
    """
    if request.node.get_closest_marker("fake_tailscale_cli") is None:
        yield
        return
    for (module, attr), original in _TAILSCALE_PROBE_ORIGINALS.items():
        monkeypatch.setattr(module, attr, original)
    yield


# ==================== Export ====================

__all__ = [
    "pytest_configure",
    "pytest_collection_modifyitems", 
    "pytest_runtest_setup",
    "pytest_addoption",
    "loopback_inference_server",
]

@pytest.fixture(autouse=True)
def _avatar_presentation_ts_core(monkeypatch):
    """Avatar presentation judgement sole authority is the TS core
    (dual44 A): inject the explicit one-shot test transport so
    avatar/API tests judge through
    sidecar/src/avatar-presentation.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.avatar_presentation as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _update_channel_ts_core(monkeypatch):
    """Update channel judgement sole authority is the TS core
    (dual45 A): inject the explicit one-shot test transport so
    upgrade tests judge through sidecar/src/update-channel.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.update_channel as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _update_policy_ts_core(monkeypatch):
    """Update policy judgement sole authority is the TS core
    (dual46 A): inject the explicit one-shot test transport so
    upgrade tests judge through sidecar/src/update-policy.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.update_policy as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _release_record_ts_core(monkeypatch):
    """Release record judgement sole authority is the TS core
    (dual47 A): inject the explicit one-shot test transport so
    upgrade tests judge through sidecar/src/release-record.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.release_record as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _compat_matrix_ts_core(monkeypatch):
    """Compat matrix judgement sole authority is the TS core
    (dual48 A): inject the explicit one-shot test transport so
    upgrade tests judge through sidecar/src/compat-matrix.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.compat_matrix as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _support_ticket_ts_core(monkeypatch):
    """Support ticket judgement sole authority is the TS core
    (dual49 A): inject the explicit one-shot test transport so
    support tests judge through sidecar/src/support-ticket.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.support_ticket as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _plugin_migration_ts_core(monkeypatch):
    """Plugin migration judgement sole authority is the TS core
    (dual50 A): inject the explicit one-shot test transport so
    plugin migration tests judge through
    sidecar/src/plugin-migration.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.plugin_migration as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _twa_status_ts_core(monkeypatch):
    """TWA status judgement sole authority is the TS core
    (dual51 A): inject the explicit one-shot test transport so
    TWA status tests judge through sidecar/src/twa-status.ts,
    never a Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.twa_status as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _voice_settings_ts_core(monkeypatch):
    """Voice settings judgement sole authority is the TS core
    (dual52 A): inject the explicit one-shot test transport so
    voice settings tests judge through
    sidecar/src/voice-settings.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.voice_settings as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _goal_notify_ts_core(monkeypatch):
    """Goal notify judgement sole authority is the TS core
    (dual53 A): inject the explicit one-shot test transport so
    goal notify tests judge through
    sidecar/src/goal-notify.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.goal_notify as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _push_ledger_ts_core(monkeypatch):
    """Push ledger judgement sole authority is the TS core
    (dual54 A): inject the explicit one-shot test transport so
    push ledger tests judge through
    sidecar/src/push-ledger.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.push_ledger as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _backend_d_status_ts_core(monkeypatch):
    """Backend-D status judgement sole authority is the TS core
    (dual55 A): inject the explicit one-shot test transport so
    backend-d tests judge through
    sidecar/src/backend-d-status.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.backend_d_status as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ops_overview_ts_core(monkeypatch):
    """Ops overview judgement sole authority is the TS core
    (dual56 A): inject the explicit one-shot test transport so
    layer0/inbox tests judge through
    sidecar/src/ops-overview.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ops_overview as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _daily_summary_ts_core(monkeypatch):
    """Daily summary judgement sole authority is the TS core
    (dual57 A): inject the explicit one-shot test transport so
    daily summary tests judge through
    sidecar/src/daily-summary.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.daily_summary as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _balance_alerts_ts_core(monkeypatch):
    """Balance alerts judgement sole authority is the TS core
    (dual58 A): inject the explicit one-shot test transport so
    balance alert tests judge through
    sidecar/src/balance-alerts.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.balance_alerts as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _search_fusion_ts_core(monkeypatch):
    """Search fusion judgement sole authority is the TS core
    (dual59 A): inject the explicit one-shot test transport so
    hybrid-search fusion tests judge through
    sidecar/src/search-fusion.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.search_fusion as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _evidence_chain_ts_core(monkeypatch):
    """Evidence chain judgement sole authority is the TS core
    (dual60 A): inject the explicit one-shot test transport so
    evidence tests judge through
    sidecar/src/evidence-chain.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.evidence_chain as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _dashboard_analytics_ts_core(monkeypatch):
    """Dashboard analytics judgement sole authority is the TS core
    (dual61 A): inject the explicit one-shot test transport so
    dashboard tests judge through
    sidecar/src/dashboard-analytics.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.dashboard_analytics as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _usage_grouping_ts_core(monkeypatch):
    """Usage grouping judgement sole authority is the TS core
    (dual62 A): inject the explicit one-shot test transport so
    usage tests judge through
    sidecar/src/usage-grouping.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.usage_grouping as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _ledger_drilldown_ts_core(monkeypatch):
    """Ledger drilldown judgement sole authority is the TS core
    (dual63 A): inject the explicit one-shot test transport so
    ops drilldown tests judge through
    sidecar/src/ledger-drilldown.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ledger_drilldown as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _ops_activity_ts_core(monkeypatch):
    """Ops activity judgement sole authority is the TS core
    (dual64 A): inject the explicit one-shot test transport so
    ops observe/replay tests judge through
    sidecar/src/ops-activity.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ops_activity as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _ops_guard_ts_core(monkeypatch):
    """Ops guard judgement sole authority is the TS core
    (dual65 A): inject the explicit one-shot test transport so
    ops owner-clean/export/batch tests judge through
    sidecar/src/ops-guard.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ops_guard as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _ops_fleet_ts_core(monkeypatch):
    """Ops fleet judgement sole authority is the TS core
    (dual66 A): inject the explicit one-shot test transport so
    ops fleet-view tests judge through
    sidecar/src/ops-fleet.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ops_fleet as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _rss_status_ts_core(monkeypatch):
    """RSS view judgement sole authority is the TS core
    (dual67 A): inject the explicit one-shot test transport so
    RSS entries/status tests judge through
    sidecar/src/rss-status.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.rss_status as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _connectivity_status_ts_core(monkeypatch):
    """Connectivity judgement sole authority is the TS core
    (dual68 A): inject the explicit one-shot test transport so
    connectivity probe/monitor tests judge through
    sidecar/src/connectivity-status.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.connectivity_status as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _reasoning_params_ts_core(monkeypatch):
    """Reasoning params judgement sole authority is the TS core
    (dual69 A): inject the explicit one-shot test transport so
    reasoning-params/provider tests judge through
    sidecar/src/reasoning-params.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.reasoning_params as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _model_pick_ts_core(monkeypatch):
    """Model pick judgement sole authority is the TS core
    (dual70 A): inject the explicit one-shot test transport so
    auto-pick tests judge through
    sidecar/src/model-pick.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.model_pick as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _routing_quality_ts_core(monkeypatch):
    """Routing quality judgement sole authority is the TS core
    (dual71 A): inject the explicit one-shot test transport so
    routing-quality tests judge through
    sidecar/src/routing-quality.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.routing_quality as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _verification_verdict_ts_core(monkeypatch):
    """Verification verdict judgement sole authority is the TS core
    (dual72 A): inject the explicit one-shot test transport so
    verification tests judge through
    sidecar/src/verification-verdict.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.verification_verdict as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _roster_payload_ts_core(monkeypatch):
    """Roster payload judgement sole authority is the TS core
    (dual73 A): inject the explicit one-shot test transport so
    roster tests judge through
    sidecar/src/roster-payload.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.roster_payload as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _local_model_ts_core(monkeypatch):
    """Local model judgement sole authority is the TS core
    (dual74 A): inject the explicit one-shot test transport so
    local-model tests judge through
    sidecar/src/local-model.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.local_model as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _status_render_ts_core(monkeypatch):
    """Status render judgement sole authority is the TS core
    (dual75 A): inject the explicit one-shot test transport so
    status-render tests judge through
    sidecar/src/status-render.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.status_render as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _health_judgement_ts_core(monkeypatch):
    """Health judgement sole authority is the TS core
    (dual76 A): inject the explicit one-shot test transport so
    health tests judge through
    sidecar/src/health-judgement.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.health_judgement as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _benchmark_judgement_ts_core(monkeypatch):
    """Benchmark judgement sole authority is the TS core
    (dual77 A): inject the explicit one-shot test transport so
    benchmark tests judge through
    sidecar/src/benchmark-judgement.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.benchmark_judgement as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _layout_ratios_ts_core(monkeypatch):
    """Layout ratios sole authority is the TS core
    (dual78 A): inject the explicit one-shot test transport so
    layout tests judge through
    sidecar/src/layout-ratios.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.layout_ratios as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _knowledge_gate_ts_core(monkeypatch):
    """Knowledge gate sole authority is the TS core
    (dual79 A): inject the explicit one-shot test transport so
    knowledge-context tests judge through
    sidecar/src/knowledge-gate.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.knowledge_gate as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _verification_checklist_ts_core(monkeypatch):
    """Verification checklist sole authority is the TS core
    (dual80 A): inject the explicit one-shot test transport so
    verification tests judge through
    sidecar/src/verification-checklist.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.verification_checklist as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _delegation_registry_ts_core(monkeypatch):
    """Delegation registry sole authority is the TS core
    (dual81 A): inject the explicit one-shot test transport so
    delegation tests judge through
    sidecar/src/delegation-registry.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.delegation_registry as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _golden_gate_ts_core(monkeypatch):
    """Golden gate sole authority is the TS core
    (dual82 A): inject the explicit one-shot test transport so
    golden gate tests judge through
    sidecar/src/golden-gate.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.golden_gate as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _alert_rule_ts_core(monkeypatch):
    """Alert rule sole authority is the TS core
    (dual83 A): inject the explicit one-shot test transport so
    alert tests judge through
    sidecar/src/alert-rule.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.alert_rule as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _deletion_proof_ts_core(monkeypatch):
    """Deletion proof sole authority is the TS core
    (dual84 A): inject the explicit one-shot test transport so
    deletion proof tests judge through
    sidecar/src/deletion-proof.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.deletion_proof as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _selfupgrade_state_ts_core(monkeypatch):
    """Self-upgrade state sole authority is the TS core
    (dual86 A): inject the explicit one-shot test transport so
    self-upgrade state tests judge through
    sidecar/src/selfupgrade-state.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.selfupgrade_state as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _backup_retention_ts_core(monkeypatch):
    """Backup retention sole authority is the TS core
    (dual87 A): inject the explicit one-shot test transport so
    backup retention tests judge through
    sidecar/src/backup-retention.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.backup_retention as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _decision_twin_ts_core(monkeypatch):
    """Decision twin sole authority is the TS core
    (dual88 A): inject the explicit one-shot test transport so
    decision twin tests judge through
    sidecar/src/decision-twin.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.decision_twin as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _working_memory_ts_core(monkeypatch):
    """Working memory sole authority is the TS core
    (dual89 A): inject the explicit one-shot test transport so
    working memory tests judge through
    sidecar/src/working-memory.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.working_memory as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _golden_regression_ts_core(monkeypatch):
    """Golden regression sole authority is the TS core
    (dual90 A): inject the explicit one-shot test transport so
    golden regression tests judge through
    sidecar/src/golden-regression.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.golden_regression as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _model_discovery_ts_core(monkeypatch):
    """Model discovery sole authority is the TS core
    (dual91 A): inject the explicit one-shot test transport so
    model discovery tests judge through
    sidecar/src/model-discovery.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.model_discovery as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _separation_audit_ts_core(monkeypatch):
    """Separation audit sole authority is the TS core
    (dual92 A): inject the explicit one-shot test transport so
    separation tests judge through
    sidecar/src/separation-audit.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.separation_audit as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _console_contract_ts_core(monkeypatch):
    """Console contract sole authority is the TS core
    (dual93 A): inject the explicit one-shot test transport so
    console contract tests judge through
    sidecar/src/console-contract.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.console_contract as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _selfmod_evidence_ts_core(monkeypatch):
    """Selfmod evidence sole authority is the TS core
    (dual94 A): inject the explicit one-shot test transport so
    evidence tests judge through
    sidecar/src/selfmod-evidence.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.selfmod_evidence as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _subtitle_segments_ts_core(monkeypatch):
    """Subtitle segments sole authority is the TS core
    (dual95 A): inject the explicit one-shot test transport so
    subtitle tests judge through
    sidecar/src/subtitle-segments.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.subtitle_segments as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _safe_name_ts_core(monkeypatch):
    """Safe name sole authority is the TS core
    (dual96 A): inject the explicit one-shot test transport so
    export file-name tests judge through
    sidecar/src/safe-name.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.safe_name as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _notify_shorten_ts_core(monkeypatch):
    """Notify shorten sole authority is the TS core
    (dual97 A): inject the explicit one-shot test transport so
    notification text tests judge through
    sidecar/src/notify-shorten.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.notify_shorten as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _briefing_speech_ts_core(monkeypatch):
    """Briefing speech sole authority is the TS core
    (dual98 A): inject the explicit one-shot test transport so
    briefing speech tests judge through
    sidecar/src/briefing-speech.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.briefing_speech as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _utf16_slice_ts_core(monkeypatch):
    """Utf16 slice sole authority is the TS core
    (dual99 A): inject the explicit one-shot test transport so
    utf16 slice tests judge through
    sidecar/src/utf16-slice.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.utf16_slice as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _assignment_select_ts_core(monkeypatch):
    """Assignment select sole authority is the TS core
    (dual100 A): inject the explicit one-shot test transport so
    assignment select tests judge through
    sidecar/src/assignment-select.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.assignment_select as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _aggregate_result_ts_core(monkeypatch):
    """Aggregate result sole authority is the TS core
    (dual101 A): inject the explicit one-shot test transport so
    aggregate tests judge through
    sidecar/src/aggregate-result.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.aggregate_result as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_usage_ts_core(monkeypatch):
    """Skill usage sole authority is the TS core
    (dual102 A): inject the explicit one-shot test transport so
    usage tests judge through
    sidecar/src/skill-usage.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_usage as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_manifest_ts_core(monkeypatch):
    """Skill manifest sole authority is the TS core
    (dual103 A): inject the explicit one-shot test transport so
    manifest tests judge through
    sidecar/src/skill-manifest.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_manifest as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _economy_billing_ts_core(monkeypatch):
    """Economy billing sole authority is the TS core
    (dual104 A): inject the explicit resident test transport
    (production is the resident sidecar; ledger reports
    price thousands of rows, one-shot spawns would blow
    the usage-summary latency bound in tests only) so
    economy tests judge through
    sidecar/src/economy-billing.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.economy_billing as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _usage_report_ts_core(monkeypatch):
    """Usage report sole authority is the TS core
    (dual105 A): inject the explicit one-shot test
    transport so report tests judge through
    sidecar/src/usage-report.ts, never a Python copy.
    Scoped to this core only; other cores keep their
    own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.usage_report as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _forecast_presentation_ts_core(monkeypatch):
    """Forecast presentation sole authority is the TS core
    (dual106 A): inject the explicit resident test
    transport so presentation tests judge through
    sidecar/src/forecast-presentation.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.forecast_presentation as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _scenario_defaults_ts_core(monkeypatch):
    """Scenario defaults sole authority is the TS core
    (dual107 A): inject the explicit resident test
    transport so defaults tests judge through
    sidecar/src/scenario-defaults.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.scenario_defaults as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _anomaly_thresholds_ts_core(monkeypatch):
    """Anomaly thresholds sole authority is the TS core
    (dual108 A): inject the explicit resident test
    transport so anomaly tests judge through
    sidecar/src/anomaly-thresholds.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.anomaly_thresholds as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _task_dimensions_ts_core(monkeypatch):
    """Task dimensions sole authority is the TS core
    (dual109 A): inject the explicit resident test
    transport so metrics tests judge through
    sidecar/src/task-dimensions.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.task_dimensions as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _usage_spend_ts_core(monkeypatch):
    """Usage spend sole authority is the TS core
    (dual110 A): inject the explicit resident test
    transport so metrics tests judge through
    sidecar/src/usage-spend.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.usage_spend as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _evaluation_aggregate_ts_core(monkeypatch):
    """Evaluation aggregate sole authority is the TS
    core (dual111 A): inject the explicit resident
    test transport so evaluation tests judge through
    sidecar/src/evaluation-aggregate.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.evaluation_aggregate as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _memory_sleep_ts_core(monkeypatch):
    """Memory sleep sole authority is the TS core
    (dual112 A): inject the explicit resident test
    transport so memory tests judge through
    sidecar/src/memory-sleep.ts, never a Python copy.
    Scoped to this core only; other cores keep their
    own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.memory_sleep as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _death_diagnosis_ts_core(monkeypatch):
    """Death diagnosis sole authority is the TS core
    (dual113 A): inject the explicit resident test
    transport so death-report tests judge through
    sidecar/src/death-diagnosis.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.death_diagnosis as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _teach_draft_ts_core(monkeypatch):
    """Teach draft sole authority is the TS core
    (dual114 A): inject the explicit resident test
    transport so teach tests judge through
    sidecar/src/teach-draft.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.teach_draft as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _log_cluster_ts_core(monkeypatch):
    """Log cluster sole authority is the TS core
    (dual115 A): inject the explicit resident test
    transport so log-analysis tests judge through
    sidecar/src/log-cluster.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.log_cluster as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _contract_expiry_ts_core(monkeypatch):
    """Contract expiry sole authority is the TS core
    (dual116 A): inject the explicit resident test
    transport so contract-expiry tests judge through
    sidecar/src/contract-expiry.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.contract_expiry as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _inbox_triage_ts_core(monkeypatch):
    """Inbox triage sole authority is the TS core
    (dual117 A): inject the explicit resident test
    transport so inbox-triage tests judge through
    sidecar/src/inbox-triage.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.inbox_triage as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ledger_judgement_ts_core(monkeypatch):
    """Ledger judgement sole authority is the TS core
    (dual118 A): inject the explicit resident test
    transport so ledger tests judge through
    sidecar/src/ledger-judgement.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ledger_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _document_limits_ts_core(monkeypatch):
    """Document limits judgement sole authority is the TS core
    (dual119 A): inject the explicit resident test
    transport so document tests judge through
    sidecar/src/document-limits.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.document_limits as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _mcp_preset_ts_core(monkeypatch):
    """MCP preset status judgement sole authority is the TS core
    (dual120 A): inject the explicit resident test
    transport so preset tests judge through
    sidecar/src/mcp-preset.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.mcp_preset as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _offline_status_ts_core(monkeypatch):
    """Offline status judgement sole authority is the TS core
    (dual121 A): inject the explicit resident test
    transport so offline tests judge through
    sidecar/src/offline-status.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.offline_status as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _chat_nav_ts_core(monkeypatch):
    """Chat navigation judgement sole authority is the TS core
    (dual122 A): inject the explicit resident test
    transport so chat-nav tests judge through
    sidecar/src/chat-nav.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.chat_nav as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _owner_entries_ts_core(monkeypatch):
    """Owner entries visibility judgement sole authority is
    the TS core (dual123 A): inject the explicit resident
    test transport so owner-entries tests judge through
    sidecar/src/owner-entries.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.owner_entries as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _plugin_list_ts_core(monkeypatch):
    """Plugin list visibility judgement sole authority is
    the TS core (dual124 A): inject the explicit resident
    test transport so plugin-list tests judge through
    sidecar/src/plugin-list.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.plugin_list as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _meeting_link_ts_core(monkeypatch):
    """Meeting link platform judgement sole authority is
    the TS core (dual125 A): inject the explicit resident
    test transport so meeting-link tests judge through
    sidecar/src/meeting-link.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.meeting_link as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _project_summary_ts_core(monkeypatch):
    """Project summary judgement sole authority is
    the TS core (dual126 A): inject the explicit resident
    test transport so project-summary tests judge through
    sidecar/src/project-summary.ts, never a Python copy.
    Scoped to this core only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.project_summary as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _connect_apps_summary_ts_core(monkeypatch):
    """Connect-apps summary judgement sole authority is
    the TS core (dual127 A): inject the explicit resident
    test transport so connect-apps summary tests judge
    through sidecar/src/connect-apps-summary.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.connect_apps_summary as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _employee_quality_ts_core(monkeypatch):
    """Employee quality judgement sole authority is
    the TS core (dual128 A): inject the explicit resident
    test transport so employee quality tests judge
    through sidecar/src/employee-quality.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.employee_quality as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _team_summary_ts_core(monkeypatch):
    """Team summary judgement sole authority is
    the TS core (dual129 A): inject the explicit resident
    test transport so team summary tests judge
    through sidecar/src/team-summary.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.team_summary as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _upstream_error_ts_core(monkeypatch):
    """Upstream error classification judgement sole authority is
    the TS core (dual130 A): inject the explicit resident
    test transport so provider tests judge
    through sidecar/src/upstream-error.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.upstream_error as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _file_classify_ts_core(monkeypatch):
    """File classification judgement sole authority is
    the TS core (dual131 A): inject the explicit resident
    test transport so gateway tests judge
    through sidecar/src/file-classify.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.file_classify as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _model_failure_ts_core(monkeypatch):
    """Model failure description judgement sole authority is
    the TS core (dual132 A): inject the explicit resident
    test transport so llm_support tests judge
    through sidecar/src/model-failure-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.model_failure as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _difficulty_ts_core(monkeypatch):
    """Difficulty judgement sole authority is
    the TS core (dual133 A): inject the explicit resident
    test transport so reasoned_reply tests judge
    through sidecar/src/difficulty-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.difficulty as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _perception_ts_core(monkeypatch):
    """Perception judgement sole authority is
    the TS core (dual134 A): inject the explicit resident
    test transport so perception tests judge
    through sidecar/src/perception-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.perception as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _rebuttal_ts_core(monkeypatch):
    """Rebuttal judgement sole authority is
    the TS core (dual135 A): inject the explicit resident
    test transport so reasoned_reply tests judge
    through sidecar/src/rebuttal-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.rebuttal as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _routine_config_ts_core(monkeypatch):
    """Routine config validation sole authority is
    the TS core (dual136 A): inject the explicit resident
    test transport so routines tests judge
    through sidecar/src/routine-config-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.routine_config as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _office_layout_ts_core(monkeypatch):
    """Office layout judgement sole authority is
    the TS core (dual137 A): inject the explicit resident
    test transport so company_space tests judge
    through sidecar/src/office-layout-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.office_layout as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _registry_fields_ts_core(monkeypatch):
    """Registry field judgement sole authority is
    the TS core (dual138 A): inject the explicit resident
    test transport so workbench tests judge
    through sidecar/src/registry-field-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.registry_fields as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _scenario_validation_ts_core(monkeypatch):
    """Scenario validation judgement sole authority is
    the TS core (dual139 A): inject the explicit resident
    test transport so scenario tests judge
    through sidecar/src/scenario-validation-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.scenario_validation as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _org_snapshot_ts_core(monkeypatch):
    """Org snapshot judgement sole authority is
    the TS core (dual140 A): inject the explicit resident
    test transport so org snapshot tests judge
    through sidecar/src/org-snapshot-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.org_snapshot as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _seo_structure_ts_core(monkeypatch):
    """SEO structure judgement sole authority is
    the TS core (dual141 A): inject the explicit resident
    test transport so seo tests judge
    through sidecar/src/seo-structure-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.seo_structure as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _org_template_ts_core(monkeypatch):
    """Org template judgement sole authority is
    the TS core (dual142 A): inject the explicit resident
    test transport so org template tests judge
    through sidecar/src/org-template-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.org_template as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_dependency_ts_core(monkeypatch):
    """Skill dependency judgement sole authority is
    the TS core (dual143 A): inject the explicit resident
    test transport so skill dependency tests judge
    through sidecar/src/skill-dependency-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_dependency as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_record_ts_core(monkeypatch):
    """Skill record judgement sole authority is
    the TS core (dual144 A): inject the explicit resident
    test transport so skill record tests judge
    through sidecar/src/skill-record-judgement.ts, never a
    Python copy. Scoped to this core only; other cores
    keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_record as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_draft_review_ts_core(monkeypatch):
    """Skill draft review judgement sole authority is
    the TS core (dual145 A): inject the explicit resident
    test transport so skill draft review tests judge
    through sidecar/src/skill-draft-review-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_draft_review as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _knowledge_chunk_ts_core(monkeypatch):
    """Knowledge chunk judgement sole authority is
    the TS core (dual146 A): inject the explicit resident
    test transport so knowledge chunk tests judge
    through sidecar/src/knowledge-chunk-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.knowledge_chunk as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _upgrade_file_manifest_ts_core(monkeypatch):
    """Upgrade file manifest judgement sole authority is
    the TS core (dual147 A): inject the explicit resident
    test transport so file manifest tests judge through
    sidecar/src/upgrade-file-manifest-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.upgrade_file_manifest as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _markdown_structure_ts_core(monkeypatch):
    """Markdown structure judgement sole authority is
    the TS core (dual148 A): inject the explicit resident
    test transport so markdown structure tests judge
    through sidecar/src/markdown-structure-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.markdown_structure as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _content_patrol_ts_core(monkeypatch):
    """Content patrol judgement sole authority is
    the TS core (dual149 A): inject the explicit resident
    test transport so content patrol tests judge
    through sidecar/src/content-patrol-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.content_patrol as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _deep_research_ts_core(monkeypatch):
    """Deep research judgement sole authority is
    the TS core (dual150 A): inject the explicit resident
    test transport so deep research tests judge
    through sidecar/src/deep-research-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.deep_research as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _cost_cli_ts_core(monkeypatch):
    """Cost CLI judgement sole authority is
    the TS core (dual151 A): inject the explicit resident
    test transport so cost CLI tests judge
    through sidecar/src/cost-cli-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.cost_cli as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _org_cli_ts_core(monkeypatch):
    """Org CLI judgement sole authority is
    the TS core (dual152 A): inject the explicit resident
    test transport so org CLI tests judge
    through sidecar/src/org-cli-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.org_cli as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _solution_cli_ts_core(monkeypatch):
    """Solution CLI judgement sole authority is
    the TS core (dual153 A): inject the explicit resident
    test transport so solution CLI tests judge
    through sidecar/src/solution-cli-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.solution_cli as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _reminders_cli_ts_core(monkeypatch):
    """Reminders CLI judgement sole authority is
    the TS core (dual154 A): inject the explicit resident
    test transport so reminders CLI tests judge
    through sidecar/src/reminders-cli-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.reminders_cli as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _plan_steps_ts_core(monkeypatch):
    """Plan steps validation judgement sole authority is
    the TS core (dual155 A): inject the explicit resident
    test transport so plan tests judge
    through sidecar/src/plan-steps-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.plan_steps as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _radar_ingest_ts_core(monkeypatch):
    """Radar ingest validation judgement sole authority is
    the TS core (dual156 A): inject the explicit resident
    test transport so radar tests judge
    through sidecar/src/radar-ingest-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.radar_ingest as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _llm_eval_ts_core(monkeypatch):
    """LLM eval validation judgement sole authority is
    the TS core (dual157 A): inject the explicit resident
    test transport so llm eval tests judge
    through sidecar/src/llm-evaluation-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.llm_eval_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _code_graph_ts_core(monkeypatch):
    """Code graph judgement sole authority is
    the TS core (dual158 A): inject the explicit resident
    test transport so code graph tests judge
    through sidecar/src/code-graph-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.code_graph_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _morning_briefing_ts_core(monkeypatch):
    """Morning briefing judgement sole authority is
    the TS core (dual159 A): inject the explicit resident
    test transport so morning briefing tests judge
    through sidecar/src/morning-briefing-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.morning_briefing_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _daily_brief_ts_core(monkeypatch):
    """Daily brief judgement sole authority is
    the TS core (dual160 A): inject the explicit resident
    test transport so daily brief tests judge
    through sidecar/src/daily-brief-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.daily_brief_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _chaos_drill_ts_core(monkeypatch):
    """Chaos drill judgement sole authority is
    the TS core (dual161 A): inject the explicit resident
    test transport so chaos drill tests judge
    through sidecar/src/chaos-drill-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.chaos_drill_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _cost_metering_ts_core(monkeypatch):
    """Cost metering judgement sole authority is
    the TS core (dual162 A): inject the explicit resident
    test transport so cost metering tests judge
    through sidecar/src/cost-metering-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.cost_metering_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _suggest_c_ts_core(monkeypatch):
    """Suggest-C judgement sole authority is
    the TS core (dual163 A): inject the explicit resident
    test transport so suggest-C tests judge
    through sidecar/src/suggest-c-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.suggest_c_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _github_digest_ts_core(monkeypatch):
    """GitHub digest judgement sole authority is
    the TS core (dual164 A): inject the explicit resident
    test transport so github-digest tests judge
    through sidecar/src/github-digest-judgement.ts,
    never a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.github_digest_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _shell_cli_ts_core(monkeypatch):
    """Shell CLI judgement sole authority is the TS
    core (dual165 A): inject the explicit resident
    test transport so shell-cli tests judge through
    sidecar/src/shell-cli-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.shell_cli_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _media_image_ts_core(monkeypatch):
    """Media image judgement sole authority is the TS
    core (dual166 A): inject the explicit resident
    test transport so media-image tests judge through
    sidecar/src/media-image-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.media_image_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _media_video_ts_core(monkeypatch):
    """Media video judgement sole authority is the TS
    core (dual167 A): inject the explicit resident
    test transport so media-video tests judge through
    sidecar/src/media-video-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.media_video_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _pdf_render_ts_core(monkeypatch):
    """Pdf render judgement sole authority is the TS
    core (dual168 A): inject the explicit resident
    test transport so pdf-render tests judge through
    sidecar/src/pdf-render-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pdf_render_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _llm_json_ts_core(monkeypatch):
    """Llm json judgement sole authority is the TS
    core (dual169 A): inject the explicit resident
    test transport so llm-json tests judge through
    sidecar/src/llm-json-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.llm_json_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _barcode_ts_core(monkeypatch):
    """Barcode judgement sole authority is the TS
    core (dual170 A): inject the explicit resident
    test transport so barcode tests judge through
    sidecar/src/barcode-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.barcode_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _intel_budget_ts_core(monkeypatch):
    """Intel budget judgement sole authority is the TS
    core (dual171 A): inject the explicit resident
    test transport so intel budget tests judge through
    sidecar/src/intel-budget-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_budget_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _system_jobs_ts_core(monkeypatch):
    """System job slot judgement sole authority is the
    TS core (dual172 A): inject the explicit resident
    test transport so system job tests judge through
    sidecar/src/system-jobs-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.system_jobs_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _intel_weekly_ts_core(monkeypatch):
    """Intel weekly scheduling judgement sole authority
    is the TS core (dual173 A): inject the explicit
    resident test transport so intel weekly tests
    judge through sidecar/src/intel-weekly-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_weekly_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _cost_anomaly_job_ts_core(monkeypatch):
    """Cost anomaly daily job slot judgement sole authority
    is the TS core (dual174 A): inject the explicit
    resident test transport so cost anomaly job tests
    judge through sidecar/src/cost-anomaly-job-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.cost_anomaly_job_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _tick_trigger_ts_core(monkeypatch):
    """Tick trigger judgement sole authority
    is the TS core (dual175 A): inject the explicit
    resident test transport so tick trigger tests
    judge through sidecar/src/tick-trigger-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.tick_trigger_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _interval_chain_ts_core(monkeypatch):
    """Interval chain judgement sole authority
    is the TS core (dual176 A): inject the explicit
    resident test transport so interval chain tests
    judge through sidecar/src/interval-chain-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.interval_chain_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _daily_run_ts_core(monkeypatch):
    """Daily run judgement sole authority
    is the TS core (dual177 A): inject the explicit
    resident test transport so daily run tests
    judge through sidecar/src/daily-run-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.daily_run_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _reminder_settings_ts_core(monkeypatch):
    """Reminder settings judgement sole authority
    is the TS core (dual178 A): inject the explicit
    resident test transport so reminder settings
    tests judge through
    sidecar/src/reminder-settings-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.reminder_settings_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _task_priority_ts_core(monkeypatch):
    """Task priority judgement sole authority
    is the TS core (dual179 A): inject the explicit
    resident test transport so task priority
    tests judge through
    sidecar/src/task-priority-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.task_priority_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _voice_translate_ts_core(monkeypatch):
    """Voice translate judgement sole authority
    is the TS core (dual180 A): inject the explicit
    resident test transport so voice translate
    tests judge through
    sidecar/src/voice-translate-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.voice_translate_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ocr_ts_core(monkeypatch):
    """OCR judgement sole authority
    is the TS core (dual181 A): inject the explicit
    resident test transport so OCR
    tests judge through
    sidecar/src/ocr-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ocr_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _diarization_ts_core(monkeypatch):
    """Diarization judgement sole authority
    is the TS core (dual182 A): inject the explicit
    resident test transport so diarization
    tests judge through
    sidecar/src/diarization-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.diarization_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _audio_decode_ts_core(monkeypatch):
    """Audio decode judgement sole authority
    is the TS core (dual183 A): inject the explicit
    resident test transport so audio decode
    tests judge through
    sidecar/src/audio-decode-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.audio_decode_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _tts_ts_core(monkeypatch):
    """TTS judgement sole authority
    is the TS core (dual184 A): inject the explicit
    resident test transport so tts
    tests judge through
    sidecar/src/tts-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.tts_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _stt_ts_core(monkeypatch):
    """STT judgement sole authority
    is the TS core (dual185 A): inject the explicit
    resident test transport so stt
    tests judge through
    sidecar/src/stt-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.stt_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _vad_ts_core(monkeypatch):
    """VAD judgement sole authority
    is the TS core (dual186 A): inject the explicit
    resident test transport so vad
    tests judge through
    sidecar/src/vad-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.vad_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _session_lifecycle_ts_core(monkeypatch):
    """Session lifecycle judgement sole authority
    is the TS core (dual187 A): inject the explicit
    resident test transport so session lifecycle
    tests judge through
    sidecar/src/session-lifecycle-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.session_lifecycle_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _brand_ts_core(monkeypatch):
    """Brand judgement sole authority is the TS core
    (dual188 A): inject the explicit resident test
    transport so brand tests judge through
    sidecar/src/brand-judgement.ts, never a Python
    copy. Scoped to this core only; other cores keep
    their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.brand_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_frontmatter_ts_core(monkeypatch):
    """Skill frontmatter judgement sole authority is
    the TS core (dual189 A): inject the explicit
    resident test transport so frontmatter tests
    judge through
    sidecar/src/skill-frontmatter-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_frontmatter_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _name_clean_ts_core(monkeypatch):
    """Required-name clean judgement sole authority is
    the TS core (dual190 A): inject the explicit
    resident test transport so name-clean tests
    judge through
    sidecar/src/name-clean-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.name_clean_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _datetime_tool_ts_core(monkeypatch):
    """Datetime-tool judgement sole authority is
    the TS core (dual191 A): inject the explicit
    resident test transport so datetime-tool tests
    judge through
    sidecar/src/datetime-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.datetime_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _knowledge_filetype_ts_core(monkeypatch):
    """Knowledge-filetype judgement sole authority is
    the TS core (dual192 A): inject the explicit
    resident test transport so knowledge filetype tests
    judge through
    sidecar/src/knowledge-filetype-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.knowledge_filetype_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _memory_tool_ts_core(monkeypatch):
    """Memory-tool judgement sole authority is
    the TS core (dual193 A): inject the explicit
    resident test transport so memory-tool tests
    judge through
    sidecar/src/memory-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.memory_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _file_tool_ts_core(monkeypatch):
    """File-tool judgement sole authority is
    the TS core (dual194 A): inject the explicit
    resident test transport so file-tool tests
    judge through
    sidecar/src/file-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.file_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _code_runner_ts_core(monkeypatch):
    """Code-runner judgement sole authority is
    the TS core (dual195 A): inject the explicit
    resident test transport so code-runner tests
    judge through
    sidecar/src/code-runner-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.code_runner_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _research_tool_ts_core(monkeypatch):
    """Research-tool judgement sole authority is
    the TS core (dual196 A): inject the explicit
    resident test transport so research-tool tests
    judge through
    sidecar/src/research-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.research_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _media_tool_ts_core(monkeypatch):
    """Media-tool judgement sole authority is
    the TS core (dual197 A): inject the explicit
    resident test transport so media-tool tests
    judge through
    sidecar/src/media-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.media_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _plugin_tool_ts_core(monkeypatch):
    """Plugin-tool judgement sole authority is
    the TS core (dual198 A): inject the explicit
    resident test transport so plugin-tool tests
    judge through
    sidecar/src/plugin-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.plugin_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _deep_research_tool_ts_core(monkeypatch):
    """Deep-research-tool judgement sole authority is
    the TS core (dual199 A): inject the explicit
    resident test transport so deep-research-tool
    tests judge through
    sidecar/src/deep-research-tool-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.deep_research_tool_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _builtin_wrapper_ts_core(monkeypatch):
    """Builtin-wrapper judgement sole authority is
    the TS core (dual200 A): inject the explicit
    resident test transport so builtin-wrapper
    tests judge through
    sidecar/src/builtin-wrapper-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.builtin_wrapper_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _byte_format_ts_core(monkeypatch):
    """Byte-format judgement sole authority is the TS
    core (dual201 A): inject the explicit resident
    test transport so byte-format tests judge through
    sidecar/src/byte-format-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.byte_format_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _csv_guard_ts_core(monkeypatch):
    """Csv-guard judgement sole authority is the TS
    core (dual202 A): inject the explicit resident
    test transport so csv-guard tests judge through
    sidecar/src/csv-guard-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.csv_guard_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _pkce_verifier_ts_core(monkeypatch):
    """Pkce-verifier judgement sole authority is the TS
    core (dual203 A): inject the explicit resident
    test transport so pkce-verifier tests judge through
    sidecar/src/pkce-verifier-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pkce_verifier_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _date_shape_ts_core(monkeypatch):
    """Date-shape judgement sole authority is the TS
    core (dual204 A): inject the explicit resident
    test transport so date-shape tests judge through
    sidecar/src/date-shape-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.date_shape_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _multipart_form_ts_core(monkeypatch):
    """Multipart-form judgement sole authority is the TS
    core (dual205 A): inject the explicit resident
    test transport so multipart-form tests judge through
    sidecar/src/multipart-form-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.multipart_form_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _canary_gate_ts_core(monkeypatch):
    """Canary-gate judgement sole authority is the TS
    core (dual206 A): inject the explicit resident
    test transport so canary-gate tests judge through
    sidecar/src/canary-gate-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.canary_gate_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _capacity_budget_ts_core(monkeypatch):
    """Capacity-budget judgement sole authority is the TS
    core (dual207 A): inject the explicit resident
    test transport so capacity-budget tests judge through
    sidecar/src/capacity-budget-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.capacity_budget_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _disk_full_ts_core(monkeypatch):
    """Disk-full judgement sole authority is the TS
    core (dual208 A): inject the explicit resident
    test transport so disk-full tests judge through
    sidecar/src/disk-full-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.disk_full_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _semver_ts_core(monkeypatch):
    """Semver judgement sole authority is the TS
    core (dual209 A): inject the explicit resident
    test transport so semver tests judge through
    sidecar/src/semver-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.semver_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _dr_readiness_ts_core(monkeypatch):
    """DR-readiness judgement sole authority is the
    TS core (dual210 A): inject the explicit
    resident test transport so DR-readiness tests
    judge through
    sidecar/src/dr-readiness-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.dr_readiness_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _causal_world_ts_core(monkeypatch):
    """Causal-world judgement sole authority is the
    TS core (dual211 A): inject the explicit
    resident test transport so causal-world tests
    judge through
    sidecar/src/causal-world-judgement.ts, never a
    Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.causal_world_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _office_scheduling_ts_core(monkeypatch):
    """Office-scheduling judgement sole authority is
    the TS core (dual212 A): inject the explicit
    resident test transport so office-scheduling
    tests judge through
    sidecar/src/office-scheduling-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.office_scheduling_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _office_meeting_ts_core(monkeypatch):
    """Office-meeting judgement sole authority is
    the TS core (dual213 A): inject the explicit
    resident test transport so office-meeting
    tests judge through
    sidecar/src/office-meeting-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.office_meeting_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _office_doc_comments_ts_core(monkeypatch):
    """Office doc-comments judgement sole authority
    is the TS core (dual214 A): inject the explicit
    resident test transport so office doc-comments
    tests judge through
    sidecar/src/office-doc-comments-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.office_doc_comments_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_study_ts_core(monkeypatch):
    """Life study judgement sole authority
    is the TS core (dual215 A): inject the explicit
    resident test transport so life study
    tests judge through
    sidecar/src/life-study-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_study_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _data_anomaly_ts_core(monkeypatch):
    """Data anomaly judgement sole authority
    is the TS core (dual216 A): inject the explicit
    resident test transport so data anomaly
    tests judge through
    sidecar/src/data-anomaly-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.data_anomaly_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _data_report_ts_core(monkeypatch):
    """Data report judgement sole authority
    is the TS core (dual217 A): inject the explicit
    resident test transport so data report
    tests judge through
    sidecar/src/data-report-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.data_report_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _topo_sort_ts_core(monkeypatch):
    """Topo sort judgement sole authority
    is the TS core (dual218 A): inject the explicit
    resident test transport so topo sort
    tests judge through
    sidecar/src/topo-sort-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.topo_sort_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _edge_readiness_ts_core(monkeypatch):
    """Edge readiness judgement sole authority
    is the TS core (dual219 A): inject the explicit
    resident test transport so edge readiness
    tests judge through
    sidecar/src/edge-readiness-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.edge_readiness_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _collab_edit_ts_core(monkeypatch):
    """Collab edit judgement sole authority
    is the TS core (dual220 A): inject the explicit
    resident test transport so collab edit
    tests judge through
    sidecar/src/collab-edit-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.collab_edit_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _adapter_catalog_ts_core(monkeypatch):
    """Adapter catalog judgement sole authority
    is the TS core (dual221 A): inject the explicit
    resident test transport so adapter catalog
    tests judge through
    sidecar/src/adapter-catalog-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.adapter_catalog_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _team_reconcile_ts_core(monkeypatch):
    """Team reconcile judgement sole authority
    is the TS core (dual222 A): inject the explicit
    resident test transport so team reconcile
    tests judge through
    sidecar/src/team-reconcile-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.team_reconcile_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield



@pytest.fixture(autouse=True)
def _connections_status_ts_core(monkeypatch):
    """Connections status judgement sole authority
    is the TS core (dual223 A): inject the explicit
    resident test transport so connections status
    tests judge through
    sidecar/src/connections-status-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.connections_status_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _computer_status_ts_core(monkeypatch):
    """Computer status judgement sole authority
    is the TS core (dual224 A): inject the explicit
    resident test transport so computer status
    tests judge through
    sidecar/src/computer-status-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.computer_status_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _activity_rows_ts_core(monkeypatch):
    """Activity rows judgement sole authority
    is the TS core (dual225 A): inject the explicit
    resident test transport so activity rows
    tests judge through
    sidecar/src/activity-rows-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.activity_rows_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_library_ts_core(monkeypatch):
    """Skill library judgement sole authority
    is the TS core (dual226 A): inject the explicit
    resident test transport so skill library
    tests judge through
    sidecar/src/skill-library-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_library_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _market_intel_ts_core(monkeypatch):
    """Market intel judgement sole authority
    is the TS core (dual227 A): inject the explicit
    resident test transport so market intel
    tests judge through
    sidecar/src/market-intel-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.market_intel_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _graph_summary_ts_core(monkeypatch):
    """Graph summary judgement sole authority
    is the TS core (dual228 A): inject the explicit
    resident test transport so graph summary
    tests judge through
    sidecar/src/graph-summary-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.graph_summary_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _image_batch_ts_core(monkeypatch):
    """Image batch judgement sole authority
    is the TS core (dual229 A): inject the explicit
    resident test transport so image batch
    tests judge through
    sidecar/src/image-batch-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.image_batch_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _resumable_upload_ts_core(monkeypatch):
    """Resumable upload judgement sole authority
    is the TS core (dual230 A): inject the explicit
    resident test transport so resumable upload
    tests judge through
    sidecar/src/resumable-upload-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.resumable_upload_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _text_table_ts_core(monkeypatch):
    """Text table judgement sole authority
    is the TS core (dual231 A): inject the explicit
    resident test transport so text table
    tests judge through
    sidecar/src/text-table-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.text_table_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _support_draft_ts_core(monkeypatch):
    """Support draft judgement sole
    authority is the TS core (dual305 A):
    inject the explicit resident test
    transport so support draft tests judge
    through
    sidecar/src/support-draft-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.support_draft_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _email_rules_ts_core(monkeypatch):
    """Email rules judgement sole
    authority is the TS core (dual308 A):
    inject the explicit resident test
    transport so email rules tests judge
    through
    sidecar/src/email-rules-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.email_rules_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _opinion_monitor_ts_core(monkeypatch):
    """Opinion monitor judgement sole
    authority is the TS core (dual307 A):
    inject the explicit resident test
    transport so opinion monitor tests judge
    through
    sidecar/src/opinion-monitor-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.opinion_monitor_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _contract_review_ts_core(monkeypatch):
    """Contract review judgement sole
    authority is the TS core (dual306 A):
    inject the explicit resident test
    transport so contract review tests judge
    through
    sidecar/src/contract-review-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.contract_review_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _simultaneous_ts_core(monkeypatch):
    """Simultaneous judgement sole
    authority is the TS core (dual304 A):
    inject the explicit resident test
    transport so simultaneous tests judge
    through
    sidecar/src/simultaneous-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.simultaneous_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _social_queue_ts_core(monkeypatch):
    """Social queue judgement sole
    authority is the TS core (dual303 A):
    inject the explicit resident test
    transport so social queue tests judge
    through
    sidecar/src/social-queue-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.social_queue_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _music_playlists_ts_core(monkeypatch):
    """Music playlists judgement sole
    authority is the TS core (dual302 A):
    inject the explicit resident test
    transport so music playlists tests judge
    through
    sidecar/src/music-playlists-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.music_playlists_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _agent_cli_ts_core(monkeypatch):
    """Agent CLI judgement sole
    authority is the TS core (dual301 A):
    inject the explicit resident test
    transport so agent cli tests judge
    through
    sidecar/src/agent-cli-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.agent_cli_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _memory_cli_ts_core(monkeypatch):
    """Memory CLI judgement sole
    authority is the TS core (dual300 A):
    inject the explicit resident test
    transport so memory cli tests judge
    through
    sidecar/src/memory-cli-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.memory_cli_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _path_rewrite_ts_core(monkeypatch):
    """Backup path rewrite judgement sole
    authority is the TS core (dual299 A):
    inject the explicit resident test
    transport so path rewrite tests judge
    through
    sidecar/src/path-rewrite-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own
    injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.path_rewrite_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _skill_binding_ts_core(monkeypatch):
    """Skill binding judgement sole authority
    is the TS core (dual298 A): inject the
    explicit resident test transport so skill
    binding tests judge through
    sidecar/src/skill-binding-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.skill_binding_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _rss_subscription_ts_core(monkeypatch):
    """RSS subscription judgement sole authority
    is the TS core (dual297 A): inject the
    explicit resident test transport so RSS
    subscription tests judge through
    sidecar/src/rss-subscription-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.rss_subscription_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _correction_rules_ts_core(monkeypatch):
    """Correction rules judgement sole authority
    is the TS core (dual296 A): inject the
    explicit resident test transport so
    correction rules tests judge through
    sidecar/src/correction-rules-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.correction_rules_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_health_remind_ts_core(monkeypatch):
    """Life health remind judgement sole authority
    is the TS core (dual295 A): inject the
    explicit resident test transport so health
    remind tests judge through
    sidecar/src/life-health-remind-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_health_remind_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _supplier_compare_ts_core(monkeypatch):
    """Supplier compare judgement sole authority
    is the TS core (dual294 A): inject the
    explicit resident test transport so supplier
    compare tests judge through
    sidecar/src/supplier-compare-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.supplier_compare_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _intel_report_ts_core(monkeypatch):
    """Intel report judgement sole authority
    is the TS core (dual293 A): inject the
    explicit resident test transport so intel
    report tests judge through
    sidecar/src/intel-report-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_report_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _model_registry_ts_core(monkeypatch):
    """Model registry judgement sole authority
    is the TS core (dual292 A): inject the
    explicit resident test transport so model
    registry tests judge through
    sidecar/src/model-registry-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.model_registry_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ai_distill_retrieval_ts_core(monkeypatch):
    """Distill retrieval judgement sole authority
    is the TS core (dual291 A): inject the
    explicit resident test transport so distill
    tests judge through
    sidecar/src/ai-distill-retrieval-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ai_distill_retrieval_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _reasoning_chain_of_thought_ts_core(monkeypatch):
    """Chain-of-thought reasoning judgement sole
    authority is the TS core (dual290 A): inject
    the explicit resident test transport so
    reasoning-chain-of-thought tests judge
    through
    sidecar/src/reasoning-chain-of-thought-judgement.ts,
    never a Python copy. Scoped to this core
    only; other cores keep their own injection
    points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.reasoning_chain_of_thought_judgement \
        as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _reasoning_deductive_ts_core(monkeypatch):
    """Deductive reasoning judgement sole authority
    is the TS core (dual289 A): inject the explicit
    resident test transport so reasoning-deductive
    tests judge through
    sidecar/src/reasoning-deductive-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.reasoning_deductive_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _image_format_ts_core(monkeypatch):
    """Image format judgement sole authority is
    the TS core (dual288 A): inject the explicit
    resident test transport so image-format
    tests judge through
    sidecar/src/image-format-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.image_format_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _desktop_firewall_ts_core(monkeypatch):
    """Desktop firewall inspection judgement sole
    authority is the TS core (dual287 A): inject
    the explicit resident test transport so
    desktop-firewall tests judge through
    sidecar/src/desktop-firewall-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.desktop_firewall_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _desktop_about_ts_core(monkeypatch):
    """Desktop about-page judgement sole authority
    is the TS core (dual286 A): inject the explicit
    resident test transport so desktop-about
    tests judge through
    sidecar/src/desktop-about-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.desktop_about_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _audio_metadata_ts_core(monkeypatch):
    """Music audio-metadata judgement sole authority
    is the TS core (dual285 A): inject the explicit
    resident test transport so audio-metadata
    tests judge through
    sidecar/src/audio-metadata-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.audio_metadata_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _midi_ts_core(monkeypatch):
    """Music MIDI judgement sole authority
    is the TS core (dual284 A): inject the explicit
    resident test transport so midi
    tests judge through
    sidecar/src/midi-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.midi_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ingest_job_ts_core(monkeypatch):
    """Ingest job judgement sole authority
    is the TS core (dual283 A): inject the explicit
    resident test transport so ingest-job
    tests judge through
    sidecar/src/ingest-job-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ingest_job_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _event_json_safe_ts_core(monkeypatch):
    """Event json safe judgement sole authority
    is the TS core (dual282 A): inject the explicit
    resident test transport so event-json-safe
    tests judge through
    sidecar/src/event-json-safe-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.event_json_safe_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _signal_coalesce_ts_core(monkeypatch):
    """Signal coalesce judgement sole authority
    is the TS core (dual281 A): inject the explicit
    resident test transport so signal-coalesce
    tests judge through
    sidecar/src/signal-coalesce-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.signal_coalesce_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_registry_lookup_ts_core(monkeypatch):
    """Kernels registry lookup judgement sole authority
    is the TS core (dual280 A): inject the explicit
    resident test transport so kernels-registry-lookup
    tests judge through
    sidecar/src/kernels-registry-lookup-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_registry_lookup_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_init_shutdown_ts_core(monkeypatch):
    """Kernels init/shutdown judgement sole authority
    is the TS core (dual279 A): inject the explicit
    resident test transport so kernels-init-shutdown
    tests judge through
    sidecar/src/kernels-init-shutdown-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_init_shutdown_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_transition_ts_core(monkeypatch):
    """Kernels transition judgement sole authority
    is the TS core (dual278 A): inject the explicit
    resident test transport so kernels-transition
    tests judge through
    sidecar/src/kernels-transition-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_transition_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_drive_all_ts_core(monkeypatch):
    """Kernels drive-all judgement sole authority
    is the TS core (dual277 A): inject the explicit
    resident test transport so kernels-drive-all
    tests judge through
    sidecar/src/kernels-drive-all-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_drive_all_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_snapshot_ts_core(monkeypatch):
    """Kernels snapshot judgement sole authority
    is the TS core (dual276 A): inject the explicit
    resident test transport so kernels-snapshot
    tests judge through
    sidecar/src/kernels-snapshot-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_snapshot_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _kernels_lifecycle_ts_core(monkeypatch):
    """Kernels lifecycle judgement sole authority
    is the TS core (dual275 A): inject the explicit
    resident test transport so kernels-lifecycle
    tests judge through
    sidecar/src/kernels-lifecycle-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.kernels_lifecycle_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _alerts_list_ts_core(monkeypatch):
    """Alerts list judgement sole authority is
    the TS core (dual274 A): inject the explicit
    resident test transport so alerts-list
    tests judge through
    sidecar/src/alerts-list-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.alerts_list_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _owner_summary_ts_core(monkeypatch):
    """Owner summary judgement sole authority is
    the TS core (dual273 A): inject the explicit
    resident test transport so owner-summary
    tests judge through
    sidecar/src/owner-summary-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.owner_summary_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _competitor_watch_ts_core(monkeypatch):
    """Competitor watch judgement sole authority is
    the TS core (dual272 A): inject the explicit
    resident test transport so competitor-watch
    tests judge through
    sidecar/src/competitor-watch-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.competitor_watch_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _invoice_fields_ts_core(monkeypatch):
    """Invoice fields judgement sole authority is
    the TS core (dual271 A): inject the explicit
    resident test transport so invoice-fields tests
    judge through
    sidecar/src/invoice-fields-judgement.ts, never
    a Python copy. Scoped to this core only; other
    cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.invoice_fields_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _intel_recommend_intent_ts_core(monkeypatch):
    """Intel recommend-intent judgement sole
    authority is the TS core (dual270 A): inject
    the explicit resident test transport so
    recommend-intent tests judge through
    sidecar/src/intel-recommend-intent-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_recommend_intent_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _intel_evaluate_plan_ts_core(monkeypatch):
    """Intel evaluate-plan judgement sole authority
    is the TS core (dual269 A): inject the explicit
    resident test transport so evaluate-plan
    tests judge through
    sidecar/src/intel-evaluate-plan-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_evaluate_plan_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _phishing_ts_core(monkeypatch):
    """Phishing judgement sole authority
    is the TS core (dual268 A): inject the explicit
    resident test transport so phishing
    tests judge through
    sidecar/src/phishing-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.phishing_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _context_budget_ts_core(monkeypatch):
    """Context budget judgement sole authority
    is the TS core (dual267 A): inject the explicit
    resident test transport so context-budget
    tests judge through
    sidecar/src/context-budget-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.context_budget_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _intel_decision_ts_core(monkeypatch):
    """Intel decision judgement sole authority
    is the TS core (dual266 A): inject the explicit
    resident test transport so intel-decision
    tests judge through
    sidecar/src/intel-decision-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.intel_decision_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_trips_ts_core(monkeypatch):
    """Life trips judgement sole authority
    is the TS core (dual265 A): inject the explicit
    resident test transport so life-trips
    tests judge through
    sidecar/src/life-trips-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_trips_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _pitch_value_ts_core(monkeypatch):
    """Pitch value TS core (dual332 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pitch_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _timbre_value_ts_core(monkeypatch):
    """Timbre value TS core (dual333 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.timbre_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _rate_value_ts_core(monkeypatch):
    """Rate value TS core (dual334 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.rate_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _delivery_value_ts_core(monkeypatch):
    """Delivery value TS core (dual335 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.delivery_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _callback_value_ts_core(monkeypatch):
    """Callback value TS core (dual337 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.callback_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _price_value_ts_core(monkeypatch):
    """Price value TS core (dual338 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.price_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield

@pytest.fixture(autouse=True)
def _speech_value_ts_core(monkeypatch):
    """Speech value TS core (dual339 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.speech_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _voice_value_ts_core(monkeypatch):
    """Voice value TS core (dual340 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.voice_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _budget_value_ts_core(monkeypatch):
    """Budget value TS core (dual341 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.budget_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _cost_value_ts_core(monkeypatch):
    """Cost value TS core (dual342 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.cost_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _checkpoint_value_ts_core(monkeypatch):
    """Checkpoint value TS core (dual345 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.checkpoint_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _usage_value_ts_core(monkeypatch):
    """Usage value TS core (dual346 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.usage_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _remote_value_ts_core(monkeypatch):
    """Circuit value TS core (dual344 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.remote_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _circuit_value_ts_core(monkeypatch):
    """Circuit value TS core (dual343 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.circuit_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _warning_value_ts_core(monkeypatch):
    """Warning value TS core (dual336 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.warning_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _volume_value_ts_core(monkeypatch):
    """Volume value TS core (dual331 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.volume_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _bool_value_ts_core(monkeypatch):
    """Bool value TS core (dual330 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.bool_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _count_value_ts_core(monkeypatch):
    """Count value TS core (dual329 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.count_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _size_value_ts_core(monkeypatch):
    """Size value TS core (dual328 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.size_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _duration_value_ts_core(monkeypatch):
    """Duration value TS core (dual327 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.duration_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _ratio_value_ts_core(monkeypatch):
    """Ratio value TS core (dual326 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.ratio_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _money_amount_ts_core(monkeypatch):
    """Money amount TS core (dual325 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.money_amount_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _pagination_ts_core(monkeypatch):
    """Pagination TS core (dual324 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pagination_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _expiry_ts_core(monkeypatch):
    """Expiry TS core (dual323 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.expiry_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _pool_bounds_ts_core(monkeypatch):
    """Pool bounds TS core (dual322 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pool_bounds_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _error_detail_ts_core(monkeypatch):
    """Error detail TS core (dual321 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.error_detail_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _acl_ts_core(monkeypatch):
    """Acl TS core (dual320 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.acl_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _totp_ts_core(monkeypatch):
    """Totp TS core (dual319 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.totp_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _api_debug_ts_core(monkeypatch):
    """Api debug TS core (dual318 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.tech_api_debug_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _db_guard_ts_core(monkeypatch):
    """Db guard TS core (dual317 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.tech_db_guard_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _money_time_ts_core(monkeypatch):
    """Money time TS core (dual316 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.money_time_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _global_legacy_ts_core(monkeypatch):
    """Global legacy TS core (dual315 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.global_legacy_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _upload_scan_ts_core(monkeypatch):
    """Upload scan TS core (dual314 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.upload_scan_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _calendar_store_ts_core(monkeypatch):
    """Calendar store TS core (dual313 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.calendar_store_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _office_esign_ts_core(monkeypatch):
    """Office esign TS core (dual312 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.office_esign_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_household_ts_core(monkeypatch):
    """Life household TS core (dual311 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_household_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_shopping_ts_core(monkeypatch):
    """Life shopping TS core (dual310 A) resident test transport."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_shopping_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _cost_routing_ts_core(monkeypatch):
    """Cost-routing grade judgement sole authority
    is the TS core (dual264 A): inject the explicit
    resident test transport so cost-routing
    tests judge through
    sidecar/src/cost-routing-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.cost_routing_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _avatar_id_ts_core(monkeypatch):
    """Avatar-id judgement sole authority
    is the TS core (dual263 A): inject the explicit
    resident test transport so avatar-id
    tests judge through
    sidecar/src/avatar-id-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.avatar_id_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _no_window_flags_ts_core(monkeypatch):
    """No-window-flags judgement sole authority
    is the TS core (dual262 A): inject the explicit
    resident test transport so no-window-flags
    tests judge through
    sidecar/src/no-window-flags-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.no_window_flags_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _listener_remove_ts_core(monkeypatch):
    """Listener-remove judgement sole authority
    is the TS core (dual261 A): inject the explicit
    resident test transport so listener-remove
    tests judge through
    sidecar/src/listener-remove-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.listener_remove_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _alert_sinks_ts_core(monkeypatch):
    """Alert-sinks judgement sole authority
    is the TS core (dual260 A): inject the explicit
    resident test transport so alert-sinks
    tests judge through
    sidecar/src/alert-sinks-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.alert_sinks_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _stop_log_ts_core(monkeypatch):
    """Stop-log judgement sole authority
    is the TS core (dual259 A): inject the explicit
    resident test transport so stop-log
    tests judge through
    sidecar/src/stop-log-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.stop_log_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _window_icon_ts_core(monkeypatch):
    """Window-icon judgement sole authority
    is the TS core (dual258 A): inject the explicit
    resident test transport so window-icon
    tests judge through
    sidecar/src/window-icon-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.window_icon_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _tray_icons_ts_core(monkeypatch):
    """Tray-icons judgement sole authority
    is the TS core (dual257 A): inject the explicit
    resident test transport so tray-icons
    tests judge through
    sidecar/src/tray-icons-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.tray_icons_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _upgrade_version_ts_core(monkeypatch):
    """Upgrade-version judgement sole authority
    is the TS core (dual256 A): inject the explicit
    resident test transport so upgrade-version
    tests judge through
    sidecar/src/upgrade-version-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.upgrade_version_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _html_text_ts_core(monkeypatch):
    """HTML-text judgement sole authority
    is the TS core (dual255 A): inject the explicit
    resident test transport so html-text
    tests judge through
    sidecar/src/html-text-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.html_text_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _link_header_ts_core(monkeypatch):
    """Link-header judgement sole authority
    is the TS core (dual254 A): inject the explicit
    resident test transport so link-header
    tests judge through
    sidecar/src/link-header-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.link_header_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _web_extract_ts_core(monkeypatch):
    """Web-extract judgement sole authority
    is the TS core (dual253 A): inject the explicit
    resident test transport so web-extract
    tests judge through
    sidecar/src/web-extract-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.web_extract_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _center_status_ts_core(monkeypatch):
    """Center-status judgement sole authority
    is the TS core (dual252 A): inject the explicit
    resident test transport so center-status
    tests judge through
    sidecar/src/center-status-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.center_status_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _iso_time_ts_core(monkeypatch):
    """ISO-time judgement sole authority
    is the TS core (dual251 A): inject the explicit
    resident test transport so ISO-time
    tests judge through
    sidecar/src/iso-time-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.iso_time_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _artifacts_cli_ts_core(monkeypatch):
    """Artifacts-CLI judgement sole authority
    is the TS core (dual250 A): inject the explicit
    resident test transport so artifacts-CLI
    tests judge through
    sidecar/src/artifacts-cli-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.artifacts_cli_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _search_tokens_ts_core(monkeypatch):
    """Search-token judgement sole authority
    is the TS core (dual249 A): inject the explicit
    resident test transport so search-token
    tests judge through
    sidecar/src/search-tokens-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.search_tokens_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _correction_ts_core(monkeypatch):
    """Correction judgement sole authority
    is the TS core (dual248 A): inject the explicit
    resident test transport so correction
    tests judge through
    sidecar/src/correction-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.correction_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _build_info_ts_core(monkeypatch):
    """Build-info judgement sole authority
    is the TS core (dual247 A): inject the explicit
    resident test transport so build-info
    tests judge through
    sidecar/src/build-info-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.build_info_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _dependency_probe_ts_core(monkeypatch):
    """Dependency-probe judgement sole authority
    is the TS core (dual246 A): inject the explicit
    resident test transport so dependency-probe
    tests judge through
    sidecar/src/dependency-probe-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.dependency_probe_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _sqlite_no_mmap_ts_core(monkeypatch):
    """Sqlite-no-mmap judgement sole authority
    is the TS core (dual245 A): inject the explicit
    resident test transport so sqlite-no-mmap
    tests judge through
    sidecar/src/sqlite-no-mmap-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.sqlite_no_mmap_judgement as contract

    contract.resident_test_client()
    # Re-resolve per call: forked workers must not inherit
    # the parent's resident driver client (CI concurrent
    # writers 6/6 driver-exited).
    monkeypatch.setattr(
        contract, "default_client",
        lambda: contract.resident_test_client())
    yield


@pytest.fixture(autouse=True)
def _pid_probe_ts_core(monkeypatch):
    """Pid-probe judgement sole authority
    is the TS core (dual244 A): inject the explicit
    resident test transport so pid-probe
    tests judge through
    sidecar/src/pid-probe-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.pid_probe_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _system_metrics_ts_core(monkeypatch):
    """System-metrics judgement sole authority
    is the TS core (dual243 A): inject the explicit
    resident test transport so system-metrics
    tests judge through
    sidecar/src/system-metrics-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.system_metrics_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _dead_letter_ts_core(monkeypatch):
    """Dead-letter hook judgement sole authority
    is the TS core (dual242 A): inject the explicit
    resident test transport so dead-letter
    tests judge through
    sidecar/src/dead-letter-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.dead_letter_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _percentile_ts_core(monkeypatch):
    """Percentile judgement sole authority
    is the TS core (dual241 A): inject the explicit
    resident test transport so percentile
    tests judge through
    sidecar/src/percentile-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.percentile_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _chunking_ts_core(monkeypatch):
    """Batch chunking judgement sole authority
    is the TS core (dual240 A): inject the explicit
    resident test transport so batch chunking
    tests judge through
    sidecar/src/chunking-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.chunking_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _windowing_ts_core(monkeypatch):
    """Sliding window judgement sole authority
    is the TS core (dual239 A): inject the explicit
    resident test transport so sliding window
    tests judge through
    sidecar/src/windowing-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.windowing_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _dated_archive_ts_core(monkeypatch):
    """Dated archive judgement sole authority
    is the TS core (dual238 A): inject the explicit
    resident test transport so dated archive
    tests judge through
    sidecar/src/dated-archive-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.dated_archive_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _text_decode_ts_core(monkeypatch):
    """Text decode judgement sole authority
    is the TS core (dual237 A): inject the explicit
    resident test transport so text decode
    tests judge through
    sidecar/src/text-decode-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.text_decode_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _life_care_ts_core(monkeypatch):
    """Life care judgement sole authority
    is the TS core (dual236 A): inject the explicit
    resident test transport so life care
    tests judge through
    sidecar/src/life-care-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.life_care_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _voice_turns_ts_core(monkeypatch):
    """Voice turns judgement sole authority
    is the TS core (dual235 A): inject the explicit
    resident test transport so voice turns
    tests judge through
    sidecar/src/voice-turns-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.voice_turns_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _business_card_ts_core(monkeypatch):
    """Business card judgement sole authority
    is the TS core (dual234 A): inject the explicit
    resident test transport so business card
    tests judge through
    sidecar/src/business-card-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.business_card_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _survey_analysis_ts_core(monkeypatch):
    """Survey analysis judgement sole authority
    is the TS core (dual233 A): inject the explicit
    resident test transport so survey analysis
    tests judge through
    sidecar/src/survey-analysis-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.survey_analysis_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


@pytest.fixture(autouse=True)
def _feature_flags_ts_core(monkeypatch):
    """Feature flag judgement sole authority
    is the TS core (dual232 A): inject the explicit
    resident test transport so feature flag
    tests judge through
    sidecar/src/feature-flags-judgement.ts,
    never a Python copy. Scoped to this core only;
    other cores keep their own injection points."""
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.feature_flags_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield
