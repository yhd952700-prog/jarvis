"""贾维斯之间协作（V3-V10 下一档 E，2026-12-19）。

协议唯一权威 = 官方 a2a-sdk（Agent2Agent，Apache-2.0）的 protobuf
类型；本包只做 Jarvis 侧的对端登记、谈事账本与审批门，不手写协议
schema 第二实现。对外发送永远先建 workflow_approvals 审批，批准后
才真正发出；入站请求只登记待批，绝不自动执行。
"""

from .core import (
    FederationError,
    build_agent_card,
    dispatch_approved,
    federation_status,
    list_negotiations,
    list_peers,
    parse_agent_card,
    propose_message,
    receive_inbound,
    register_peer,
)

__all__ = [
    "FederationError",
    "build_agent_card",
    "dispatch_approved",
    "federation_status",
    "list_negotiations",
    "list_peers",
    "parse_agent_card",
    "propose_message",
    "receive_inbound",
    "register_peer",
]
