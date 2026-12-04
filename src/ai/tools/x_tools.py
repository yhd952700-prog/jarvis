"""Bot 可调用的 X 实时工具：只读 X（能力阶段，宪章决定 ④ 第六项）。

本模块只提供**两件工具函数**；工具的注册（Tool 对象、schema、分档）
走既有插件工具口径，见 ``plugin_tools.build_plugin_tools()`` 与
``src/gateway/chat_tool_settings.py`` 的 ``CHAT_TOOL_GRADES``。

两件工具（capability ``x.*``）：
================  =================================  ======================
``x_search_recent`` 关键词搜近期帖子（近 7 天，X API v2）
``x_user_timeline`` 指定账号时间线（先查 id 再取帖子）
================  =================================  ======================

诚实边界（不假装）：
- 无凭证时 success False + status ``not_configured``，不编数据、
  不静默返回空列表；接法与费用见 docs/X.md。
- 每次成功调用都报本次预估费用（``estimated_cost_usd``，按 X 官方
  pay-per-use 价目算：帖子读 $0.005/条、用户读 $0.010/个）。
- 只读：本模块没有任何发帖/转推/关注的接口，调用也发不出去。
- 返回的帖子带 ``live: true``；未接通 live 时工具直接失败，不会
  用 fixture 冒充实时数据（fixture 只存在于测试文件里）。
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.x.client import XApiError, XClient, XNotConfiguredError, XRateLimitedError


def _ok(payload: Dict[str, Any]) -> Dict[str, Any]:
    out = {"success": True}
    out.update(payload)
    return out


def _fail(status: str, error: str) -> Dict[str, Any]:
    return {"success": False, "status": status, "error": error}


def _run(callable_fn: Any) -> Dict[str, Any]:
    try:
        result = callable_fn()
    except XNotConfiguredError as exc:
        return _fail("not_configured", str(exc))
    except XRateLimitedError as exc:
        return _fail("rate_limited", str(exc))
    except XApiError as exc:
        return _fail("failed", str(exc))
    except ValueError as exc:
        return _fail("failed", str(exc))
    except Exception as exc:  # noqa: BLE001 - 诚实失败，不编结果
        return _fail("failed", str(exc)[:300])
    payload = result.to_dict()
    payload["status"] = "ok"
    return _ok(payload)


def x_search_recent(
    query: str = "",
    max_results: int = 10,
    _client: Optional[XClient] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """关键词搜近期帖子（近 7 天，X API v2；无凭证诚实报错）。"""
    def _call() -> Any:
        client = _client if _client is not None else XClient.from_env()
        return client.search_recent(query, max_results)

    out = _run(_call)
    if out.get("success"):
        out["query"] = (query or "").strip()
    return out


def x_user_timeline(
    username: str = "",
    max_results: int = 10,
    _client: Optional[XClient] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """指定账号时间线（先查 id 再取帖子；无凭证诚实报错）。"""
    def _call() -> Any:
        client = _client if _client is not None else XClient.from_env()
        return client.user_timeline(username, max_results)

    out = _run(_call)
    if out.get("success"):
        out["username"] = (username or "").strip().lstrip("@")
    return out
