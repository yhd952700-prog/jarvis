"""Facebook / Instagram 发布适配器（S3-3 连接收口，Meta Graph API 口径）。

能力（均为对外发送 = 写类，必过审批门，未批不发、fail-closed）：
* Facebook Page 发帖：``POST /{page-id}/feed``（message / link）；
* Instagram 发图帖：两步容器流程 —— 先 ``POST /{ig-user-id}/media``
  建容器（image_url + caption），再 ``POST /{ig-user-id}/media_publish``
  用 creation_id 发布。

凭据走 integrations vault：``VaultClient.read_secret(vault_path)`` 读
``access_token``（及可选 ``page_id`` / ``ig_user_id``）；也可由 config
直接注入（测试/本地覆盖）。token 只在内存里流转，不写日志、不进状态。

厂商错误体（``{"error": {"message", "type", "code", "error_subcode"}}``）
映射成人话报错。无审批通道时默认拒绝并在审批门 ``audit_trail`` 留痕。
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional

from .approval_gate import WriteApprovalGate, default_gate
from .base_adapter import (
    AuthType,
    BaseIntegrationAdapter,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
)
from src.common.integration_value import config_int_or_default
from src.common.meta_value import (
    meta_base_url_ok, meta_decision_enabled,
    meta_error_present, meta_first_id, meta_first_token,
    meta_redact, meta_status_code, meta_transport_ok,
    meta_vault_path_value)
from src.common.path_quote import quote_segment
from src.common.social_value import (
    soc_error_code, soc_error_message, soc_id_or_raise,
    soc_id_value, soc_secret_dict, soc_text_or_raise,
    soc_url_or_raise)

GRAPH_BASE = "https://graph.facebook.com/v21.0"
#: vault 里 Meta 凭据的默认路径（secret 形如 {"access_token": ..., "page_id": ..., "ig_user_id": ...}）。
DEFAULT_VAULT_PATH = "integrations/meta_social"
#: 写类操作清单（全部为对外发布）。
WRITE_OPERATIONS = ("post_to_page", "create_ig_container", "publish_ig_container", "publish_ig_photo")
#: vault 凭据缓存 TTL（秒）：保管箱轮换令牌后免重启生效（cache-sweep2）。
_VAULT_CACHE_TTL_S = 300.0


def _human_error(status_code: int, body: Any) -> str:
    err = body.get("error") if isinstance(body, dict) else None
    if isinstance(err, dict):
        code = soc_error_code(err.get("code"))
        subcode = soc_error_code(err.get("error_subcode"))
        message = soc_error_message(err.get("message"))
        if code == 190:
            return "Meta 令牌已失效或过期：请在凭据保管箱里更新 Meta 访问令牌后重试。"
        if code in (10, 200, 294) or subcode == 2200:
            return ("Meta 拒绝了这次发布：当前令牌缺少发布权限"
                    "（Facebook 主页需要 pages_manage_posts，Instagram 需要 instagram_content_publish），"
                    "或目标主页/账号没有授权给这个应用。")
        if code == 100:
            return f"发布参数不对：{message or '请核对主页/账号 ID 与内容参数。'}"
        if code in (4, 17, 32, 613) or status_code == 429:
            return "Meta 调用太频繁被限流了：请稍等一会儿再重试。"
        if message:
            return f"Meta 返回错误（代码 {code}）：{message}"
    if status_code == 401:
        return "Meta 令牌已失效或过期：请在凭据保管箱里更新 Meta 访问令牌后重试。"
    if status_code == 429:
        return "Meta 调用太频繁被限流了：请稍等一会儿再重试。"
    return f"Meta 请求失败（HTTP {status_code}），请稍后重试；若反复出现请把发生时间报给管理员。"


class MetaSocialAdapter(BaseIntegrationAdapter):
    """Meta Graph API 发布适配器（FB Page 发帖 + IG 两步容器发图）。"""

    def __init__(self, config: IntegrationConfig,
                 approval_gate: Optional[WriteApprovalGate] = None,
                 transport: Any = None,
                 token_resolver: Optional[Callable[[], Optional[Dict[str, Any]]]] = None) -> None:
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = GRAPH_BASE
        super().__init__(config)
        self._transport = transport if transport is not None else config.extra.get("transport")
        self._token_resolver = token_resolver
        if approval_gate is not None:
            self._approval_gate = approval_gate
        elif not meta_decision_enabled(config.extra):
            # meta-check-b："false"/1 此前真值开决策门，
            # 与显式 False 全拒口径相反；只认缺省/真 True。
            self._approval_gate = WriteApprovalGate()
        elif config.extra.get("approval_checker"):
            self._approval_gate = WriteApprovalGate(
                checker=config.extra["approval_checker"])
        else:
            # 默认门带消费面：绑 operation、过期、一单一次。
            self._approval_gate = default_gate()
        self._vault_cache: Optional[Dict[str, Any]] = None
        self._vault_cache_at = 0.0

    # ------------------------------------------------------------------
    # 凭据（integrations vault）
    # ------------------------------------------------------------------

    def _vault_secret(self) -> Dict[str, Any]:
        if self._token_resolver is not None:
            # meta-check-b：非 callable/爆炸 resolver 此前
            # TypeError/RuntimeError 原样上抛（异常文本可带
            # 秘密）；有界人话拒绝，不回吐异常文本。
            if not callable(self._token_resolver):
                raise IntegrationError(
                    "Meta 凭据来源配置不对：请检查凭据注入后重试。",
                    adapter_name=self.config.name)
            try:
                resolved = self._token_resolver()
            except Exception:
                raise IntegrationError(
                    "读取 Meta 凭据失败：请确认凭据来源可用后重试。",
                    adapter_name=self.config.name) from None
            return soc_secret_dict(resolved)
        if (self._vault_cache is not None
                and time.monotonic() - self._vault_cache_at
                <= _VAULT_CACHE_TTL_S):
            return soc_secret_dict(self._vault_cache)
        raw_path = self.config.extra.get("vault_path")
        if raw_path is None or raw_path == "":
            path = DEFAULT_VAULT_PATH
        else:
            # meta-check：list 路径此前 str() repr 照进保管箱
            # 与报错；形状判定归 meta_value，垃圾 fail-closed。
            path = meta_vault_path_value(raw_path)
            if not path:
                raise IntegrationError(
                    "Meta 凭据路径配置不对：请把 vault_path 改成"
                    "保管箱里的相对路径后重试。",
                    adapter_name=self.config.name,
                )
        try:
            from .vault.client import VaultClient

            data = VaultClient.get_instance().read_secret(path)
        except Exception as exc:
            raise IntegrationError(
                f"从凭据保管箱读取 Meta 凭据失败（{exc}）：请确认保管箱可用、凭据路径 {path} 已登记。",
                adapter_name=self.config.name,
            ) from exc
        self._vault_cache = soc_secret_dict(data)
        self._vault_cache_at = time.monotonic()
        return soc_secret_dict(self._vault_cache)

    def _token(self) -> str:
        token = meta_first_token(
            self.config.access_token, self.config.api_key)
        if not token:
            token = meta_first_token(
                self._vault_secret().get("access_token"))
        if not token:
            raise IntegrationError(
                "Meta 账号还没接通：凭据保管箱里没有 Meta 访问令牌。"
                "请先把 Meta 令牌存进保管箱（integrations/meta_social）再发布。",
                adapter_name=self.config.name,
            )
        return token

    def _external_credentials_present(self) -> bool:
        # 本适配器凭据走 integrations vault（见 _token），config 字段为空
        # 不等于未接通——中央预检（base_adapter._validate_credentials）
        # 靠这一钩子识别 vault 凭据来源。
        try:
            return bool(
                meta_first_token(
                    self.config.access_token, self.config.api_key)
                or meta_first_token(
                    self._vault_secret().get("access_token"))
            )
        except Exception:
            return False

    def _default_id(self, key: str, explicit: str) -> str:
        if explicit is not None and explicit != "":
            return soc_id_or_raise(explicit, key)
        # meta-check：空白/垃圾 extra id 此前真值挡住 vault id；
        # extra 有效时不读保管箱（短路保留）。
        value = meta_first_id(self.config.extra.get(key))
        if not value:
            value = meta_first_id(self._vault_secret().get(key))
        if not value:
            raise IntegrationError(
                f"缺少 {key}：请在调用时传入，或存进凭据保管箱（integrations/meta_social）。",
                adapter_name=self.config.name,
            )
        return value

    # ------------------------------------------------------------------
    # Base 接口
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        return self._connect_via_token()

    _disconnect_resets = {"_vault_cache": None, "_vault_cache_at": 0.0}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "route": "official_api",
            "api": "Meta Graph API v21.0",
            "write_operations": list(WRITE_OPERATIONS),
            "approval_channel": self._approval_gate.has_channel,
        })

    _probe_via_token = True

    # ------------------------------------------------------------------
    # HTTP plumbing（token 走 access_token 参数是 Graph API 的官方口径；
    # 日志层会脱敏，此处不把 token 写进任何日志/状态）
    # ------------------------------------------------------------------

    def _request(self, method: str, path: str,
                 data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from src.common.http_client import httpx_client

        # 先解 token：未接通时让本适配器的人话报错（指路保管箱）先于
        # 中央凭据预检的通用文案触发。
        token = self._token()
        self._check_rate_limit()
        self._mark_request()
        url = self._build_url(path)
        payload = dict(data or {})
        payload["access_token"] = token
        self._log_request(method, url, {}, {k: v for k, v in payload.items() if k != "access_token"})
        # meta-check-b：config 被改成字符串 timeout 此前
        # float() 迟崩（审批已消费）；判定委托
        # integration_value，垃圾回默认。
        kwargs: Dict[str, Any] = {
            "timeout": float(config_int_or_default(
                self.config.timeout, 30, 1, 3600)),
            "trust_env": False}
        if self._transport is not None:
            kwargs["transport"] = self._transport
        with httpx_client(kwargs.pop('transport', None), **kwargs) as client:
            resp = client.request(method, url, data=payload)
        # meta-check：响应体回显 token 此前进日志/异常原样；
        # error 假值串此前 HTTP 200 也读失败。判定/脱敏归
        # meta_value。
        status_code = meta_status_code(resp.status_code)
        raw_text = resp.text if isinstance(resp.text, str) else ""
        safe_text = meta_redact(raw_text[:500], token)
        self._log_response(method, url, status_code, safe_text)
        try:
            body = resp.json()
        except Exception:
            body = {}
        # meta-check-b：3xx 此前读成功（published=False
        # 静默、审批已消费）；非 2xx 一律人话报错。
        if not 200 <= status_code < 300 or meta_error_present(body):
            raise self._handle_error(
                meta_redact(_human_error(status_code, body), token),
                status_code=status_code or None,
                response_body=safe_text)
        return body if isinstance(body, dict) else {}

    # ------------------------------------------------------------------
    # Facebook Page 发帖（写类 / 对外发送）
    # ------------------------------------------------------------------

    def _preflight_token(self) -> None:
        # meta-check：缺 token 此前在 _request 才查，审批单
        # 已被消费。写面校验后、审批前先确认凭据在位。
        # meta-check-b：base_url/transport 同在审批前判——
        # 任意主机此前照收 token、垃圾 transport 审批后
        # 才 TypeError 迟崩，审批单白烧。
        if not meta_base_url_ok(self.config.base_url):
            raise IntegrationError(
                "Meta 接口地址配置不对：只认官方 Graph 地址，"
                "请改回默认地址后重试。",
                adapter_name=self.config.name)
        if not meta_transport_ok(self._transport):
            raise IntegrationError(
                "Meta 传输配置不对：请检查传输注入后重试。",
                adapter_name=self.config.name)
        self._token()

    def post_to_page(self, message: str, page_id: str = "", link: str = "",
                     approval_id: Optional[str] = None) -> Dict[str, Any]:
        """在 Facebook 主页发帖。未获审批不发（fail-closed）。"""
        # meta-check：校验+解 id+token 预检在审批前，垃圾
        # 输入/缺凭据不消费一单一次的审批单。
        pid = self._default_id("page_id", page_id)
        data: Dict[str, Any] = {
            "message": soc_text_or_raise(message, "message")}
        if link is not None and link != "":
            data["link"] = soc_url_or_raise(link, "link")
        self._preflight_token()
        self._approval_gate.require("meta.post_to_page", approval_id,
                                    adapter_name=self.config.name)
        result = self._request("POST", f"{quote_segment(pid)}/feed", data=data)
        post_id = soc_id_value(result.get("id"))
        return {"id": post_id, "page_id": pid,
                "published": bool(post_id)}

    # ------------------------------------------------------------------
    # Instagram 发图帖（写类 / 对外发送，两步容器流程）
    # ------------------------------------------------------------------

    def _create_container(self, uid: str, image_url: str,
                          caption: str) -> Dict[str, Any]:
        result = self._request(
            "POST", f"{quote_segment(uid)}/media",
            data={"image_url": image_url, "caption": caption})
        return {"creation_id": soc_id_value(result.get("id")),
                "ig_user_id": uid}

    def _publish_container(self, uid: str,
                           creation_id: str) -> Dict[str, Any]:
        result = self._request(
            "POST", f"{quote_segment(uid)}/media_publish",
            data={"creation_id": creation_id})
        post_id = soc_id_value(result.get("id"))
        return {"id": post_id, "ig_user_id": uid,
                "published": bool(post_id)}

    def create_ig_container(self, image_url: str, caption: str = "", ig_user_id: str = "",
                            approval_id: Optional[str] = None) -> Dict[str, Any]:
        """第一步：建 IG 媒体容器，返回 creation_id（容器本身不对外可见）。"""
        uid = self._default_id("ig_user_id", ig_user_id)
        judged_url = soc_url_or_raise(
            image_url, "image_url", https_only=True)
        judged_caption = soc_text_or_raise(
            "" if caption is None else caption,
            "caption", allow_empty=True)
        self._preflight_token()
        self._approval_gate.require("meta.create_ig_container", approval_id,
                                    adapter_name=self.config.name)
        return self._create_container(uid, judged_url, judged_caption)

    def publish_ig_container(self, creation_id: str, ig_user_id: str = "",
                             approval_id: Optional[str] = None) -> Dict[str, Any]:
        """第二步：发布容器（这一步才真正对外发送）。"""
        uid = self._default_id("ig_user_id", ig_user_id)
        judged_creation = soc_id_or_raise(creation_id, "creation_id")
        self._preflight_token()
        self._approval_gate.require("meta.publish_ig_container", approval_id,
                                    adapter_name=self.config.name)
        return self._publish_container(uid, judged_creation)

    def publish_ig_photo(self, image_url: str, caption: str = "", ig_user_id: str = "",
                         approval_id: Optional[str] = None) -> Dict[str, Any]:
        """两步合一：建容器 → 发布，一张审批单消费一次。

        meta-check：此前两步各 require 同一 approval_id，
        消费型审批门一单一次+绑 operation，第二步必被拒
        （容器已建、帖未发）。现单次审批
        meta.publish_ig_photo 覆盖两步，内部步不再各消费；
        单独调用 create/publish 仍各绑自己的 operation。
        """
        uid = self._default_id("ig_user_id", ig_user_id)
        judged_url = soc_url_or_raise(
            image_url, "image_url", https_only=True)
        judged_caption = soc_text_or_raise(
            "" if caption is None else caption,
            "caption", allow_empty=True)
        self._preflight_token()
        self._approval_gate.require("meta.publish_ig_photo", approval_id,
                                    adapter_name=self.config.name)
        container = self._create_container(uid, judged_url, judged_caption)
        if not container["creation_id"]:
            raise self._handle_error("Meta 没有返回容器 ID，发布中止：请稍后重试。")
        return self._publish_container(uid, container["creation_id"])


__all__ = ["MetaSocialAdapter", "GRAPH_BASE", "DEFAULT_VAULT_PATH", "WRITE_OPERATIONS"]
