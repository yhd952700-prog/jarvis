"""
Gateway Module for Jarvis AI OS

FastAPI-based API Gateway serving as the unified entry point for all services.
Provides REST + WebSocket endpoints, rate limiting, request validation,
and health check endpoints.

Exports:
- app: FastAPI application instance
- get_app(): Create app instance
"""

# 必须在导入 ``main`` 之前先拿到时钟基准：``from .main import`` 会连带导入
# FastAPI 与全部 router，并在模块末尾创建 app —— 这正是"冷启动 15 秒"里
# 最容易被误算成"解释器很慢"的那一段。
from . import startup_profile as _startup_profile

_startup_profile.enable_from_env()
_startup_profile.mark("进入 src.gateway 包")

# ``app`` / ``get_app`` 懒加载（PEP 562），不在包导入期急切构建：
# 包外模块先导入 gateway 子模块时（例如 src.api.avatar_state_api 导入
# src.gateway.account_context），急切构建会让 get_app() 回头导入那个
# 尚在部分初始化的模块并取其 router，构成循环导入（C-1 导入扫描按
# 路径排序先碰 src.api.* 即爆；先导入 gateway.main 的启动顺序则不爆，
# 故日常启动掩盖了它）。子模块导入只应加载子模块本身；真正取
# ``app`` / ``get_app`` 时才构建，与旧的对外 API 完全一致。
_LAZY_EXPORTS = ("app", "get_app")


def __getattr__(name):
    if name in _LAZY_EXPORTS:
        from . import main as _main

        _startup_profile.mark("包导入完成（main + app 已构建）")
        return getattr(_main, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS))


__all__ = ["get_app", "app", "startup_profile"]
