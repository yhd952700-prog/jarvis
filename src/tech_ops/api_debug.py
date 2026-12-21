"""API 调试薄切片：本地请求构造 / 响应断言（候选入列技术组）。

成熟开源对照：Bruno（MIT）/ Hoppscotch（MIT）/ Insomnia（Apache-2.0）
都是完整桌面/Web 客户端，整包引入等于第二套界面与集合存储，与工作台
定版和单机定位冲突，登记为外部工具候选不内嵌。本切片只做后端能力：
构造请求、受控执行、断言响应，供员工/工作台调用。

安全口径（SSRF 防护，fail-closed）：
* 只许 http/https；URL 内嵌凭据拒绝；方法白名单。
* 回环目标（localhost / 127.0.0.0/8 / ::1）可直接执行——调试本机服务。
* 非回环目标必须同时满足：主机在显式白名单（精确匹配）+ 调用方已
  取得审批（``approved=True``，审批本身走既有审批系统，本模块不自批）。
* 私网/链路本地/元数据地址（IP 字面量或 DNS 解析结果）永远拒绝，
  白名单与审批都绕不过——防 DNS rebinding：解析结果逐个校验，
  任一非公网即拒绝（回环名除外）。
* 不跟随重定向（302 原样返回，防跳内网）；不读环境代理；超时与
  响应体上限钳制；请求头中的凭据不回显。
执行走既有 httpx 单出口 ``src.common.http_client.http_request``。
"""
from __future__ import annotations

import ipaddress
import socket
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import urlparse

from src.common.http_client import http_request
from src.common.loopback import is_loopback_host

_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
MAX_BODY_BYTES = 64 * 1024
MAX_TIMEOUT = 30.0


class ApiDebugError(ValueError):
    """请求不合规 / SSRF 拒绝；消息可直接展示。"""


class ApprovalRequired(ApiDebugError):
    """外发目标在白名单内但尚未取得审批。"""


def _resolve(host: str) -> List[str]:
    """解析主机名全部地址（测试可注入）；失败 fail-closed。"""
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise ApiDebugError(f"主机解析失败: {host}") from exc
    return sorted({info[4][0] for info in infos})


def _check_target(url: str, allowlist: Sequence[str], approved: bool) -> str:
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https"):
        raise ApiDebugError("只许 http/https URL")
    if parsed.username or parsed.password:
        raise ApiDebugError("URL 不许内嵌凭据")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ApiDebugError("URL 缺主机名")
    if is_loopback_host(host):
        return host
    # IP 字面量非回环：私网/链路本地/保留永远拒绝；公网字面量也须白名单+审批
    allowed = {h.strip().lower() for h in (allowlist or ()) if h.strip()}
    if host not in allowed:
        raise ApiDebugError(f"目标主机不在白名单: {host}（仅 localhost 或白名单可调试）")
    if not approved:
        raise ApprovalRequired(f"外发调试 {host} 须先经审批")
    # DNS rebinding 防护：解析结果必须全部为公网地址
    try:
        ipaddress.ip_address(host)
        addrs = [host]
    except ValueError:
        addrs = _resolve(host)
    for addr in addrs:
        ip = ipaddress.ip_address(addr)
        if not ip.is_global:
            raise ApiDebugError(f"目标解析到非公网地址，已拒绝: {host}")
    return host


def _json_path(data: Any, path: str) -> Any:
    cur = data
    for part in (path or "").split("."):
        if not part:
            continue
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            raise KeyError(path)
    return cur


def execute(space_id: str, spec: Dict[str, Any], *,
            expect: Optional[Dict[str, Any]] = None,
            allowlist: Sequence[str] = (),
            approved: bool = False,
            transport: Any = None) -> Dict[str, Any]:
    """执行一次受控 API 调试请求并跑断言。断言失败不抛错、如实回报。"""
    if not (space_id or "").strip():
        raise ApiDebugError("space_id 必填")
    method = str(spec.get("method") or "GET").upper()
    if method not in _METHODS:
        raise ApiDebugError(f"不支持的方法: {method}")
    url = str(spec.get("url") or "")
    host = _check_target(url, allowlist, approved)
    timeout = min(float(spec.get("timeout") or 10.0), MAX_TIMEOUT)
    headers = {str(k): str(v) for k, v in (spec.get("headers") or {}).items()}

    resp = http_request(
        method, url, headers=headers or None,
        params=spec.get("params"), json=spec.get("json"),
        data=spec.get("data"), timeout=timeout, transport=transport,
        follow_redirects=False, trust_env=False,
    )
    body = resp.content[:MAX_BODY_BYTES]
    body_truncated = len(resp.content) > MAX_BODY_BYTES
    try:
        json_body = resp.json()
    except ValueError:
        json_body = None

    assertions: List[Dict[str, Any]] = []
    expect = expect or {}
    if "status" in expect:
        assertions.append({
            "name": "status", "expected": expect["status"],
            "actual": resp.status_code,
            "passed": resp.status_code == expect["status"]})
    if "json_path" in expect:
        try:
            actual = _json_path(json_body, str(expect["json_path"]))
            passed = actual == expect.get("json_equals")
        except KeyError:
            actual, passed = None, False
        assertions.append({
            "name": f"json:{expect['json_path']}",
            "expected": expect.get("json_equals"),
            "actual": actual, "passed": passed})
    if "body_contains" in expect:
        text = body.decode("utf-8", "replace")
        assertions.append({
            "name": "body_contains", "expected": expect["body_contains"],
            "actual": None,
            "passed": str(expect["body_contains"]) in text})

    return {
        "space_id": space_id, "method": method, "host": host,
        "status": resp.status_code,
        "headers": {k: v for k, v in resp.headers.items()
                    if k.lower() not in ("set-cookie",)},
        "body": body.decode("utf-8", "replace"),
        "body_truncated": body_truncated,
        "json": json_body,
        "assertions": assertions,
        "assertions_passed": all(a["passed"] for a in assertions),
    }
