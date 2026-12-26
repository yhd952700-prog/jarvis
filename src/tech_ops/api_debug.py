"""API 调试薄切片：本地请求构造 / 响应断言（候选入列技术组）。

成熟开源对照：Bruno（MIT）/ Hoppscotch（MIT）/ Insomnia（Apache-2.0）
都是完整桌面/Web 客户端，整包引入等于第二套界面与集合存储，与工作台
定版和单机定位冲突，登记为外部工具候选不内嵌。本切片只做后端能力：
构造请求、受控执行、断言响应，供员工/工作台调用。

判定唯一权威是 TS 核心
``sidecar/src/tech-api-debug-judgement.ts``
（双引擎 318A 真移植，判定形态 Paperclip MIT
validators，IPC ``tech.api_debug``）：SSRF 门序
（space/方法/协议/内嵌凭据/主机/回环绕过/白名单/
审批/解析地址公网门）、超时钳制、响应体上限、
断言判定、响应头保留判定。此前 Python 判定已删，
本模块只做探针适配：URL 解析、回环检查、白名单
成员、DNS 解析、地址分类、数值转换、相等/包含/
路径遍历留 Python 数据面；typed facts 进 IPC
（类别码、布尔、数值），URL、主机、头、响应体与
期望值不进 IPC，拒绝方法/主机本地回填旧文案。
信封为调用方真 Space；空 Space 主张走
global_legacy 信封由 TS 核心裁定旧错误。核心
不可用上抛 fail-closed，绝不本地编造判定。
冷路径（gateway/tech_ops_api API 调试端点）。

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

# 公开名保留给既有调用方/测试；判定上限的唯一
# 权威在 TS 核心，本模块不以这两个值做判定
# （响应体切片长度取 TS verdict 的 body_take）。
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


def _envelope(space_id: Any) -> str:
    space = space_id if isinstance(space_id, str) else ""
    return space if space.strip() else "global_legacy"


def _refusal_text(exc: Any, method: str, host: str) -> str:
    """拒绝文案本地回填（旧文案逐字）。"""
    reason = exc.reason
    if reason == "method_unsupported":
        return f"不支持的方法: {method}"
    if reason == "host_not_allowlisted":
        return (f"目标主机不在白名单: {host}"
                "（仅 localhost 或白名单可调试）")
    if reason == "approval_required":
        return f"外发调试 {host} 须先经审批"
    if reason == "non_public_address":
        return f"目标解析到非公网地址，已拒绝: {host}"
    return str(exc)


def execute(space_id: str, spec: Dict[str, Any], *,
            expect: Optional[Dict[str, Any]] = None,
            allowlist: Sequence[str] = (),
            approved: bool = False,
            transport: Any = None) -> Dict[str, Any]:
    """执行一次受控 API 调试请求并跑断言。断言失败不抛错、如实回报。"""
    from src.dual_engine.tech_api_debug_judgement import (
        ApiDebugRefusalError,
        judge,
    )

    envelope = _envelope(space_id)
    # --- 探针：space/方法事实（旧序先于 URL 探针） ---
    space_blank = not (space_id or "").strip()
    method = ""
    method_code = 0
    if not space_blank:
        method = str(spec.get("method") or "GET").upper()
        method_code = (_METHODS.index(method)
                       if method in _METHODS else -1)
    try:
        judge("request_gate", envelope, {
            "space_blank": space_blank,
            "method_code": method_code,
        })
    except ApiDebugRefusalError as exc:
        raise _refusal(exc, method, "") from exc

    # --- 探针：URL/回环/白名单成员事实 ---
    url = str(spec.get("url") or "")
    parsed = urlparse(url)
    host = (parsed.hostname or "").strip().lower()
    loopback = is_loopback_host(host) if host else False
    in_allowlist = False
    if host and not loopback \
            and parsed.scheme in ("http", "https") \
            and not (parsed.username or parsed.password):
        allowed = {h.strip().lower()
                   for h in (allowlist or ()) if h.strip()}
        in_allowlist = host in allowed
    try:
        target = judge("target_gate", envelope, {
            "scheme_code": (0 if parsed.scheme == "http"
                            else 1 if parsed.scheme == "https"
                            else -1),
            "has_credentials": bool(parsed.username
                                    or parsed.password),
            "host_blank": not host,
            "is_loopback": loopback,
            "in_allowlist": in_allowlist,
            "approved": bool(approved),
        })
    except ApiDebugRefusalError as exc:
        raise _refusal(exc, method, host) from exc

    # --- 探针：DNS 解析/地址分类（仅 verdict 要求时） ---
    addr_global: List[bool] = []
    if target["needs_dns"]:
        try:
            ipaddress.ip_address(host)
            addrs = [host]
        except ValueError:
            addrs = _resolve(host)
        addr_global = [bool(ipaddress.ip_address(addr).is_global)
                       for addr in addrs]
    # 转换探针：错误延后到地址门之后重抛，保旧序
    # （DNS/公网门先于 timeout 转换）。
    conv_error = None
    try:
        timeout_value = float(spec.get("timeout") or 10.0)
    except (TypeError, ValueError, OverflowError) as exc:
        conv_error = exc
        timeout_value = 0.0
    try:
        address = judge("address_gate", envelope, {
            "addr_global": addr_global,
            "timeout_s": timeout_value,
        })
    except ApiDebugRefusalError as exc:
        raise _refusal(exc, method, host) from exc
    if conv_error is not None:
        raise conv_error
    timeout = float(address["timeout_s"])
    headers = {str(k): str(v) for k, v in (spec.get("headers") or {}).items()}

    resp = http_request(
        method, url, headers=headers or None,
        params=spec.get("params"), json=spec.get("json"),
        data=spec.get("data"), timeout=timeout, transport=transport,
        follow_redirects=False, trust_env=False,
    )
    # --- 探针：响应头类别事实；截断/保留判定归 TS ---
    header_items = list(resp.headers.items())
    result = judge("result_gate", envelope, {
        "body_len": len(resp.content),
        "header_is_set_cookie": [
            k.lower() == "set-cookie" for k, _v in header_items],
    })
    body = resp.content[:int(result["body_take"])]
    try:
        json_body = resp.json()
    except ValueError:
        json_body = None

    # --- 探针：断言相等/遍历/包含事实（旧序求值） ---
    expect = expect or {}
    has_status = "status" in expect
    status_equal = bool(resp.status_code == expect["status"]) \
        if has_status else False
    has_json_path = "json_path" in expect
    json_actual: Any = None
    json_found = False
    json_equal = False
    if has_json_path:
        try:
            json_actual = _json_path(json_body,
                                     str(expect["json_path"]))
            json_found = True
            json_equal = bool(json_actual
                              == expect.get("json_equals"))
        except KeyError:
            json_actual, json_found, json_equal = None, False, False
    has_body_contains = "body_contains" in expect
    body_contains = False
    if has_body_contains:
        text = body.decode("utf-8", "replace")
        body_contains = str(expect["body_contains"]) in text
    verdict = judge("assertion_gate", envelope, {
        "has_status": has_status,
        "status_equal": status_equal,
        "has_json_path": has_json_path,
        "json_found": json_found,
        "json_equal": json_equal,
        "has_body_contains": has_body_contains,
        "body_contains": body_contains,
    })
    assertions: List[Dict[str, Any]] = []
    for item in verdict["assertions"]:
        kind = int(item["kind_code"])
        if kind == 0:
            assertions.append({
                "name": "status", "expected": expect["status"],
                "actual": resp.status_code,
                "passed": bool(item["passed"])})
        elif kind == 1:
            assertions.append({
                "name": f"json:{expect['json_path']}",
                "expected": expect.get("json_equals"),
                "actual": json_actual,
                "passed": bool(item["passed"])})
        else:
            assertions.append({
                "name": "body_contains",
                "expected": expect["body_contains"],
                "actual": None,
                "passed": bool(item["passed"])})

    return {
        "space_id": space_id, "method": method, "host": host,
        "status": resp.status_code,
        "headers": {header_items[i][0]: header_items[i][1]
                    for i in result["keep_header_indices"]},
        "body": body.decode("utf-8", "replace"),
        "body_truncated": bool(result["body_truncated"]),
        "json": json_body,
        "assertions": assertions,
        "assertions_passed": bool(verdict["assertions_passed"]),
    }


def _refusal(exc: Any, method: str, host: str) -> ApiDebugError:
    """TS 拒绝翻译回旧异常类型与文案。"""
    text = _refusal_text(exc, method, host)
    if exc.reason == "approval_required":
        return ApprovalRequired(text)
    return ApiDebugError(text)
