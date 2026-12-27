"""Notion 只读调用面（Step 1 Notion 小建造，2026-12-02）。

复用已有的 ``src.integrations.notion_adapter.NotionAdapter``（982 行，
Notion 官方 REST API，``https://api.notion.com/v1/``），本轮只做**读**：
搜索页面/数据库、取单个页面。**不做写操作**（不建页、不改属性、
不写块——写操作随审批门控后通，本轮不暴露）。

凭证只走连接中心 notion 连接（API Key 型：Notion 内部 Integration
的 secret token，存 vault ``connctr/notion``，``owner_access_token``
取裸 token；Notion token 默认不过期）。没有 token 时抛未接通，
不编页面数据。

``search_notion`` / ``get_notion_page`` 接受注入的 ``client``（测试
用假对象，不碰真网）；不注入时按中心 token 建真适配器——但**构造
时不联网**，只有调用方法时才发请求。
"""

from __future__ import annotations

from typing import Any, Dict

from src.common.notion_value import (
    crm_limit_or_raise, ntn_dict_value, ntn_id_or_raise,
    ntn_id_value, ntn_query_or_raise, ntn_text_value,
    ntn_url_value,
)

from .center_status import center_connected, connection_status_dict


def is_notion_configured(center: Any = None, space_id: Any = None) -> bool:
    """连接中心 notion 已连接即算接通。"""
    return center_connected(center, "notion", space_id)


def notion_status(center: Any = None, space_id: Any = None) -> Dict[str, Any]:
    """Notion 接通状态（给设置页与 ``/v1/connections`` 用）。"""
    configured = center_connected(center, "notion", space_id)
    return connection_status_dict(
        configured,
        route_label="Notion 官方 REST API（api.notion.com，内部 Integration token，只读）",
        source="connection_center" if configured else "",
        missing=[] if configured else ["notion_integration_token"],
        setup_steps=[
            "在 Notion → 设置 → 连接/Integration → 新建一个内部 Integration（Internal integration），复制它的 secret token（ntn_…，只显示一次）。",
            "把 token 填进 Jarvis 连接中心（Notion 连接表单），提交后会实测 GET users/me 校验。",
            "把要给 Jarvis 用的页面/数据库分享给这个 Integration（页面右上角 Share → 选该 Integration）；不分享的页面 Jarvis 看不到，这是 Notion 的权限模型，不是故障。",
            "搜索与取页是只读的：能查已分享的页面/数据库，不能代你建页、改属性、写块。",
        ],
    )


def _default_center() -> Any:
    """默认连接中心（与网关 get_center() 同一默认库路径）。"""
    from .connection_center import ConnectionCenter

    return ConnectionCenter()


def _default_client(center: Any = None, space_id: Any = None) -> Any:
    """建真适配器（构造不联网；没接通时抛未接通）。

    token 只取连接中心 notion 连接（``owner_access_token`` 取裸
    token，Notion token 默认不过期）。没接通时抛未接通，不编数据。
    """
    center = center if center is not None else _default_center()
    try:
        from .connect_apps import account_token
        token = account_token(center, "notion", space_id)
    except Exception as exc:
        raise RuntimeError(
            "Notion 还没接通：请先在 Notion 里建一个内部 Integration，"
            "把它的 secret token 填进 Jarvis 连接中心。"
        ) from exc
    if not token:
        raise RuntimeError(
            "Notion 还没接通：请先在 Notion 里建一个内部 Integration，"
            "把它的 secret token 填进 Jarvis 连接中心。"
        )
    from .base_adapter import AuthType, IntegrationConfig
    from .notion_adapter import NotionAdapter

    return NotionAdapter(
        IntegrationConfig(
            name="notion",
            base_url="https://api.notion.com/v1/",
            auth_type=AuthType.BEARER_TOKEN,
            access_token=token,
        )
    )


def _entity_out(entity: Any) -> Dict[str, Any]:
    """页面/数据库对外形状唯一判定（backend-five23）：两处此前
    逐字复制 id/title/url/archived 提取。"""
    # 容器 id/title/url 不 repr 骑行、javascript: 不骑行、
    # archived="false" 不读真（notion-check 20261226）。
    return {
        "id": ntn_id_value(getattr(entity, "id", "")),
        "title": ntn_text_value(getattr(entity, "title", "")),
        "url": ntn_url_value(getattr(entity, "url", "")),
        "archived": getattr(entity, "archived", False) is True,
    }


_page_out = _entity_out
_database_out = _entity_out


def search_notion(
    query: str,
    *,
    client: Any = None,
    center: Any = None,
    page_size: int = 20,
    space_id: Any = None,
) -> Dict[str, Any]:
    """搜已分享的页面与数据库（只读）：返回标题与链接，不编数据。

    ``client`` 供测试注入假适配器；不传时按中心 token 建真适配器。
    上游调不通时把错误如实带在 ``error`` 里，两个列表为空——不编结果。
    """
    try:
        query = ntn_query_or_raise(query)
        page_size = crm_limit_or_raise(page_size, 100)
    except ValueError as exc:
        return {"status": "error", "error": str(exc)[:300],
                "pages": [], "databases": []}
    adapter = client if client is not None else _default_client(center=center, space_id=space_id)
    try:
        pages, _, _ = adapter.search_pages(query, page_size=page_size)
        databases, _, _ = adapter.search_databases(query, page_size=page_size)
    except Exception as exc:  # noqa: BLE001 - 上游错误如实回，不炸
        return {"status": "error", "error": str(exc)[:300], "pages": [], "databases": []}
    return {
        "status": "ok",
        "query": query,
        "pages": [_page_out(p) for p in pages],
        "databases": [_database_out(d) for d in databases],
    }


def get_notion_page(
    page_id: str,
    *,
    client: Any = None,
    center: Any = None,
    space_id: Any = None,
) -> Dict[str, Any]:
    """取单个已分享页面（只读）：标题、链接、属性与时间。

    ``client`` 供测试注入假适配器；不传时按中心 token 建真适配器。
    上游错误（包括页面不存在 404）直接抛，由网关按状态码映射——
    不在这里吞成假数据。
    """
    page_id = ntn_id_or_raise(page_id, "page_id")
    adapter = client if client is not None else _default_client(center=center, space_id=space_id)
    page = adapter.get_page(page_id)
    out = _page_out(page)
    out["properties"] = ntn_dict_value(
        getattr(page, "properties", {}))
    out["created_time"] = ntn_text_value(
        getattr(page, "created_time", ""), 64)
    out["last_edited_time"] = ntn_text_value(
        getattr(page, "last_edited_time", ""), 64)
    return out
