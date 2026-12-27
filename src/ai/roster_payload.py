"""AI 员工名册的「纯数据构建」层（不依赖 fastapi）。

本模块刻意 **不** 引用 ``fastapi``，以便独立验证脚本（``scripts/verify_roster_real_employees.py``）
可以在未安装 fastapi 的 **系统 python** 下直接 ``from src.ai.roster_payload import build_roster_payload``
来跑真实代码。

职责（与 ``gateway/roster.py`` 的 NO-FAKE 契约一致）：
1. ``capability-registry.yaml`` 仍是内核/能力层的唯一真实来源 —— 它们是**注册表信息**，
   不是"员工"。
2. **真实持久化员工** 来自 ``EmployeeStore``（``JARVIS_WORKSPACE_ROOT`` 可重定向），
   作为 ``real_employees`` 透出；``totals.employees`` 只数真实员工，不再把模块算作员工。
3. ``provider_status`` 仍取自 ``src.ai.providers`` 的真实类。

名册聚合判定（注册表 domain/band 分组与 phase 解析、provider
required-env 目录与 configured/is_mock/active 判定及计数、totals）
是 TS 核心 ``sidecar/src/roster-payload.ts``（IPC ``roster.payload``，
dual-engine 73A）的唯一权威；本模块只做适配：读注册表文件/YAML、
员工存储、provider 注册表与环境变量在位布尔、provider 实例，
并渲染名称/id/模型/时间。员工名/id、密钥值、模型名、路径与凭证
不进 IPC。核心不可用 fail-closed 抛错，不编造名册判定。

``gateway/roster.py`` 的 ``@router.get`` 薄包装仅调用 ``build_roster_payload()``。
"""

from __future__ import annotations

import copy
import logging
import pathlib
import threading
import time
from typing import Any

logger = logging.getLogger(__name__)

#: 仓库根（本文件位于 ``<root>/src/ai/roster_payload.py``，向上两级到仓库根）。
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: 权威能力注册表（14 kernel + 14 能力层）。
REGISTRY_PATH = _REPO_ROOT / "capability-registry.yaml"

# provider"会不会返回编造结果"由 :func:`src.ai.providers.provider_mode_for` 唯一
# 裁决（它读 ``NON_REAL_PROVIDER_TYPES``）。本模块**不**再自带一份清单：两处各写
# 一遍 judgement 就会各自演化，最后名册说 mock 而 ``/v1/health`` 说 real，
# 那时界面该信谁就没有答案了。

# 注册表解析结果缓存：((path, mtime_ns, size), payload)。仅 float
# mtime 时同时间戳换文件（恢复/复制）读到旧名册；返回深拷贝，
# 调用方改 kernels/layers 不得毒化缓存（cache-sweep 2026-12-26）。
_cache: tuple[tuple, dict[str, Any]] | None = None

#: ``EmployeeStore`` 类型对象在首次使用时解析并缓存。
#: 首次 ``from .employee_store import EmployeeStore`` 会连带导入 provider /
#: observability 等依赖；放在请求路径里就是首屏那 5–12 秒。这里改为
#: 「模块级懒加载 + 启动后台预热」：结果缓存、失败也缓存，绝不每请求重试。
#: 失败只冷却不永久（cache-sweep2）：升级中途文件暂缺/依赖后装等
#: 瞬时失败，冷却期后重试导入，免重启恢复；冷却内仍不每请求重试。
_EMPLOYEE_STORE_RETRY_COOLDOWN_S = 300.0
_employee_store_class: Any = None
_employee_store_failed = False
_employee_store_failed_at = 0.0
_employee_store_lock = threading.Lock()


def _roster_call(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.roster_payload import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, facts)


