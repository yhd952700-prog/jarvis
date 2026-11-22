"""Google Sheets 官方接口适配器（S3-3 连接收口）。

走 Google Sheets API v4 官方接口（``https://sheets.googleapis.com/v4``），
凭据**复用** ``google_workspace.py`` 的既有 Google 凭据链：同一个 OAuth
access token、同一个环境变量 ``LIUHAO_GOOGLE_ACCESS_TOKEN``，不另起
凭据体系（token 需带 spreadsheets 作用域，由机主在设置页授权时一并授予）。

能力：
* 读表（读类）：``get_values(spreadsheet_id, range_)`` 按范围读；
* 写表（写类）：``append_values`` 追加行、``update_values`` 更新范围。
  写类操作在 ``WRITE_OPERATIONS`` 里显式标注，并经 ``WriteApprovalGate``
  审批门：未批不写、无审批通道默认拒绝（fail-closed）。

诚实规则（与 google_workspace 一致）：没配 token 时抛人话错误，不返回
假数据；厂商错误体（``{"error": {"code", "message", "status"}}``）映射成
人话报错，不把原始错误码直接甩给机主。
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import quote

from .approval_gate import WriteApprovalGate, decision_approval_checker
from .base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
)
from .google_workspace import NotConfiguredError, _env, GOOGLE_ACCESS_TOKEN_ENV

SHEETS_BASE = "https://sheets.googleapis.com/v4"

#: 写类操作清单（审批口径标注）：这些方法必须过审批门。
WRITE_OPERATIONS = ("append_values", "update_values")
#: 读类操作清单。
READ_OPERATIONS = ("get_values",)


def _human_error(status_code: int, body: Any) -> str:
    """把 Sheets API 错误体翻成人话。"""
    err = body.get("error") if isinstance(body, dict) else None
    if isinstance(err, dict):
        status = str(err.get("status") or "")
        message = str(err.get("message") or "")
        if status == "PERMISSION_DENIED":
            return ("Google Sheets 拒绝了这次访问：当前 Google 账号没有这张表的权限，"
                    "或令牌缺少 spreadsheets 作用域。请确认表格已共享给该账号、授权时勾选了电子表格权限。")
        if status == "NOT_FOUND" or status_code == 404:
            return "找不到这张电子表格：请核对 spreadsheet_id 是否正确、表格是否已被删除。"
        if status == "INVALID_ARGUMENT":
            return f"请求参数不对：{message or '范围（range）写法可能有误，请核对工作表名与范围。'}"
        if status == "UNAUTHENTICATED" or status_code == 401:
            return "Google 令牌已失效或未授权：请在设置 → 连接里重新完成 Google 授权。"
        if status == "RESOURCE_EXHAUSTED" or status_code == 429:
            return "Google Sheets 调用太频繁被限流了：请稍等一会儿再重试。"
        if message:
            return f"Google Sheets 返回错误（{status or status_code}）：{message}"
    if status_code == 401:
        return "Google 令牌已失效或未授权：请在设置 → 连接里重新完成 Google 授权。"
    if status_code == 404:
        return "找不到这张电子表格：请核对 spreadsheet_id 是否正确、表格是否已被删除。"
    if status_code == 429:
        return "Google Sheets 调用太频繁被限流了：请稍等一会儿再重试。"
    return f"Google Sheets 请求失败（HTTP {status_code}），请稍后重试；若反复出现请把发生时间报给管理员。"


class GoogleSheetsAdapter(BaseIntegrationAdapter):
    """Google Sheets API v4 适配器（凭据链与 google_workspace 共用）。"""

    def __init__(self, config: IntegrationConfig,
                 approval_gate: Optional[WriteApprovalGate] = None,
                 transport: Any = None) -> None:
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.OAUTH
        if not config.base_url:
            config.base_url = SHEETS_BASE
        super().__init__(config)
        # transport 注入（测试用假传输/本地 stub）；也可经 config.extra 传入。
        self._transport = transport if transport is not None else config.extra.get("transport")
        self._approval_gate = approval_gate or WriteApprovalGate(
            checker=config.extra.get("approval_checker") or decision_approval_checker
            if config.extra.get("use_decision_approval", True) else None
        )

    # ------------------------------------------------------------------
    # 凭据（复用 google_workspace 凭据链）
    # ------------------------------------------------------------------

    def _token(self) -> str:
        token = (self.config.access_token or self.config.api_key
                 or _env(GOOGLE_ACCESS_TOKEN_ENV)).strip()
        if not token:
            raise IntegrationError(
                "Google 账号还没接通：请先在设置 → 连接里完成 Google 授权"
                "（或填 LIUHAO_GOOGLE_ACCESS_TOKEN），再使用电子表格。",
                adapter_name=self.config.name,
            )
        return token

    def _external_credentials_present(self) -> bool:
        # 本适配器凭据复用 google_workspace 凭据链（config 或 env token），
        # 中央预检（base_adapter._validate_credentials）靠这一钩子识别。
        try:
            return bool(self._token())
        except Exception:
            return False

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._token()}",
                "Content-Type": "application/json"}

    # ------------------------------------------------------------------
    # Base 接口
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        try:
            self._token()
        except IntegrationError:
            self._status = ConnectionStatus.ERROR
            raise
        self._status = ConnectionStatus.CONNECTED
        self._connected_at = time.time()
        return True

    def disconnect(self) -> bool:
        self._status = ConnectionStatus.DISCONNECTED
        return True

    def is_connected(self) -> bool:
        return self._status == ConnectionStatus.CONNECTED

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "route": "official_api",
            "api": "Google Sheets API v4",
            "write_operations": list(WRITE_OPERATIONS),
            "approval_channel": self._approval_gate.has_channel,
        })

    def test_connection(self) -> bool:
        try:
            self._token()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # HTTP  plumbing
    # ------------------------------------------------------------------

    def _request(self, method: str, path: str,
                 params: Optional[Dict[str, Any]] = None,
                 json_body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        import httpx

        # 先解 headers（含 token）：未接通时让本适配器的人话报错（指路
        # Google 授权）先于中央凭据预检的通用文案触发。
        headers = self._headers()
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(path)
        self._log_request(method, url, headers, json_body)
        kwargs: Dict[str, Any] = {"timeout": float(self.config.timeout), "trust_env": False}
        if self._transport is not None:
            kwargs["transport"] = self._transport
        with httpx.Client(**kwargs) as client:
            resp = client.request(method, url, headers=headers,
                                  params=params or {}, json=json_body)
        self._log_response(method, url, resp.status_code, resp.text[:500])
        try:
            body = resp.json()
        except Exception:
            body = {}
        if resp.status_code >= 400:
            raise self._handle_error(_human_error(resp.status_code, body),
                                     status_code=resp.status_code,
                                     response_body=resp.text[:500])
        return body if isinstance(body, dict) else {}

    # ------------------------------------------------------------------
    # 读类
    # ------------------------------------------------------------------

    def get_values(self, spreadsheet_id: str, range_: str) -> List[List[str]]:
        """按范围读表：返回二维字符串数组（空单元格为 ""）。"""
        path = f"spreadsheets/{quote(spreadsheet_id, safe='')}/values/{quote(range_, safe='')}"
        data = self._request("GET", path)
        values = data.get("values") or []
        return [[str(c) for c in row] for row in values]

    # ------------------------------------------------------------------
    # 写类（标注 write，必过审批门）
    # ------------------------------------------------------------------

    def append_values(self, spreadsheet_id: str, range_: str,
                      values: Sequence[Sequence[Any]],
                      approval_id: Optional[str] = None,
                      value_input_option: str = "USER_ENTERED") -> Dict[str, Any]:
        """追加行（写类）：先过审批门，通过后才发请求。"""
        self._approval_gate.require("sheets.append_values", approval_id,
                                    adapter_name=self.config.name)
        path = (f"spreadsheets/{quote(spreadsheet_id, safe='')}"
                f"/values/{quote(range_, safe='')}:append")
        data = self._request("POST", path,
                             params={"valueInputOption": value_input_option},
                             json_body={"range": range_,
                                        "values": [list(r) for r in values]})
        updates = data.get("updates") or {}
        return {"spreadsheet_id": str(data.get("spreadsheetId") or spreadsheet_id),
                "updated_range": str(updates.get("updatedRange") or ""),
                "updated_rows": int(updates.get("updatedRows") or 0),
                "updated_cells": int(updates.get("updatedCells") or 0)}

    def update_values(self, spreadsheet_id: str, range_: str,
                      values: Sequence[Sequence[Any]],
                      approval_id: Optional[str] = None,
                      value_input_option: str = "USER_ENTERED") -> Dict[str, Any]:
        """更新范围（写类）：先过审批门，通过后才发请求。"""
        self._approval_gate.require("sheets.update_values", approval_id,
                                    adapter_name=self.config.name)
        path = f"spreadsheets/{quote(spreadsheet_id, safe='')}/values/{quote(range_, safe='')}"
        data = self._request("PUT", path,
                             params={"valueInputOption": value_input_option},
                             json_body={"range": range_,
                                        "values": [list(r) for r in values]})
        return {"spreadsheet_id": str(data.get("spreadsheetId") or spreadsheet_id),
                "updated_range": str(data.get("updatedRange") or ""),
                "updated_rows": int(data.get("updatedRows") or 0),
                "updated_cells": int(data.get("updatedCells") or 0)}


__all__ = ["GoogleSheetsAdapter", "SHEETS_BASE", "WRITE_OPERATIONS", "READ_OPERATIONS"]
