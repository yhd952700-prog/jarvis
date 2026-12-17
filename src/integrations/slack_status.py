"""Slack 接通状态与默认客户端（Step 1 Slack 小建造，2026-12-02）。

复用已有的 ``src.integrations.slack_adapter.SlackAdapter``（Slack Web
API，``https://slack.com/api``），只做**连接中心接线**：状态查询与
建真适配器。发消息与取频道历史由网关端点调适配器（写操作过中央
审批门，见 ``src/gateway/connections.py``）；入站接收由
``src/gateway/slack.py`` 调适配器的验签/解析原语。

凭证只认连接中心 ``connctr/slack``（Bot Token + Signing Secret，
``connect_slack`` 存盘）：**不走 OAuth、不走环境变量**。Bot Token
默认不过期、无 refresh_token（``token_non_expiring``，与 GitHub
同款口径）。两路都没有时抛未接通，不编数据。

``_default_client`` 接受注入的 ``center``（测试用内存中心）；不注入
时按需建默认中心。构造时不联网，只有调用 ``send_text`` 等方法时
才发请求。适配器没有真实调用开关：调用方法即发请求，唯一的守门
是中央审批门（写方法）与连接状态（未接通时网关报 409）。
"""

from __future__ import annotations

from typing import Any, Dict, Optional


def _center_slack_connected(center: Any, space_id: Any = None) -> bool:
    """连接中心 slack 是否已连接。中心未传/不可用时 False。"""
    if center is None:
        return False
    try:
        entry = (center.get("slack", space_id=space_id)
                 if space_id is not None else center.get("slack"))
    except Exception:
        return False
    return bool(entry) and entry.get("status") == "connected"


def is_slack_configured(center: Any = None, space_id: Any = None) -> bool:
    """连接中心 slack 已连接即算接通（Bot Token + Signing Secret 双凭据）。"""
    return _center_slack_connected(center, space_id)


def slack_status(center: Any = None, space_id: Any = None) -> Dict[str, Any]:
    """Slack 接通状态（给设置页与 ``/v1/connections`` 用）。"""
    configured = _center_slack_connected(center, space_id)
    return {
        "configured": configured,
        "status": "configured" if configured else "not_configured",
        "route": "official_api",
        "route_label": "Slack 官方 Web API（slack.com/api，Bot Token）",
        "risk": "low",
        "source": "connection_center" if configured else "",
        "missing": [] if configured else ["connctr/slack"],
        "setup_steps": [
            "在 api.slack.com/apps 建一个 Slack App（从零新建，不用任何模板）"
            "，在 OAuth & Permissions 里给 Bot Token 加权限：channels:history、"
            "channels:read、chat:write、users:read、files:write、app_mentions:read，"
            "把 App 装进工作区。",
            "把 Bot User OAuth Token（以 xoxb- 开头）和 Basic Information 里"
            "的 Signing Secret 填进设置 → 连接中心 → 连接 Slack。",
            "发消息要过审批：网关发消息端点须带一张已批准的审批单号，"
            "没批就发不出去；读频道历史不用审批。",
            "入站（Events API + 交互回调）收到事件后只验签、只解析、不代发"
            "任何消息；要回消息须另走审批过的发消息端点。",
        ],
    }


def _default_center() -> Any:
    """默认连接中心（与网关 get_center() 同一默认库路径）。"""
    from .connection_center import ConnectionCenter

    return ConnectionCenter()


def _default_client(center: Any = None, space_id: Any = None) -> Any:
    """建真适配器（构造不联网；没接通时抛未接通）。

    只认连接中心 ``connctr/slack`` 双凭据：Bot Token 作 Bearer，
    Signing Secret 作 webhook_secret（入站验签用）。两路都没有时
    抛未接通，不编数据。
    """
    center = center if center is not None else _default_center()
    try:
        creds = (center.slack_credentials(space_id=space_id)
                 if space_id is not None else center.slack_credentials())
    except Exception as exc:
        raise RuntimeError(
            "Slack 还没接通：请先在连接中心连 Slack（Bot Token + Signing Secret）。"
        ) from exc
    if not creds:
        raise RuntimeError(
            "Slack 还没接通：请先在连接中心连 Slack（Bot Token + Signing Secret）。"
        )
    from .base_adapter import AuthType, IntegrationConfig
    from .slack_adapter import SlackAdapter

    return SlackAdapter(
        IntegrationConfig(
            name="slack",
            base_url="https://slack.com/api",
            auth_type=AuthType.BEARER_TOKEN,
            api_key=creds["bot_token"],
            webhook_secret=creds["signing_secret"],
        )
    )