def _typed_str(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        return {"kind": "str", "value": value}
    return {"kind": "other", "value": None}


def _employee_store() -> Any:
    """返回 ``EmployeeStore`` 类；首次调用时导入并缓存。

    导入失败在冷却期内直接抛（不每请求重试昂贵导入），冷却期后
    重试一次（cache-sweep2），瞬时失败免重启恢复。
    """
    global _employee_store_class, _employee_store_failed
    global _employee_store_failed_at
    if _employee_store_class is not None:
        return _employee_store_class
    with _employee_store_lock:
        if _employee_store_class is not None:
            return _employee_store_class
        if (_employee_store_failed
                and time.monotonic() - _employee_store_failed_at
                < _EMPLOYEE_STORE_RETRY_COOLDOWN_S):
            raise ImportError("employee_store unavailable")
        try:
            from .employee_store import EmployeeStore
        except Exception:
            _employee_store_failed = True
            _employee_store_failed_at = time.monotonic()
            raise
        _employee_store_class = EmployeeStore
        _employee_store_failed = False
        return _employee_store_class


def prewarm_employee_store() -> bool:
    """后台预热 ``EmployeeStore`` 的导入；返回是否成功，失败不抛。

    由网关 lifespan 的后台线程调用，目的是让首个 ``/v1/dashboard/roster``
    请求不再承担一次性导入成本。失败只记录（与其它后台预热步骤一致）。
    """
    try:
        _employee_store()
    except Exception as exc:  # pragma: no cover - 依赖缺失时的降级
        logger.warning("employee_store prewarm failed: %s", exc)
        return False
    return True


def load_registry() -> dict[str, Any]:
    """读取 ``capability-registry.yaml``。失败时返回带 ``error`` 的空壳。"""
    global _cache

    try:
        stat = REGISTRY_PATH.stat()
        stamp = (str(REGISTRY_PATH), stat.st_mtime_ns, stat.st_size)
    except OSError as exc:
        logger.warning("capability registry not found: %s", exc)
        return {
            "available": False,
            "error": "能力清单暂时读不到，请稍后重试。",
            "kernels": [],
            "layers": [],
        }

    if _cache is not None and _cache[0] == stamp:
        return copy.deepcopy(_cache[1])

    try:
        from src.common.yaml_value import parse_yaml_mapping, read_yaml_text_bounded

        text = read_yaml_text_bounded(REGISTRY_PATH, max_bytes=4 * 1024 * 1024)
        if text is None:
            raise ValueError("capability registry unreadable or oversize")
        raw = parse_yaml_mapping(text, max_bytes=4 * 1024 * 1024)
        block = raw["capability-registry"]
        if not isinstance(block, dict):
            raise ValueError("capability-registry block is not a mapping")
    except Exception as exc:  # 解析失败不编造名册
        logger.warning("capability registry parse failed: %s", exc, exc_info=True)
        return {
            "available": False,
            "error": "能力清单解析失败，请检查配置文件后重试。",
            "kernels": [],
            "layers": [],
        }

    # 收集 typed facts（公开 kernel 名 / phase 文本 / test_count 真值）；
    # 收集期异常按序登记位置，TS 判定与 phase 解析错误同序裁决后回抛。
    kernel_rows: list[dict[str, Any]] = []
    kernel_facts: list[dict[str, Any]] = []
    layer_rows: list[dict[str, Any]] = []
    layer_facts: list[dict[str, Any]] = []
    error_stage: str | None = None
    error_index: int | None = None
    captured: BaseException | None = None

    for index, entry in enumerate(block.get("capabilities") or []):
        try:
            from src.common.roster_value import judged_text as _jt2
            kernel = _jt2(entry.get("kernel")) or ""
            kernel_facts.append({"kernel": kernel})
            kernel_rows.append(
                {
                    "id": entry.get("id"),
                    "legacy_id": entry.get("legacy_id"),
                    "name": entry.get("name"),
                    "kernel": kernel,
                    "kind": entry.get("kind"),
                    "status": entry.get("status"),
                    "scope": entry.get("scope"),
                    "source": entry.get("source"),
                }
            )
        except Exception as exc:
            error_stage, error_index, captured = "kernel", index, exc
            break

    if captured is None:
        for index, entry in enumerate(block.get("capability-layers") or []):
            fact: dict[str, Any] = {"phase_text": "", "tests_truthy": False}
            try:
                fact["phase_text"] = str(entry.get("phase") or "")
                layer_facts.append(fact)
                row = {
                    "id": entry.get("id"),
                    "name": entry.get("name"),
                    "module": entry.get("module"),
                    "phase": entry.get("phase"),
                    "status": entry.get("status"),
                }
                tests_value = entry.get("test_count")
                fact["tests_truthy"] = bool(tests_value)
                row["_tests_value"] = tests_value
                layer_rows.append(row)
            except Exception as exc:
                if fact not in layer_facts:
                    layer_facts.append(fact)
                error_stage, error_index, captured = "layer", index, exc
                break

    verdict = _roster_call(
        "registry",
        {
            "kernels": kernel_facts,
            "layers": layer_facts,
            "error_stage": error_stage,
            "error_index": error_index,
        },
    )
    if verdict.get("error") == "ValueError":
        digits = verdict.get("error_digits") or ""
        raise ValueError(
            f"invalid literal for int() with base 10: {digits!r}")
    if verdict.get("error") == "python" and captured is not None:
        raise captured

    kernels: list[dict[str, Any]] = []
    for row, judged in zip(kernel_rows, verdict["kernels"], strict=False):
        kernels.append(
            {
                **row,
                "domain": judged["domain"],
                "domain_label": judged["domain_label"],
            }
        )

    layers: list[dict[str, Any]] = []
    for row, judged in zip(layer_rows, verdict["layers"], strict=False):
        tests_value = row.pop("_tests_value")
        layers.append(
            {
                **row,
                "tests": tests_value if judged["tests_use_value"] else 0,
                "band": judged["band"],
                "band_label": judged["band_label"],
            }
        )

    payload: dict[str, Any] = {
        "available": True,
        "version": block.get("version"),
        "declared_totals": {
            "capabilities": block.get("total_capabilities"),
            "layers": block.get("total_layers"),
        },
        "kernels": kernels,
        "layers": layers,
        "domains": verdict["domains"],
        "bands": verdict["bands"],
    }
    _cache = (stamp, payload)
    return copy.deepcopy(payload)


def provider_status() -> dict[str, Any]:
    """真实 provider 面：已注册的类 + 当前生效的 provider + 密钥是否就位。

    ``active`` 额外携带 **诚实性判据**（``mode`` / ``simulated``），取自
    :func:`src.ai.providers.ai_provider_status` —— 那是全仓唯一裁决
    "mock 还是 real / 执行是否被模拟" 的地方。

    为什么必须带上
    --------------
    控制台 ``Overview`` 的 provider 卡片逐条渲染本函数的 ``items``，此前对每个
    ``configured`` 为真的项一律写"已配置，可用于真实调用" + 绿色"就绪"。而
    ``configured`` 只回答"密钥/环境变量到位了吗"，**不回答"这是不是假AI"**：
    ``mock`` 无需密钥，于是这里 ``configured=True``，界面就把内置 mock 呈现成
    真实能力。

    后端其实一直在如实播报（``/v1/health``、``/v1/ready``、
    ``/v1/dashboard/summary`` 都带 ``mode``/``simulated``，``providers.py`` 的注释
    原文是"Never silently pretends a simulation is real"），但名册这条路径没带，
    于是前端**无从显示**这个区分 —— 一条"后端有事实、界面给假绿灯"的通路。

    现在 ``active`` 与 ``items`` 都带上这两个字段，且都出自同一个函数：同一份
    事实只有一个来源，前端不需要、也无法自己重新推断。
    """
    # 与 dashboard.py 同一解析口径：os.environ 优先，其次 .env（经 ConfigManager）。
    # 只读 os.environ 会把写在 .env 里的 AI_PROVIDER_* / *_API_KEY 误报为"未配置"。
    from .providers import (
        ProviderFactory,
        _provider_env,
        ai_provider_status,
        get_provider,
        provider_mode_for,
    )

    registered = sorted(ProviderFactory._providers.keys())

    # 诚实性判据的唯一来源。取不到时如实降级为 None（"未知"），绝不猜成 real。
    try:
        honesty = ai_provider_status()
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("ai_provider_status failed, honesty fields omitted: %s", exc)
        honesty = {}

    active_type = _provider_env("AI_PROVIDER_TYPE", "mock")
    active: dict[str, Any] = {
        "type": active_type,
        # 这两个字段是"前端能不能如实告知真人"的前提，不是可选装饰。
        "mode": honesty.get("mode") if isinstance(honesty.get("mode"), str) else None,
        "simulated": honesty.get("simulated") if isinstance(honesty.get("simulated"), bool) else None,
        "model": None,
        "name": None,
    }
    try:
        instance = get_provider()
        from src.common.roster_value import judged_text as _jt
        active["model"] = _jt(getattr(instance, "model", None))
        active["name"] = _jt(getattr(instance, "name", None))
        active["type"] = active_type
    except Exception as exc:
        logger.warning("active provider status failed: %s", exc, exc_info=True)
        active["error"] = "服务商状态暂时读不到，请稍后重试。"

    catalogue = _roster_call(
        "provider_catalogue",
        {"types": [_typed_str(provider_type) for provider_type in registered]},
    )

    item_facts: list[dict[str, Any]] = []
    error_index: int | None = None
    captured: BaseException | None = None
    for index, provider_type in enumerate(registered):
        required = list(catalogue["items"][index]["required_env"])
        try:
            keys_present = [name for name in required if _provider_env(name)]
            # mock / 本地 ollama 无需密钥即视为就绪；云端 provider 需密钥或通用兜底键。
            # （configured 判定本身在 TS 核心，这里只送在位布尔。）
            generic_key = bool(_provider_env("AI_PROVIDER_KEY"))
            equals_active = provider_type == active.get("type")
            is_mock = provider_mode_for(provider_type) == "mock"
        except Exception as exc:
            error_index, captured = index, exc
            break
        item_facts.append(
            {
                **_typed_str(provider_type),
                "required_env": required,
                "keys_present": keys_present,
                "generic_key": generic_key,
                "equals_active": bool(equals_active),
                "is_mock": bool(is_mock),
            }
        )

    verdict = _roster_call(
        "providers",
        {
            "items": item_facts,
            "mode": _typed_str(honesty.get("mode")),
            "error_index": error_index,
        },
    )
    if verdict.get("error") == "python" and captured is not None:
        raise captured

    items: list[dict[str, Any]] = []
    for provider_type, fact, judged in zip(registered, item_facts,
                                           verdict["items"], strict=False):
        items.append(
            {
                "type": provider_type,
                "label": judged["label"]
                if judged["label"] is not None
                else provider_type,
                "registered": True,
                "configured": judged["configured"],
                "active": judged["active"],
                "required_env": list(fact["required_env"]),
                # 逐项的诚实性判据。`configured` 只说明"环境变量齐了"，这一项才
                # 说明"调用出去会不会得到假结果"—— 两者不可互相替代，界面必须分开显示。
                "is_mock": judged["is_mock"],
                "is_active_provider_mock": judged["is_active_provider_mock"],
            }
        )

    return {
        "registered_count": verdict["registered_count"],
        "configured_count": verdict["configured_count"],
        "active": active,
        "items": items,
        # 顶层再放一份，供只想问"现在整个系统是不是假的"的调用方一次取到，
        # 免得为了这一个布尔去翻 providers.active。
        "mode": honesty.get("mode") if isinstance(honesty.get("mode"), str) else None,
        "simulated": honesty.get("simulated") if isinstance(honesty.get("simulated"), bool) else None,
    }


def prewarm_roster_payload() -> bool:
    """后台预热整条名册路径：员工存储 / 注册表 YAML / 服务商实例。

    首个 ``/v1/dashboard/roster`` 除了 ``EmployeeStore`` 之外，还会首次导入
    ``yaml``、构造 provider 单例并读取模型配置（实测首次约 200ms）。这些
    都是一次性成本，挪到 lifespan 的后台线程即可；失败只记录，不影响服务。
    """
    ok = prewarm_employee_store()
    for step in (load_registry, provider_status):
        try:
            step()
        except Exception as exc:  # pragma: no cover - 依赖缺失时的降级
            logger.warning("roster prewarm step %s failed: %s", step.__name__, exc)
            ok = False
    return ok


def _build_real_employees() -> list[dict[str, Any]]:
    """从 ``EmployeeStore`` 重建真实持久化员工列表。

    返回对象形如::

        {"id", "name", "agent_count", "agents":[{"id","agent_type","status"}],
         "total_tasks_submitted","total_tasks_completed","total_tasks_failed"}

    ``id`` 与 ``name`` 同源：store 以员工名作为持久化键，因此该员工在真实
    库中的可追溯身份就是其名称，这里在 ``id`` 键下如实透出。

    若 store 文件缺失、``employee_store`` 不可导入、或任意员工加载失败，
    一律返回 ``[]``（并打 warning）—— **持久化失败绝不能让名册端点崩溃**。
    """
    try:
        store = _employee_store()()
    except Exception as exc:  # pragma: no cover - import/init guard
        logger.warning("employee_store unavailable, real_employees=[]: %s", exc)
        return []

    try:
        # 只读摘要：直接读 JSON，不构造 Employee/Agent —— 后者会在
        # ``enable_observability=True`` 时导入 knowledge.memory（mem0 链）。
        from src.common.roster_value import clean_employee_rows
        return clean_employee_rows(store.list_summaries())
    except Exception as exc:
        logger.warning("list_summaries failed, real_employees=[]: %s", exc)
        return []


def build_roster_payload() -> dict[str, Any]:
    """构建名册响应 dict（无 fastapi 依赖，供端点与验证脚本共用）。

    关键契约变化（相对旧版）：
    - ``real_employees``：真实持久化员工（来自 ``EmployeeStore``）。
    - ``totals.employees``：只数真实员工 == ``len(real_employees)``，
      **不再** 把 kernel/能力层模块算作员工。
    - ``totals.kernels`` / ``totals.layers``：仍是注册表计数（14/14）。
    - ``totals.registry_entries``：保留 ``kernels + layers`` 这一真实数字，
      但它**只是注册表条目数**，不再是"员工数"。
    - ``kernels`` / ``layers`` / ``domains`` / ``bands`` / ``providers`` 等
      原样保留，保证 UI 不被破坏（仅语义上从"员工"降级为"注册表信息"）。
    """
    registry = load_registry()
    try:
        providers = provider_status()
    except Exception as exc:
        logger.warning("provider_status failed: %s", exc, exc_info=True)
        providers = {
            "registered_count": 0,
            "configured_count": 0,
            "active": {},
            "items": [],
            "error": "服务商清单暂时读不到，请稍后重试。",
        }

    kernels = registry.get("kernels") or []
    layers = registry.get("layers") or []
    real_employees = _build_real_employees()

    verdict = _roster_call(
        "totals",
        {
            "kernels": len(kernels),
            "layers": len(layers),
            "employees": len(real_employees),
            "available_truthy": bool(registry.get("available")),
        },
    )

    return {
        "generated_at": time.time(),
        "source": str(REGISTRY_PATH.name),
        "available": verdict["available"],
        "error": registry.get("error"),
        "version": registry.get("version"),
        "declared_totals": registry.get("declared_totals", {}),
        "totals": verdict["totals"],
        "real_employees": real_employees,
        "kernels": kernels,
        "layers": layers,
        "domains": registry.get("domains", []),
        "bands": registry.get("bands", []),
        "providers": providers,
    }
