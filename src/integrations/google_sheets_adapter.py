"""Google Sheets 官方接口适配器（S3-3 连接收口）。

走 Google Sheets API v4 官方接口（``https://sheets.googleapis.com/v4``），
凭据**复用** ``google_workspace.py`` 的既有 Google 凭据链：同一个 OAuth
access token、同一个环境变量 ``JARVIS_GOOGLE_ACCESS_TOKEN``，不另起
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

from typing import Any, Dict, List, Optional, Sequence

from .approval_gate import WriteApprovalGate, default_gate
from .base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
)
from src.common.path_quote import quote_segment
from src.common.google_value import (
    gw_id_or_raise, gw_range_or_raise, gw_response_json,
    gw_sheet_values, gw_sheet_write_out, gw_text_value,
    gw_token_value, gw_values_or_raise)

from .google_workspace import (
    _env, _env_fallback_revoked, GOOGLE_ACCESS_TOKEN_ENV)

SHEETS_BASE = "https://sheets.googleapis.com/v4"

#: 写类操作清单（审批口径标注）：这些方法必须过审批门。
WRITE_OPERATIONS = ("append_values", "update_values")
#: 读类操作清单。
READ_OPERATIONS = ("get_values",)


def _human_error(status_code: int, body: Any) -> str:
    """把 Sheets API 错误体翻成人话。"""
    if type(status_code) is not int:
        status_code = 0
    err = dict.get(body, "error") if type(body) is dict else None
    if type(err) is dict:
        status = gw_text_value(dict.get(err, "status"), 128)
        message = gw_text_value(dict.get(err, "message"), 500)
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


def _value_input_option(value: Any) -> str:
    if type(value) is str and value == "USER_ENTERED":
        return "USER_ENTERED"
    if type(value) is str and value == "RAW":
        return "RAW"
    raise ValueError("invalid sheets value_input_option")


class GoogleSheetsAdapter(BaseIntegrationAdapter):
    """Google Sheets API v4 适配器（凭据链与 google_workspace 共用）。"""

    def __init__(self, config: IntegrationConfig,
                 approval_gate: Optional[WriteApprovalGate] = None,
                 transport: Any = None) -> None:
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.OAUTH
        # google-check-b: the Google bearer token only ever goes to
        # the official Sheets host; a supplied/tampered base_url
        # must not redirect it.
        config.base_url = SHEETS_BASE
        super().__init__(config)
        extra = config.extra if type(config.extra) is dict else {}
        # transport 注入（测试用假传输/本地 stub）；也可经 config.extra 传入。
        self._transport = transport if transport is not None else dict.get(extra, "transport")
        if type(approval_gate) is WriteApprovalGate:
            self._approval_gate = approval_gate
        elif dict.get(extra, "use_decision_approval", True) is False:
            self._approval_gate = WriteApprovalGate()
        elif dict.get(extra, "approval_checker"):
            self._approval_gate = WriteApprovalGate(
                checker=dict.get(extra, "approval_checker"))
        else:
            # 默认门带消费面：绑 operation、过期、一单一次。
            self._approval_gate = default_gate()

    # ------------------------------------------------------------------
    # 凭据（复用 google_workspace 凭据链）
    # ------------------------------------------------------------------

    def _gate(self) -> WriteApprovalGate:
        gate = self.__dict__.get("_approval_gate")
        if type(gate) is not WriteApprovalGate:
            # Tampered/fake gate never approves: fail closed with a
            # channel-less real gate.
            return WriteApprovalGate()
        return gate

    def _token(self) -> str:
        cfg = self.__dict__.get("config")
        fields = getattr(cfg, "__dict__", {}) if cfg is not None else {}
        token = gw_token_value(fields.get("access_token")) or \
            gw_token_value(fields.get("api_key")) or ""
        if not token and not _env_fallback_revoked(None, "gmail"):
            token = gw_token_value(_env(GOOGLE_ACCESS_TOKEN_ENV)) or ""
        if not token:
            raise IntegrationError(
                "Google 账号还没接通：请先在设置 → 连接里完成 Google 授权"
                "（或填 JARVIS_GOOGLE_ACCESS_TOKEN），再使用电子表格。",
                adapter_name=gw_text_value(fields.get("name"), 128) or None,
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
        return self._connect_via_token()

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "route": "official_api",
            "api": "Google Sheets API v4",
            "write_operations": list(WRITE_OPERATIONS),
            "approval_channel": self._gate().has_channel is True,
        })

    _probe_via_token = True

    # ------------------------------------------------------------------
    # HTTP  plumbing
    # ------------------------------------------------------------------

    def _request(self, method: str, path: str,
                 params: Optional[Dict[str, Any]] = None,
                 json_body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from src.common.http_client import httpx_client

        # 先解 headers（含 token）：未接通时让本适配器的人话报错（指路
        # Google 授权）先于中央凭据预检的通用文案触发。
        headers = self._headers()
        self._check_rate_limit()
        self._mark_request()
        url = SHEETS_BASE + "/" + path.lstrip("/")
        self._log_request(method, url, headers, json_body)
        raw_timeout = getattr(self.__dict__.get("config"), "__dict__", {}).get("timeout")
        timeout = float(raw_timeout) if type(raw_timeout) in (int, float) \
            and raw_timeout == raw_timeout and 0 < raw_timeout <= 300 else 30.0
        kwargs: Dict[str, Any] = {"timeout": timeout, "trust_env": False}
        if self._transport is not None:
            kwargs["transport"] = self._transport
        with httpx_client(kwargs.pop('transport', None), **kwargs) as client:
            resp = client.request(method, url, headers=headers,
                                  params=params or {}, json=json_body)
        status_code = resp.status_code if type(resp.status_code) is int else 0
        resp_text = resp.text if type(resp.text) is str else ""
        self._log_response(method, url, status_code, resp_text[:500])
        body = gw_response_json(resp)
        if status_code >= 400 or status_code == 0:
            raise self._handle_error(
                _human_error(status_code, body),
                status_code=status_code,
                response_body=gw_text_value(resp_text, 500))
        return body

    # ------------------------------------------------------------------
    # 读类
    # ------------------------------------------------------------------

    def get_values(self, spreadsheet_id: str, range_: str) -> List[List[str]]:
        """按范围读表：返回二维字符串数组（空单元格为 ""）。"""
        clean_id = gw_id_or_raise(spreadsheet_id, "spreadsheet_id")
        clean_range = gw_range_or_raise(range_)
        path = f"spreadsheets/{quote_segment(clean_id)}/values/{quote_segment(clean_range)}"
        data = self._request("GET", path)
        return gw_sheet_values(data)

    # ------------------------------------------------------------------
    # 写类（标注 write，必过审批门）
    # ------------------------------------------------------------------

    def append_values(self, spreadsheet_id: str, range_: str,
                      values: Sequence[Sequence[Any]],
                      approval_id: Optional[str] = None,
                      value_input_option: str = "USER_ENTERED") -> Dict[str, Any]:
        """追加行（写类）：形状先判定，再过审批门，通过后才发请求。"""
        clean_id = gw_id_or_raise(spreadsheet_id, "spreadsheet_id")
        clean_range = gw_range_or_raise(range_)
        clean_values = gw_values_or_raise(values)
        clean_option = _value_input_option(value_input_option)
        self._gate().require("sheets.append_values", approval_id,
                                    adapter_name=gw_text_value(getattr(self.__dict__.get("config"), "__dict__", {}).get("name"), 128) or None)
        path = (f"spreadsheets/{quote_segment(clean_id)}"
                f"/values/{quote_segment(clean_range)}:append")
        data = self._request("POST", path,
                             params={"valueInputOption": clean_option},
                             json_body={"range": clean_range,
                                        "values": clean_values})
        return gw_sheet_write_out(data, clean_id)

    def update_values(self, spreadsheet_id: str, range_: str,
                      values: Sequence[Sequence[Any]],
                      approval_id: Optional[str] = None,
                      value_input_option: str = "USER_ENTERED") -> Dict[str, Any]:
        """更新范围（写类）：形状先判定，再过审批门，通过后才发请求。"""
        clean_id = gw_id_or_raise(spreadsheet_id, "spreadsheet_id")
        clean_range = gw_range_or_raise(range_)
        clean_values = gw_values_or_raise(values)
        clean_option = _value_input_option(value_input_option)
        self._gate().require("sheets.update_values", approval_id,
                                    adapter_name=gw_text_value(getattr(self.__dict__.get("config"), "__dict__", {}).get("name"), 128) or None)
        path = f"spreadsheets/{quote_segment(clean_id)}/values/{quote_segment(clean_range)}"
        data = self._request("PUT", path,
                             params={"valueInputOption": clean_option},
                             json_body={"range": clean_range,
                                        "values": clean_values})
        return gw_sheet_write_out(data, clean_id)


__all__ = ["GoogleSheetsAdapter", "SHEETS_BASE", "WRITE_OPERATIONS", "READ_OPERATIONS"]
