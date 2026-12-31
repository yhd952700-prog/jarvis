"""Model Hub 业务层（D 线核心实体，SPEC §2）。

职责：校验、CRUD、凭证 write-only 接入、绑定解析（resolve）、审计脱敏。
不做真实连接测试/模型发现（后续工人经 ``set_provider_status`` 回写结果）。

硬规则（SPEC §2.6）：
- 凭证原文只出现在创建/更新**请求**参数里，立即写入注入的 SecretStore，
  DB 只存 ``credential_ref``（键名）；任何 public 视图、resolve 结果、
  审计 detail 永不含原文，也不含 ``api_key`` 字段。
- 默认 SecretStore 为 ``LocalEncryptedSecretStore``（加密落盘）；
  测试注入 ``InMemorySecretStore``。
- Agent 永不直接拿到 Key：``fetch_credential`` 仅供受控调用运行时内部使用，
  不得经 API 暴露。

绑定失效语义（SPEC §2.2/§2.5）：删除供应商/模型不改绑、不删绑定行；
resolve 命中悬空/停用/禁用引用时抛 ``BindingInvalidError`` 明确报错。
备用模型只用于调用期失败（fallback_policy），不掩盖配置失效。
"""

from __future__ import annotations

import sqlite3
from typing import Any, Callable, Dict, List, Optional

from src.model_gateway.provider_normalization import (
    UnknownProviderError,
    normalize_provider_id,
)
from src.security.secret_store import SecretStore
from src.security.secret_store import ownership_view as _ownership_view

from src.common.catalog_value import (
    base_url_or_none, capability_map_or_empty, context_length_or_none,
    enabled_or_false, label_or_none, pricing_or_none, task_rules_or_none,
)
from src.common.ids import new_uuid as _new_id
from src.common.require_agent import RequireAgentMixin

from .store import ModelHubStore, utc_now_iso

# 已知 adapter 类型（可扩展：新增供应商注册新类型即可，校验不写死清单）
KNOWN_ADAPTER_TYPES = (
    "openai", "anthropic", "google_gemini", "openrouter", "deepseek", "nvidia", "ollama",
    "lm_studio", "vllm", "openai_compatible", "custom_endpoint",
    "local_weights",
)
PROTOCOLS = ("openai_chat", "anthropic_messages", "gemini_generate", "ollama", "custom")
AUTH_KINDS = ("api_key", "subscription_oauth", "none")
PROVIDER_STATUSES = ("not_connected", "testing", "connected", "failed", "disabled")
#: 后端状态中文标签（前端只展示，不自创口径）。not_connected 即
#: 「未验证」：配置已保存但未经真实连接测试，绝不冒充已连接。
PROVIDER_STATUS_LABELS = {
    "not_connected": "未验证",
    "testing": "测试中",
    "connected": "已连接（已验证）",
    "failed": "连接失败",
    "disabled": "已停用",
}
#: 改动这些配置字段会使既有 connected 失效（须真实重测）。
#: display_name 只是展示名，不失效；模型行增删不失效（发现模型
#: 本身就是真实上游请求，成功后才置 connected）。
CONNECTION_CONFIG_FIELDS = (
    "adapter_type", "protocol", "base_url", "auth_kind", "is_mock",
    "oauth_config",
)
MODEL_SOURCES = ("discovered", "manual", "subscription", "local_weights")
CAPABILITY_SOURCES = ("provider", "manual", "unknown")
BINDING_MODES = ("inherit_global", "independent")
FALLBACK_POLICIES = ("on_error", "on_rate_limit", "never")

# 已知 adapter 类型的官方默认协议与 Base URL：用户只填 Key（Base URL
# 可选）时据此补齐，否则发现/聊天都会因缺 Base URL 断链。显式填写
# 永远优先；openai_compatible / custom_endpoint 无官方基址，必须自填。
ADAPTER_DEFAULTS = {
    "openai": ("openai_chat", "https://api.openai.com/v1"),
    "anthropic": ("anthropic_messages", "https://api.anthropic.com"),
    "google": ("gemini_generate",
               "https://generativelanguage.googleapis.com"),
    "openrouter": ("openai_chat", "https://openrouter.ai/api/v1"),
    # DeepSeek 官方 API 为 OpenAI 兼容（Hughes 批准进常用列表；无官方订阅授权，只走 API Key）
    "deepseek": ("openai_chat", "https://api.deepseek.com"),
    # NVIDIA Nemotron 官方 OpenAI 兼容端点（Hughes 批准登记模型选项；只登记未连接，Key 由 Hughes 自填）
    "nvidia": ("openai_chat", "https://integrate.api.nvidia.com/v1"),
    "ollama": ("ollama", "http://127.0.0.1:11434"),
    "lm_studio": ("openai_chat", "http://127.0.0.1:1234/v1"),
    "vllm": ("openai_chat", "http://127.0.0.1:8000/v1"),
    "openai_compatible": ("openai_chat", None),
    "custom_endpoint": ("custom", None),
    # 本地模型权重（global29B）：无基址无凭证，登记不等于已连接
    "local_weights": ("custom", None),
}


def provider_defaults(adapter_type: Optional[str]):
    """(默认协议, 默认 Base URL)；未知类型回 (openai_chat, None)。

    adapter_type 经唯一归一核心 canonicalize（google_gemini/Gemini
    -> google、LM-Studio -> lm_studio）；ADAPTER_DEFAULTS 只按
    canonical id 键控，不再自维护折叠/别名。"""
    try:
        canonical = normalize_provider_id(adapter_type or "")
    except UnknownProviderError:
        return ("openai_chat", None)
    return ADAPTER_DEFAULTS.get(canonical, ("openai_chat", None))


# SPEC §2.4 已知能力键；capabilities JSON 全开放（可加任意键），
# 默认全部 False——只标可确认项，未知不编造。
KNOWN_CAPABILITIES = (
    "text_chat", "image_input", "file_input", "audio_input",
    "audio_output", "video_input", "tool_calling",
)

_SENSITIVE_KEY_PARTS = ("api_key", "secret", "token", "password", "credential_value", "authorization")


class ModelHubError(Exception):
    """带机器可读 code 的业务错误（对应 SPEC §4 错误信封）。"""

    code = "model_hub_error"

    def __init__(self, message: str, code: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code

    def to_envelope(self) -> Dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message}}


class ValidationError(ModelHubError):
    code = "validation_error"


class NotFoundError(ModelHubError):
    code = "not_found"


class ConflictError(ModelHubError):
    code = "conflict"


class SpaceIsolationError(ModelHubError):
    """company/space 配对不一致（网关映射 403 space_isolation）。"""

    code = "space_isolation"


class BindingInvalidError(ModelHubError):
    """绑定指向已删除/停用/禁用模型，或无可用模型配置。绝不静默换模型。"""

    code = "binding_invalid"


def _require(value: Any, field: str) -> Any:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValidationError(f"{field} 不能为空")
    return value


def _check_enum(value: str, allowed: tuple, field: str) -> str:
    if value not in allowed:
        raise ValidationError(f"{field} 必须是 {list(allowed)} 之一，收到 {value!r}")
    return value


def _reject_immutable(changes: Dict[str, Any], immutable: tuple) -> None:
    for key in immutable:
        if key in changes:
            raise ValidationError(f"{key} 不可变，不允许修改", code="immutable_field")


def redact(detail: Any) -> Any:
    """递归脱敏：敏感键名的值一律替换，审计落盘前最后一道防线。"""
    if isinstance(detail, dict):
        out = {}
        for key, value in detail.items():
            lowered = str(key).lower()
            if any(part in lowered for part in _SENSITIVE_KEY_PARTS):
                out[key] = "[redacted]"
            else:
                out[key] = redact(value)
        return out
    if isinstance(detail, (list, tuple)):
        return [redact(v) for v in detail]
    return detail


def _default_secret_store() -> SecretStore:
    from src.security.secret_store import (
        LocalEncryptedSecretStore,
        resolve_secret_store_dir,
    )

    return LocalEncryptedSecretStore(resolve_secret_store_dir())


def normalize_capabilities(capabilities: Optional[Dict[str, Any]]) -> Dict[str, bool]:
    # catalog-check-c: {"text_chat": "false"} is not capable and a
    # container key never str()-ifies into a capability name.
    caps = {name: False for name in KNOWN_CAPABILITIES}
    if capabilities:
        if not isinstance(capabilities, dict):
            raise ValidationError("capabilities 必须是对象")
        caps.update(capability_map_or_empty(capabilities))
    return caps


def _label(value: Any, field: str, high: int = 200) -> str:
    judged = label_or_none(value, high)
    if judged is None:
        raise ValidationError(f"{field} 形状不合法")
    return judged


class ModelHubService(RequireAgentMixin):
    _agent_not_found_error = NotFoundError

    def __init__(
        self,
        store: Optional[ModelHubStore] = None,
        secret_store: Optional[SecretStore] = None,
        db_path: Optional[str] = None,
        agent_exists: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self.store = store or ModelHubStore(db_path)
        self._secrets = secret_store or _default_secret_store()
        # 权威 Agent ID 校验（W1）：绑定写入/resolve 前查 workbench
        # bots 表（或固定 jarvis）。None = 默认注册表（按环境解析
        # workbench 库，只读）；测试注入指向临时库的注册表。
        self._agent_exists = agent_exists

    # ------------------------------------------------------------------ #
    # Secret 空间归属（secret-space）：账号行 space/company/agent 列 +
    # secret_store sidecar 双写；旧账号 NULL = global_legacy 全局可见
    # 但标注未隔离。space_id=None 为 Owner 不限域；给定 Space 时跨
    # Space 账号不可见/不可用（中性 not_found，不泄漏存在性）。
    # ------------------------------------------------------------------ #
    @staticmethod
    def _ownership_of(account: Dict[str, Any]):
        from src.security.secret_store import normalize_ownership
        if not account.get("space_id"):
            return None
        return normalize_ownership({
            "space_id": account.get("space_id"),
            "company_id": account.get("company_id"),
            "agent_id": account.get("agent_id")})

    @classmethod
    def _account_visible(cls, account: Dict[str, Any],
                         space_id: Optional[str]) -> bool:
        if space_id is None:
            return True
        owner_space = str(account.get("space_id") or "")
        return not owner_space or owner_space == space_id

    def _require_provider_visible(self, provider_id: str,
                                  space_id: Optional[str]) -> Dict[str, Any]:
        """写面 Space 门控（与读面 get_provider 同口径）：给定 Space
        且供应商全部账号属其他 Space 时中性 provider_not_found，
        调用方须在任何 mutation/审计/删凭证之前调用，拒绝零副作用。
        space_id=None 为 Owner 不限域（既有行为）。"""
        provider = self.store.get_provider(provider_id)
        if provider is None:
            raise NotFoundError(f"供应商不存在: {provider_id}",
                                code="provider_not_found")
        if space_id is not None:
            accounts = self.store.list_accounts(provider_id)
            if accounts and not any(
                    self._account_visible(a, space_id) for a in accounts):
                raise NotFoundError(f"供应商不存在: {provider_id}",
                                    code="provider_not_found")
        return provider

    def _require_model_visible(self, model_pk: str,
                               space_id: Optional[str]) -> Dict[str, Any]:
        """模型写面 Space 门控：模型不存在或其供应商在该 Space
        不可见时中性 model_not_found（不泄漏跨 Space 存在性）。"""
        model = self.store.get_model(model_pk)
        if model is None:
            raise NotFoundError(f"模型不存在: {model_pk}",
                                code="model_not_found")
        if space_id is not None:
            try:
                self._require_provider_visible(model["provider_id"], space_id)
            except NotFoundError:
                raise NotFoundError(f"模型不存在: {model_pk}",
                                    code="model_not_found") from None
        return model

    @staticmethod
    def _validate_ownership(space_id, company_id, agent_id):
        """显式归属赋值校验：形态错 bad_ownership；Space/员工不存在或员工跨 Space
        中性 not_found（404）；company 配对不一致 space_isolation
        （403）。调用方均在 mutation 前调用，拒绝零落库。保留/
        轮换路径不走此校验（删 Space 不锁死轮换）。"""
        from src.security.secret_store import normalize_ownership
        try:
            meta = normalize_ownership({
                "space_id": space_id, "company_id": company_id,
                "agent_id": agent_id})
        except ValueError as exc:
            raise ValidationError(str(exc), code="bad_ownership") from exc
        if meta:
            from src.company_space import (
                IsolationError, assert_ownership_space_exists)
            try:
                assert_ownership_space_exists(meta)
            except LookupError as exc:
                if str(exc) == "agent_not_found":
                    raise NotFoundError(
                        "找不到该员工，或员工不在该 Space",
                        code="agent_not_found") from None
                raise NotFoundError(
                    "找不到该公司/Space",
                    code="company_or_space_not_found") from None
            except IsolationError as exc:
                raise SpaceIsolationError(str(exc)) from exc
        return meta

    def close(self) -> None:
        self.store.close()

    # ------------------------------------------------------------------ #
    # 审计
    # ------------------------------------------------------------------ #
    def _audit(self, actor: str, kind: str, detail: Dict[str, Any],
               agent_id: Optional[str] = None) -> None:
        self.store.append_audit(_new_id(), actor, kind, redact(detail), agent_id)

    def list_audit(self, agent_id: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        return self.store.list_audit(agent_id=agent_id, limit=limit)

    # ------------------------------------------------------------------ #
    # Public 视图（永不含凭证原文 / credential_ref / api_key 字段）
    # ------------------------------------------------------------------ #
    def _account_public(self, account: Dict[str, Any]) -> Dict[str, Any]:
        public = {
            "account_id": account["account_id"],
            "provider_id": account["provider_id"],
            "label": account["label"],
            "credential": {
                "present": account["credential_present"],
                "updated_at": account["updated_at"] if account["credential_present"] else None,
            },
            "created_at": account["created_at"],
            "updated_at": account["updated_at"],
        }
        from src.security.secret_store import ownership_view
        public["ownership"] = ownership_view(self._ownership_of(account))
        # Paperclip account_handle (core-fusion B: default ON,
        # JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED=0 rolls back):
        # expose the canonical handle for the account id -- the form
        # proven safe as a directory segment / secret-key segment
        # (credential_ref is built from this id), or None for a
        # legacy/foreign id that is not handle-safe. Advisory only:
        # it never renames, normalises, or rejects an existing
        # account; flag off the public view is byte-identical to
        # pre-wire. The handle is the account id itself, never a
        # credential_ref or secret.
        # F-soak hardening: fail open (field simply absent) on any port
        # error, including import failure -- listing accounts must never
        # break because an advisory port did.
        try:
            from src.integrations.paperclip.account_handle import (
                account_handle_enabled,
                to_account_handle,
            )

            if account_handle_enabled():
                public["account_handle"] = to_account_handle(
                    account["account_id"]
                )
        except Exception:  # noqa: BLE001 - advisory port; view stands
            public.pop("account_handle", None)
        return public

    def _provider_public(self, provider: Dict[str, Any],
                         space_id: Optional[str] = None) -> Dict[str, Any]:
        accounts = [a for a in self.store.list_accounts(provider["provider_id"])
                    if self._account_visible(a, space_id)]
        present = [a for a in accounts if a["credential_present"]]
        return {
            "provider_id": provider["provider_id"],
            "display_name": provider["display_name"],
            "adapter_type": provider["adapter_type"],
            "protocol": provider["protocol"],
            "base_url": provider["base_url"],
            "auth_kind": provider["auth_kind"],
            "is_mock": provider["is_mock"],
            "status": provider["status"],
            "status_label": PROVIDER_STATUS_LABELS.get(
                provider["status"], provider["status"]),
            "verified": provider["status"] == "connected",
            "oauth_config": provider["oauth_config"],
            "last_error": provider["last_error"],
            "credential": {
                "present": bool(present),
                "updated_at": max((a["updated_at"] for a in present), default=None),
            },
            "accounts": [self._account_public(a) for a in accounts],
            "created_at": provider["created_at"],
            "updated_at": provider["updated_at"],
        }

    def _model_public(self, model: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "model_pk": model["model_pk"],
            "model_ref": f"{model['provider_id']}:{model['upstream_model_id']}",
            "provider_id": model["provider_id"],
            "account_id": model["account_id"],
            "upstream_model_id": model["upstream_model_id"],
            "display_name": model["display_name"],
            "capabilities": model["capabilities"],
            "capability_source": model["capability_source"],
            "context_length": model["context_length"],
            "pricing": model["pricing"],
            "enabled": model["enabled"],
            "source": model["source"],
            "created_at": model["created_at"],
            "updated_at": model["updated_at"],
        }

    # ------------------------------------------------------------------ #
    # Provider CRUD
    # ------------------------------------------------------------------ #
    def create_provider(
        self,
        display_name: str,
        adapter_type: str,
        protocol: Optional[str] = None,
        base_url: Optional[str] = None,
        auth_kind: str = "api_key",
        is_mock: bool = False,
        oauth_config: Optional[Dict[str, Any]] = None,
        api_key: Optional[str] = None,
        account_label: Optional[str] = None,
        actor: str = "owner",
        space_id: Optional[str] = None,
        company_id: Optional[str] = None,
        agent_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        ownership = self._validate_ownership(space_id, company_id, agent_id)
        display_name = _label(display_name, "display_name")
        adapter_type = _label(adapter_type, "adapter_type", 64)
        if oauth_config is not None and not isinstance(oauth_config, dict):
            raise ValidationError("oauth_config 必须是对象")
        # 未显式给协议/Base URL 时按 adapter 类型补官方默认（只填
        # Key 也能发现/聊天）；显式值永远优先，不覆盖用户配置。
        default_protocol, default_base = provider_defaults(adapter_type)
        protocol = (label_or_none(protocol, 64) or "") or default_protocol
        # ci40: base_url is a URL, not an identity label --
        # label judgement refused every explicit URL and the
        # official default silently overwrote user config.
        if type(base_url) is str and base_url.strip():
            judged_base = base_url_or_none(base_url.strip())
            if judged_base is None:
                raise ValidationError("base_url 形状不合法")
            base_url = judged_base
        elif base_url is None or base_url == "":
            base_url = default_base
        else:
            raise ValidationError("base_url 形状不合法")
        _check_enum(protocol, PROTOCOLS, "protocol")
        _check_enum(auth_kind, AUTH_KINDS, "auth_kind")
        if api_key is not None and auth_kind == "none":
            raise ValidationError("auth_kind=none 的供应商不接受凭证")
        now = utc_now_iso()
        provider_id = _new_id()
        self.store.insert_provider({
            "provider_id": provider_id,
            "display_name": display_name,
            "adapter_type": adapter_type,
            "protocol": protocol,
            "base_url": base_url,
            "auth_kind": auth_kind,
            "is_mock": is_mock is True,
            "status": "not_connected",  # 提交凭证不等于已连接；只有真实测试可达 connected
            "oauth_config": oauth_config,
            "last_error": None,
            "created_at": now,
            "updated_at": now,
        })
        # 每个供应商至少一个账号承载凭证引用（无凭证型也建，便于多账号统一结构）
        account = self._insert_account(provider_id, account_label or "默认账号",
                                       ownership=ownership)
        if api_key:
            self._write_credential(account, api_key)
        self._audit(actor, "provider_created", {
            "provider_id": provider_id, "display_name": display_name,
            "adapter_type": adapter_type, "auth_kind": auth_kind,
            "is_mock": is_mock is True,
            "credential_submitted": bool(api_key),
        })
        return self.get_provider(provider_id)

    def get_provider(self, provider_id: str,
                     space_id: Optional[str] = None) -> Dict[str, Any]:
        provider = self.store.get_provider(provider_id)
        if provider is None:
            raise NotFoundError(f"供应商不存在: {provider_id}", code="provider_not_found")
        if space_id is not None:
            accounts = self.store.list_accounts(provider_id)
            if accounts and not any(
                    self._account_visible(a, space_id) for a in accounts):
                raise NotFoundError(f"供应商不存在: {provider_id}",
                                    code="provider_not_found")
        return self._provider_public(provider, space_id=space_id)

    def list_providers(self, space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        out = []
        for provider in self.store.list_providers():
            if space_id is not None:
                accounts = self.store.list_accounts(provider["provider_id"])
                if accounts and not any(
                        self._account_visible(a, space_id) for a in accounts):
                    continue  # 全部账号属其他 Space：整行不可见
            out.append(self._provider_public(provider, space_id=space_id))
        return out

    def update_provider(self, provider_id: str,
                        changes: Optional[Dict[str, Any]] = None,
                        actor: str = "owner",
                        space_id: Optional[str] = None,
                        **kw: Any) -> Dict[str, Any]:
        changes = {**(changes or {}), **kw}
        _reject_immutable(changes, ("provider_id", "created_at"))
        provider = self._require_provider_visible(provider_id, space_id)
        api_key = changes.pop("api_key", None)  # write-only，不进 DB 明文字段
        allowed = {"display_name", "adapter_type", "protocol", "base_url",
                   "auth_kind", "is_mock", "oauth_config"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError(f"不允许修改的字段: {sorted(unknown)}")
        if "protocol" in changes:
            _check_enum(changes["protocol"], PROTOCOLS, "protocol")
        if "auth_kind" in changes:
            _check_enum(changes["auth_kind"], AUTH_KINDS, "auth_kind")
        if "display_name" in changes:
            changes["display_name"] = _label(
                changes["display_name"], "display_name")
        if "adapter_type" in changes:
            changes["adapter_type"] = _label(
                changes["adapter_type"], "adapter_type", 64)
        if "base_url" in changes and changes["base_url"] is not None:
            judged_url = base_url_or_none(changes["base_url"])
            if judged_url is None:
                raise ValidationError("base_url 形状不合法")
            changes["base_url"] = judged_url or None
        if "oauth_config" in changes and changes["oauth_config"] is not None \
                and not isinstance(changes["oauth_config"], dict):
            raise ValidationError("oauth_config 必须是对象")
        if "is_mock" in changes:
            changes["is_mock"] = changes["is_mock"] is True
        # 配置真变更（与现值不同）使旧 connected 失效：旧验证结论
        # 只对旧配置成立，换 Key/base_url/协议等必须真实重测。
        config_changed = any(
            field in changes and changes[field] != provider.get(field)
            for field in CONNECTION_CONFIG_FIELDS)
        if changes:
            changes["updated_at"] = utc_now_iso()
            self.store.update_provider(provider_id, changes)
        credential_submitted = False
        if api_key:
            accounts = self.store.list_accounts(provider_id)
            account = accounts[0] if accounts else self._insert_account(provider_id, "默认账号")
            self._write_credential(account, api_key)
            credential_submitted = True
        if config_changed or credential_submitted:
            self._invalidate_connection(
                provider_id, actor=actor,
                reason="credential_changed" if credential_submitted
                else "config_changed")
        self._audit(actor, "provider_updated", {
            "provider_id": provider_id,
            "changed_fields": sorted(k for k in changes if k != "updated_at"),
            "credential_submitted": credential_submitted,
            "connection_invalidated": bool(
                config_changed or credential_submitted),
        })
        return self.get_provider(provider_id)

    def _invalidate_connection(self, provider_id: str, *,
                               actor: str = "system",
                               reason: str = "config_changed") -> bool:
        """配置/凭证变更后旧验证结论失效，回未验证态待真实重测。

        connected/testing/failed -> not_connected；disabled 保持停用
        （恢复时 PATCH 只能回 not_connected 再测，不直达 connected）。
        返回是否真的发生了状态回落。
        """
        provider = self.store.get_provider(provider_id)
        if provider is None or provider["status"] not in (
                "connected", "testing", "failed"):
            return False
        self.store.update_provider(provider_id, {
            "status": "not_connected", "last_error": None,
            "updated_at": utc_now_iso(),
        })
        self._audit(actor, "provider_connection_invalidated", {
            "provider_id": provider_id, "reason": reason,
            "previous_status": provider["status"],
        })
        return True

    def delete_provider(self, provider_id: str, actor: str = "owner",
                        space_id: Optional[str] = None) -> Dict[str, Any]:
        provider = self._require_provider_visible(provider_id, space_id)
        model_pks = {m["model_pk"] for m in self.store.list_models(provider_id)}
        invalidated = [
            b["agent_id"] for b in self.store.list_bindings()
            if b["default_model_pk"] in model_pks
            or b["fallback_model_pk"] in model_pks
            or any(r.get("model_pk") in model_pks for r in b["task_rules"])
        ]
        global_invalidated = bool(model_pks & {self.store.get_global_default_pk(),
                                               self.store.get_global_fallback_pk()})
        for account in self.store.list_accounts(provider_id):
            self._secrets.delete(account["credential_ref"])
        self.store.delete_provider(provider_id)  # 账号/模型级联删；绑定行保留悬空
        self._audit(actor, "provider_deleted", {
            "provider_id": provider_id,
            "display_name": provider["display_name"],
            "invalidated_bindings": invalidated,
            "global_default_invalidated": global_invalidated,
        })
        return {
            "deleted": True,
            "provider_id": provider_id,
            "invalidated_bindings": invalidated,
            "global_default_invalidated": global_invalidated,
        }

    def set_provider_status(self, provider_id: str, status: str,
                            error: Optional[Dict[str, Any]] = None,
                            actor: str = "system",
                            verified: bool = False) -> Dict[str, Any]:
        """供真实 test-connection 回写状态机结果（SPEC §2.3）。

        connected 只能由真实上游请求成功置位：调用方必须显式传
        ``verified=True``（test-connection / discover-models 成功路
        径）；手动 PATCH 等无验证证据的路径置 connected 一律拒绝。
        """
        _check_enum(status, PROVIDER_STATUSES, "status")
        if error is not None and not isinstance(error, dict):
            raise ValidationError("error 必须是对象")
        if status == "connected" and verified is not True:
            raise ValidationError(
                "已连接只能由真实连接测试成功置位，不能手动设置；"
                "请先运行测试连接。",
                code="connected_requires_verification")
        if self.store.get_provider(provider_id) is None:
            raise NotFoundError(f"供应商不存在: {provider_id}", code="provider_not_found")
        self.store.update_provider(provider_id, {
            "status": status,
            "last_error": error if status == "failed" else None,
            "updated_at": utc_now_iso(),
        })
        self._audit(actor, "provider_status_changed", {
            "provider_id": provider_id, "status": status,
            "error_code": (error or {}).get("code") if status == "failed" else None,
        })
        return self.get_provider(provider_id)

    # ------------------------------------------------------------------ #
    # ProviderAccount / 凭证
    # ------------------------------------------------------------------ #
    def _insert_account(self, provider_id: str, label: str,
                        ownership: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        now = utc_now_iso()
        account_id = _new_id()
        # Paperclip account_handle (default ON; see _account_public):
        # the id about to be embedded in
        # the credential_ref secret key must be handle-safe, fail-closed
        # before any row/secret exists. Generated ids already satisfy
        # this; the guard pins the invariant if id generation changes.
        # F-soak hardening: a port error (including import failure)
        # falls back to pre-wire creation -- the guard is an invariant
        # pin on generated ids, not a reason to break account creation
        # when the optional port itself is broken. A definite unsafe
        # verdict still fails closed below.
        handle_unsafe = False
        try:
            from src.integrations.paperclip.account_handle import (
                account_handle_enabled,
                to_account_handle,
            )

            handle_unsafe = bool(
                account_handle_enabled()
                and to_account_handle(account_id) is None
            )
        except Exception:  # noqa: BLE001 - optional port; pre-wire stands
            handle_unsafe = False
        if handle_unsafe:
            raise ValidationError(
                "生成的账号 id 不是安全的 account handle，已拒绝创建",
                code="account_handle_unsafe",
            )
        return self.store.insert_account({
            "account_id": account_id,
            "provider_id": provider_id,
            "label": label,
            "credential_ref": f"model_hub:account:{account_id}",
            "credential_present": False,
            "space_id": (ownership or {}).get("space_id"),
            "company_id": (ownership or {}).get("company_id"),
            "agent_id": (ownership or {}).get("agent_id"),
            "created_at": now,
            "updated_at": now,
        })

    def _write_credential(self, account: Dict[str, Any], secret_value: str) -> None:
        _require(secret_value, "credential")
        try:
            self._secrets.set(account["credential_ref"], secret_value,
                              ownership=self._ownership_of(account))
        except TypeError:  # 旧式注入 store 无 ownership kwarg
            self._secrets.set(account["credential_ref"], secret_value)
        self.store.update_account(account["account_id"], {
            "credential_present": True, "updated_at": utc_now_iso(),
        })

    def create_account(self, provider_id: str, label: str,
                       api_key: Optional[str] = None,
                       actor: str = "owner",
                       space_id: Optional[str] = None,
                       company_id: Optional[str] = None,
                       agent_id: Optional[str] = None) -> Dict[str, Any]:
        if self.store.get_provider(provider_id) is None:
            raise NotFoundError(f"供应商不存在: {provider_id}", code="provider_not_found")
        _require(label, "label")
        ownership = self._validate_ownership(space_id, company_id, agent_id)
        account = self._insert_account(provider_id, label, ownership=ownership)
        if api_key:
            self._write_credential(account, api_key)
            # 新账号新凭证未经验证：旧 connected 结论不覆盖它。
            self._invalidate_connection(
                provider_id, actor=actor, reason="credential_changed")
            account = self.store.get_account(account["account_id"])  # type: ignore[assignment]
        self._audit(actor, "account_created", {
            "provider_id": provider_id, "account_id": account["account_id"],
            "label": label, "credential_submitted": bool(api_key),
        })
        return self._account_public(account)

    def list_accounts(self, provider_id: str,
                      space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if self.store.get_provider(provider_id) is None:
            raise NotFoundError(f"供应商不存在: {provider_id}", code="provider_not_found")
        return [self._account_public(a)
                for a in self.store.list_accounts(provider_id)
                if self._account_visible(a, space_id)]

    def update_account(self, account_id: str,
                       changes: Optional[Dict[str, Any]] = None,
                       actor: str = "owner", **kw: Any) -> Dict[str, Any]:
        changes = {**(changes or {}), **kw}
        _reject_immutable(changes, ("account_id", "provider_id", "credential_ref", "created_at"))
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        api_key = changes.pop("api_key", None)
        unknown = set(changes) - {"label"}
        if unknown:
            raise ValidationError(f"不允许修改的字段: {sorted(unknown)}")
        if "label" in changes:
            _require(changes["label"], "label")
            self.store.update_account(account_id, {
                "label": changes["label"], "updated_at": utc_now_iso(),
            })
        if api_key:
            self._write_credential(account, api_key)
            self._invalidate_connection(
                account["provider_id"], actor=actor,
                reason="credential_changed")
        self._audit(actor, "account_updated", {
            "account_id": account_id, "provider_id": account["provider_id"],
            "credential_submitted": bool(api_key),
        })
        return self._account_public(self.store.get_account(account_id))  # type: ignore[arg-type]

    def delete_account(self, account_id: str, actor: str = "owner") -> Dict[str, Any]:
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        self._secrets.delete(account["credential_ref"])
        self.store.delete_account(account_id)  # 模型 account_id 置空（FK SET NULL）
        self._invalidate_connection(
            account["provider_id"], actor=actor,
            reason="credential_removed")
        self._audit(actor, "account_deleted", {
            "account_id": account_id, "provider_id": account["provider_id"],
        })
        return {"deleted": True, "account_id": account_id}

    def set_credential(self, account_id: str, secret_value: str,
                       actor: str = "owner",
                       space_id: Optional[str] = None,
                       company_id: Optional[str] = None,
                       agent_id: Optional[str] = None) -> Dict[str, Any]:
        """write-only 提交/轮换凭证；审计只记「已提交凭证」。"""
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        if space_id is not None or company_id is not None or agent_id is not None:
            ownership = self._validate_ownership(space_id, company_id, agent_id)
            self.store.update_account(account_id, {
                "space_id": (ownership or {}).get("space_id"),
                "company_id": (ownership or {}).get("company_id"),
                "agent_id": (ownership or {}).get("agent_id"),
                "updated_at": utc_now_iso()})
            account = self.store.get_account(account_id)  # type: ignore[assignment]
        self._write_credential(account, secret_value)
        # 换 Key 后旧 connected 不再成立，须真实重测。
        self._invalidate_connection(
            account["provider_id"], actor=actor,
            reason="credential_changed")
        self._audit(actor, "credential_submitted", {
            "account_id": account_id, "provider_id": account["provider_id"],
            "note": "已提交凭证",
            "ownership_scope": "space" if account.get("space_id") else "global_legacy",
        })
        return self._account_public(self.store.get_account(account_id))  # type: ignore[arg-type]

    def set_account_ownership(self, account_id: str,
                              space_id: Optional[str] = None,
                              company_id: Optional[str] = None,
                              agent_id: Optional[str] = None,
                              actor: str = "owner") -> Dict[str, Any]:
        """改绑/解绑账号归属（不触碰凭证值）；space_id 为空即解绑回
        global_legacy。同步 secret_store sidecar。"""
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        ownership = self._validate_ownership(space_id, company_id, agent_id)
        self.store.update_account(account_id, {
            "space_id": (ownership or {}).get("space_id"),
            "company_id": (ownership or {}).get("company_id"),
            "agent_id": (ownership or {}).get("agent_id"),
            "updated_at": utc_now_iso()})
        try:
            self._secrets.set_ownership(account["credential_ref"], ownership)
        except (AttributeError, TypeError):
            pass  # 旧式注入 store：账号行归属仍生效
        self._audit(actor, "credential_ownership_changed", {
            "account_id": account_id,
            "ownership_scope": "space" if ownership else "global_legacy",
            "space_id": (ownership or {}).get("space_id")})
        return self._account_public(self.store.get_account(account_id))  # type: ignore[arg-type]

    def clear_credential(self, account_id: str, actor: str = "owner") -> Dict[str, Any]:
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        self._secrets.delete(account["credential_ref"])
        self.store.update_account(account_id, {
            "credential_present": False, "updated_at": utc_now_iso(),
        })
        self._invalidate_connection(
            account["provider_id"], actor=actor,
            reason="credential_removed")
        self._audit(actor, "credential_cleared", {
            "account_id": account_id, "provider_id": account["provider_id"],
        })
        return self._account_public(self.store.get_account(account_id))  # type: ignore[arg-type]

    @property
    def secret_store(self) -> SecretStore:
        """内部运行时专用（OAuth token 束存取），不经 API 暴露。"""
        return self._secrets

    def credential_ref(self, account_id: str) -> str:
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        return account["credential_ref"]

    def mark_credential_present(self, account_id: str,
                                actor: str = "owner") -> Dict[str, Any]:
        """OAuth 换 token 成功后标记凭证在位（token 本体已由 oauth 写入 SecretStore）。"""
        account = self.store.get_account(account_id)
        if account is None:
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        self.store.update_account(account_id, {
            "credential_present": True, "updated_at": utc_now_iso()})
        # 新 OAuth token 拿到 != API 已验证可用（同建号口径）。
        self._invalidate_connection(
            account["provider_id"], actor=actor,
            reason="credential_changed")
        self._audit(actor, "credential_submitted", {
            "account_id": account_id, "provider_id": account["provider_id"],
            "note": "已提交凭证（订阅授权）"})
        return self._account_public(self.store.get_account(account_id))  # type: ignore[arg-type]

    def fetch_credential(self, account_id: str,
                         space_id: Optional[str] = None) -> Optional[str]:
        """内部运行时专用：取凭证原文做受控调用。严禁经 API/响应暴露给 Agent 或前端。

        给定 space_id 时跨 Space 账号中性 not_found（不可用且不泄漏
        存在性）；旧 global_legacy 账号仍可用（标注未隔离）。
        """
        account = self.store.get_account(account_id)
        if account is None or not self._account_visible(account, space_id):
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        # secret-space-ui 收敛：省略 space_id 时按账号自身归属取，
        # 不再不限域读 secret_store（行归属与 sidecar 不一致即不可用；
        # legacy 账号 eff="" 仍可用，标注未隔离口径不变）。
        eff = space_id if space_id is not None else (
            str(account.get("space_id") or ""))
        try:
            return self._secrets.get(account["credential_ref"], space_id=eff)
        except TypeError:  # 旧式注入 store 无 space_id kwarg
            return self._secrets.get(account["credential_ref"])

    def fetch_bearer_credential(
        self, provider_id: str, account_id: str, *, transport: Any = None,
        space_id: Optional[str] = None
    ) -> Optional[str]:
        """取可直接发给上游的凭证：API Key 原样；订阅 OAuth 取
        access_token（过期自动 refresh，无 refresh 抛 OAuthError
        token_expired）。绝不把 token 束 JSON 整串当 Bearer 发出。
        返回原文仅供受控调用内部使用。"""
        provider = self.store.get_provider(provider_id)
        if provider is None:
            raise NotFoundError(f"供应商不存在: {provider_id}", code="provider_not_found")
        account = self.store.get_account(account_id)
        if (account is None or account["provider_id"] != provider_id
                or not self._account_visible(account, space_id)):
            raise NotFoundError(f"账号不存在: {account_id}", code="account_not_found")
        if provider["auth_kind"] != "subscription_oauth":
            return self.fetch_credential(account_id, space_id=space_id)
        from . import oauth as _oauth

        config = _oauth.config_from_stored(provider.get("oauth_config"))
        eff = space_id if space_id is not None else (
            str(account.get("space_id") or ""))
        return _oauth.ensure_fresh_access_token(
            custom=config, secret_store=self._secrets,
            secret_name=account["credential_ref"], transport=transport,
            space_id=eff,
        )

    # ------------------------------------------------------------------ #
    # Model CRUD
    # ------------------------------------------------------------------ #
    def create_model(
        self,
        provider_id: str,
        upstream_model_id: str,
        display_name: Optional[str] = None,
        account_id: Optional[str] = None,
        capabilities: Optional[Dict[str, Any]] = None,
        capability_source: str = "unknown",
        context_length: Optional[int] = None,
        pricing: Optional[Dict[str, Any]] = None,
        enabled: bool = True,
        source: str = "manual",
        actor: str = "owner",
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_provider_visible(provider_id, space_id)
        upstream_model_id = _label(upstream_model_id, "upstream_model_id")
        if display_name is not None:
            display_name = _label(display_name, "display_name")
        _check_enum(capability_source, CAPABILITY_SOURCES, "capability_source")
        _check_enum(source, MODEL_SOURCES, "source")
        if account_id is not None:
            account = self.store.get_account(account_id)
            if account is None or account["provider_id"] != provider_id:
                raise ValidationError("account_id 不属于该供应商", code="account_mismatch")
        if context_length is not None and \
                context_length_or_none(context_length) is None:
            raise ValidationError("context_length 必须是正整数或 null")
        if pricing is not None and pricing_or_none(pricing) is None:
            raise ValidationError("pricing 形状不合法")
        now = utc_now_iso()
        try:
            model = self.store.insert_model({
                "model_pk": _new_id(),
                "provider_id": provider_id,
                "account_id": account_id,
                "upstream_model_id": upstream_model_id,
                "display_name": display_name or upstream_model_id,
                "capabilities": normalize_capabilities(capabilities),
                "capability_source": capability_source,
                "context_length": context_length,
                "pricing": pricing,
                "enabled": enabled_or_false(enabled),
                "source": source,
                "created_at": now,
                "updated_at": now,
            })
        except sqlite3.IntegrityError:
            raise ConflictError(
                f"该供应商下模型已存在: {upstream_model_id}", code="model_exists"
            ) from None
        self._audit(actor, "model_created", {
            "provider_id": provider_id, "model_pk": model["model_pk"],
            "upstream_model_id": upstream_model_id, "source": source,
        })
        return self._model_public(model)

    def get_model(self, model_pk: str,
                  space_id: Optional[str] = None) -> Dict[str, Any]:
        return self._model_public(
            self._require_model_visible(model_pk, space_id))

    def list_models(self, provider_id: Optional[str] = None,
                    capability: Optional[str] = None,
                    q: Optional[str] = None,
                    space_id: Optional[str] = None) -> List[Dict[str, Any]]:
        models = self.store.list_models(provider_id)
        if space_id is not None:
            visible = {p["provider_id"]
                       for p in self.list_providers(space_id=space_id)}
            models = [m for m in models if m["provider_id"] in visible]
        if capability:
            cap = label_or_none(capability, 64)
            models = [m for m in models
                      if cap and m["capabilities"].get(cap)]
        if q:
            needle = (label_or_none(q, 200) or "\x00").lower()
            models = [m for m in models
                      if needle in m["upstream_model_id"].lower()
                      or needle in m["display_name"].lower()]
        return [self._model_public(m) for m in models]

    def update_model(self, model_pk: str,
                     changes: Optional[Dict[str, Any]] = None,
                     actor: str = "owner",
                     space_id: Optional[str] = None,
                     **kw: Any) -> Dict[str, Any]:
        changes = {**(changes or {}), **kw}
        _reject_immutable(changes, ("model_pk", "provider_id", "created_at"))
        model = self._require_model_visible(model_pk, space_id)
        allowed = {"upstream_model_id", "display_name", "account_id", "capabilities",
                   "capability_source", "context_length", "pricing", "enabled", "source"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError(f"不允许修改的字段: {sorted(unknown)}")
        if "capability_source" in changes:
            _check_enum(changes["capability_source"], CAPABILITY_SOURCES, "capability_source")
        if "source" in changes:
            _check_enum(changes["source"], MODEL_SOURCES, "source")
        if "capabilities" in changes:
            changes["capabilities"] = normalize_capabilities(changes["capabilities"])
        if "upstream_model_id" in changes:
            changes["upstream_model_id"] = _label(
                changes["upstream_model_id"], "upstream_model_id")
        if "display_name" in changes:
            changes["display_name"] = _label(
                changes["display_name"], "display_name")
        if changes.get("context_length") is not None and \
                context_length_or_none(changes["context_length"]) is None:
            raise ValidationError("context_length 必须是正整数或 null")
        if changes.get("pricing") is not None and \
                pricing_or_none(changes["pricing"]) is None:
            raise ValidationError("pricing 形状不合法")
        if "enabled" in changes:
            changes["enabled"] = enabled_or_false(changes["enabled"])
        if changes.get("account_id") is not None:
            account = self.store.get_account(changes["account_id"])
            if account is None or account["provider_id"] != model["provider_id"]:
                raise ValidationError("account_id 不属于该供应商", code="account_mismatch")
        if changes:
            changes["updated_at"] = utc_now_iso()
            try:
                updated = self.store.update_model(model_pk, changes)
            except sqlite3.IntegrityError:
                raise ConflictError("该供应商下模型已存在", code="model_exists") from None
        else:
            updated = model
        self._audit(actor, "model_updated", {
            "model_pk": model_pk, "provider_id": model["provider_id"],
            "changed_fields": sorted(k for k in changes if k != "updated_at"),
        })
        return self._model_public(updated)  # type: ignore[arg-type]

    def delete_model(self, model_pk: str, actor: str = "owner",
                     space_id: Optional[str] = None) -> Dict[str, Any]:
        model = self._require_model_visible(model_pk, space_id)
        invalidated = [
            b["agent_id"] for b in self.store.list_bindings()
            if model_pk in (b["default_model_pk"], b["fallback_model_pk"])
            or any(r.get("model_pk") == model_pk for r in b["task_rules"])
        ]
        global_invalidated = model_pk in (self.store.get_global_default_pk(),
                                          self.store.get_global_fallback_pk())
        self.store.delete_model(model_pk)  # 绑定行保留悬空，resolve 明确报错
        self._audit(actor, "model_deleted", {
            "model_pk": model_pk, "provider_id": model["provider_id"],
            "upstream_model_id": model["upstream_model_id"],
            "invalidated_bindings": invalidated,
            "global_default_invalidated": global_invalidated,
        })
        return {
            "deleted": True, "model_pk": model_pk,
            "invalidated_bindings": invalidated,
            "global_default_invalidated": global_invalidated,
        }

    # ------------------------------------------------------------------ #
    # 全局默认 / 员工绑定
    # ------------------------------------------------------------------ #
    def _validate_model_ref(self, model_pk: Optional[str], field: str,
                            space_id: Optional[str] = None) -> None:
        if model_pk is None:
            return
        if space_id is not None:
            # 跨 Space 引用与不存在同形中性 404，不泄漏存在性。
            self._require_model_visible(model_pk, space_id)
            return
        if self.store.get_model(model_pk) is None:
            raise ValidationError(f"{field} 指向不存在的模型: {model_pk}",
                                  code="model_not_found")

    def set_global_default(self, model_pk: Optional[str],
                           fallback_model_pk: Any = ...,
                           actor: str = "owner",
                           space_id: Optional[str] = None) -> Dict[str, Any]:
        """全局默认+全局备用。fallback 省略=保持原备用，None=清除。

        备用不能与默认同一模型（换了等于没换，明确拒绝不静默接受）。
        """
        self._validate_model_ref(model_pk, "global_default", space_id)
        if fallback_model_pk is not ...:
            self._validate_model_ref(fallback_model_pk, "global_fallback",
                                     space_id)
            if fallback_model_pk and fallback_model_pk == model_pk:
                raise ValidationError(
                    "全局备用模型不能与全局默认模型相同",
                    code="fallback_same_as_default")
        self.store.set_global_default_pk(model_pk, fallback_model_pk)
        self._audit(actor, "global_default_set", {
            "model_pk": model_pk,
            "fallback_model_pk": (None if fallback_model_pk is ...
                                  else fallback_model_pk),
        })
        return self.get_global_default()

    def get_global_default(self) -> Dict[str, Any]:
        model_pk = self.store.get_global_default_pk()
        fallback_pk = self.store.get_global_fallback_pk()
        model = self.store.get_model(model_pk) if model_pk else None
        fallback = (self.store.get_model(fallback_pk)
                    if fallback_pk else None)
        return {
            "model_pk": model_pk,
            "model": self._model_public(model) if model else None,
            "invalid": bool(model_pk) and model is None,
            "fallback_model_pk": fallback_pk,
            "fallback_model": (self._model_public(fallback)
                               if fallback else None),
            "fallback_invalid": bool(fallback_pk) and fallback is None,
        }

    def set_binding(
        self,
        agent_id: str,
        mode: str = "inherit_global",
        default_model_pk: Optional[str] = None,
        fallback_model_pk: Optional[str] = None,
        fallback_policy: str = "on_error",
        task_rules: Optional[List[Dict[str, Any]]] = None,
        actor: str = "owner",
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        _require(agent_id, "agent_id")
        _check_enum(mode, BINDING_MODES, "mode")
        _check_enum(fallback_policy, FALLBACK_POLICIES, "fallback_policy")
        self._validate_model_ref(default_model_pk, "default_model_pk", space_id)
        self._validate_model_ref(fallback_model_pk, "fallback_model_pk", space_id)
        rules = task_rules_or_none(task_rules)
        if rules is None:
            raise ValidationError("task_rules 每项须含 task_type 与 model_pk")
        for rule in rules:
            self._validate_model_ref(rule["model_pk"], "task_rules.model_pk",
                                     space_id)
        agent_id = self._require_agent(agent_id)
        existing = self.store.get_binding(agent_id)
        now = utc_now_iso()
        binding = self.store.upsert_binding({
            "agent_id": agent_id,
            "mode": mode,
            "default_model_pk": default_model_pk,
            "fallback_model_pk": fallback_model_pk,
            "fallback_policy": fallback_policy,
            "task_rules": rules,
            "created_at": existing["created_at"] if existing else now,
            "updated_at": now,
        })
        self._audit(actor, "binding_set", {
            "agent_id": agent_id, "mode": mode,
            "default_model_pk": default_model_pk,
            "fallback_model_pk": fallback_model_pk,
            "fallback_policy": fallback_policy,
            "task_types": [r["task_type"] for r in rules],
        }, agent_id=agent_id)
        return self._binding_public(binding)

    def _binding_public(self, binding: Dict[str, Any]) -> Dict[str, Any]:
        def ref(model_pk: Optional[str]) -> Optional[str]:
            if model_pk is None:
                return None
            model = self.store.get_model(model_pk)
            return f"{model['provider_id']}:{model['upstream_model_id']}" if model else None

        return {
            "agent_id": binding["agent_id"],
            "mode": binding["mode"],
            "default_model_pk": binding["default_model_pk"],
            "default_model_ref": ref(binding["default_model_pk"]),
            "fallback_model_pk": binding["fallback_model_pk"],
            "fallback_model_ref": ref(binding["fallback_model_pk"]),
            "fallback_policy": binding["fallback_policy"],
            "task_rules": [
                {"task_type": r["task_type"], "model_pk": r["model_pk"],
                 "model_ref": ref(r["model_pk"])}
                for r in binding["task_rules"]
            ],
            "created_at": binding["created_at"],
            "updated_at": binding["updated_at"],
        }

    def get_binding(self, agent_id: str) -> Optional[Dict[str, Any]]:
        binding = self.store.get_binding(agent_id)
        return self._binding_public(binding) if binding else None

    def list_bindings(self, agent_ids=None) -> List[Dict[str, Any]]:
        """全部员工模型绑定（realfix2-B 列表面）；agent_ids 给定时
        只留这些员工（Space 过滤在 API 层按绑定表解析）。"""
        rows = self.store.list_bindings()
        if agent_ids is not None:
            raw = [agent_ids] if isinstance(agent_ids, str) else agent_ids
            keep = {a for a in (label_or_none(x, 200) for x in raw) if a}
            rows = [r for r in rows if r.get("agent_id") in keep]
        return [self._binding_public(r) for r in rows]

    def delete_binding(self, agent_id: str, actor: str = "owner") -> Dict[str, Any]:
        deleted = self.store.delete_binding(agent_id)
        if deleted:
            self._audit(actor, "binding_deleted", {"agent_id": agent_id},
                        agent_id=agent_id)
        return {"deleted": deleted, "agent_id": agent_id}

    # ------------------------------------------------------------------ #
    # Resolve
    # ------------------------------------------------------------------ #
    @staticmethod
    def _source_label(provider: Dict[str, Any]) -> str:
        if provider["is_mock"]:
            return "Mock"
        if provider["auth_kind"] == "subscription_oauth":
            return f"订阅·{provider['display_name']}"
        if provider["auth_kind"] == "api_key":
            return f"API Key·{provider['display_name']}"
        return f"本地·{provider['display_name']}"

    def _resolve_model_pk(self, model_pk: str, role: str,
                          space_id: Optional[str] = None) -> Dict[str, Any]:
        """把 model_pk 解析为可调用目标；失效抛 BindingInvalidError，绝不换模型。"""
        model = self.store.get_model(model_pk)
        if model is None:
            raise BindingInvalidError(
                f"{role}绑定的模型已被删除（model_pk={model_pk}），请重新绑定",
                code="bound_model_deleted",
            )
        if not model["enabled"]:
            raise BindingInvalidError(
                f"{role}绑定的模型已停用: {model['upstream_model_id']}",
                code="bound_model_disabled",
            )
        provider = self.store.get_provider(model["provider_id"])
        if provider is None:  # 级联删除下不应发生，仍明确报错
            raise BindingInvalidError(
                f"{role}绑定的供应商已被删除", code="bound_provider_deleted"
            )
        if provider["status"] == "disabled":
            raise BindingInvalidError(
                f"供应商已停用: {provider['display_name']}",
                code="provider_disabled",
            )
        if provider["status"] == "failed":
            err = provider["last_error"] or {}
            raise BindingInvalidError(
                f"供应商连接失败: {provider['display_name']}"
                f"（{err.get('code', 'failed')}: {err.get('message', '')}）",
                code="provider_failed",
            )
        account = self._pick_account(provider, model, space_id=space_id)
        return {
            "model_pk": model["model_pk"],
            "model_ref": f"{provider['provider_id']}:{model['upstream_model_id']}",
            "upstream_model_id": model["upstream_model_id"],
            "display_name": model["display_name"],
            "provider_id": provider["provider_id"],
            "provider_display_name": provider["display_name"],
            "adapter_type": provider["adapter_type"],
            "protocol": provider["protocol"],
            "base_url": provider["base_url"],
            "auth_kind": provider["auth_kind"],
            "is_mock": provider["is_mock"],
            "provider_status": provider["status"],
            "account_id": account["account_id"] if account else None,
            "account_label": account["label"] if account else None,
            "credential_present": bool(account and account["credential_present"]),
            "credential_ownership": _ownership_view(self._ownership_of(account)) if account else None,
            "source_label": self._source_label(provider),
            "capabilities": model["capabilities"],
            "context_length": model["context_length"],
            "pricing": model["pricing"],
        }

    def _pick_account(self, provider: Dict[str, Any],
                      model: Dict[str, Any],
                      space_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        accounts = self.store.list_accounts(provider["provider_id"])
        if space_id is not None:
            # 跨 Space 账号不可用：绑定的账号属其他 Space 明确报错，
            # 未绑定时只在可见账号中选（不静默用他 Space 凭证）。
            if model["account_id"]:
                bound = next((a for a in accounts
                              if a["account_id"] == model["account_id"]), None)
                if bound is not None and not self._account_visible(bound, space_id):
                    raise BindingInvalidError(
                        "模型绑定的账号属其他 Space，请重新绑定账号",
                        code="bound_account_other_space")
            accounts = [a for a in accounts
                        if self._account_visible(a, space_id)]
        if model["account_id"]:
            for account in accounts:
                if account["account_id"] == model["account_id"]:
                    chosen = account
                    break
            else:
                raise BindingInvalidError(
                    "模型绑定的账号已被删除，请重新绑定账号",
                    code="bound_account_deleted",
                )
        else:
            # 未绑账号：确定性选最早创建且有凭证的账号；无凭证时取最早账号报错定位
            chosen = next((a for a in accounts if a["credential_present"]),
                          accounts[0] if accounts else None)
        needs_credential = provider["auth_kind"] != "none" and not provider["is_mock"]
        if needs_credential and not (chosen and chosen["credential_present"]):
            raise BindingInvalidError(
                f"供应商缺少凭证: {provider['display_name']}",
                code="missing_credential",
            )
        return chosen

    def resolve_cheap_light(self, agent_id: str, message: str = "",
                            space_id: Optional[str] = None) -> Dict[str, Any]:
        """简单活便宜路由（model_hub 内唯一选型）：grade=light 且有
        已定价、已启用、Space 可见且比当前默认便宜的模型才降档；
        无价不猜、硬活不降、质量线跌破不降；其余原样 resolve。"""
        from src.ai.cost_routing import grade_turn
        base = self.resolve(agent_id, space_id=space_id)
        if grade_turn(message=message) != "light":
            base["cheap_routing"] = {"applied": False, "reason": "hard_task"}
            return base
        try:
            from src.ai.routing_quality import light_allowed
            if not light_allowed():
                base["cheap_routing"] = {"applied": False, "reason": "quality_gate"}
                return base
        except Exception:  # noqa: BLE001
            pass

        def price(model: Dict[str, Any]) -> Optional[float]:
            from src.common.price_value import model_price_per_1m_or_none
            return model_price_per_1m_or_none(model.get("pricing"))
        models = [m for m in self.list_models(space_id=space_id)
                  if m.get("enabled") and price(m) is not None]
        if not models:
            base["cheap_routing"] = {"applied": False, "reason": "no_priced_model"}
            return base
        cheapest = min(models, key=lambda m: price(m))
        base_model = next((m for m in self.list_models(space_id=space_id)
                           if m["model_pk"] == base.get("model_pk")), None)
        base_price = price(base_model) if base_model else None
        if cheapest["model_pk"] == base.get("model_pk") or (
                base_price is not None and price(cheapest) >= base_price):
            base["cheap_routing"] = {"applied": False, "reason": "already_cheapest"}
            return base
        resolved = self._resolve_model_pk(cheapest["model_pk"], "轻活便宜路由",
                                          space_id=space_id)
        resolved.update({"agent_id": agent_id, "task_type": None,
                         "selection": "cheap_light", "fallback_policy": "never",
                         "fallback": None, "fallback_error": None,
                         "cheap_routing": {"applied": True,
                                           "from_model_pk": base.get("model_pk"),
                                           "price": price(cheapest),
                                           "base_price": base_price}})
        return resolved

    def resolve_explicit_model(self, model_pk: str,
                               agent_id: Optional[str] = None
                               ) -> Dict[str, Any]:
        """显式选中的 Hub 模型（聊天 composer pk:<model_pk>）解析。

        与 resolve 同一失效语义：删/停用/缺凭证原样抛
        BindingInvalidError，绝不静默换模型；agent 给定时按其
        Space 门控凭证可见性（与 resolve 同口径）。
        """
        _require(model_pk, "model_pk")
        space_id = None
        if agent_id:
            try:
                from src.company_space.store import resolve_bot_space
                space_id = resolve_bot_space(agent_id)
            except Exception:  # noqa: BLE001
                space_id = None
        resolved = self._resolve_model_pk(model_pk, "显式选中",
                                          space_id=space_id)
        resolved["agent_id"] = agent_id
        resolved["task_type"] = None
        resolved["selection"] = "explicit"
        resolved["fallback_policy"] = "never"
        resolved["fallback"] = None
        resolved["fallback_error"] = None
        return resolved

    def resolve(self, agent_id: str, task_type: Optional[str] = None,
                space_id: Optional[str] = None) -> Dict[str, Any]:
        """解析员工当前应使用的模型（含来源标注与备用候选）。

        优先级：independent 模式下 task_rules 命中 > 员工默认；
        inherit_global / 无绑定 > 全局默认。任一命中引用失效即明确报错，
        不静默改绑、不自动切备用（备用仅供调用期按 fallback_policy 使用）。
        """
        _require(agent_id, "agent_id")
        agent_id = self._require_agent(agent_id)
        if space_id is None:
            # 员工当前 Space 自动门控新绑凭证；无绑定员工保持不限域
            # （旧 global_legacy 凭证不受影响）。
            try:
                from src.company_space.store import resolve_bot_space
                space_id = resolve_bot_space(agent_id)
            except Exception:  # noqa: BLE001
                space_id = None
        binding = self.store.get_binding(agent_id)
        selection = "global_default"
        model_pk: Optional[str] = None
        fallback_pk: Optional[str] = None
        fallback_policy = "never"
        if binding and binding["mode"] == "independent":
            fallback_pk = binding["fallback_model_pk"]
            fallback_policy = binding["fallback_policy"]
            if task_type:
                for rule in binding["task_rules"]:
                    if rule["task_type"] == task_type:
                        model_pk = rule["model_pk"]
                        selection = "task_rule"
                        break
            if model_pk is None:
                model_pk = binding["default_model_pk"]
                selection = "agent_default"
            if model_pk is None:
                raise BindingInvalidError(
                    f"员工 {agent_id} 为独立绑定但未设置默认模型",
                    code="no_model_configured",
                )
        else:
            model_pk = self.store.get_global_default_pk()
            if model_pk is None:
                raise BindingInvalidError(
                    "未设置全局默认模型，员工无可用模型",
                    code="no_model_configured",
                )
            if binding:  # inherit_global 仍可带备用配置
                fallback_pk = binding["fallback_model_pk"]
                fallback_policy = binding["fallback_policy"]
            if not fallback_pk:
                # 员工未自设备用时继承全局备用（连接模型时选的备用）；
                # 绑定显式 never 仍尊重，不强塞备用。
                global_fallback = self.store.get_global_fallback_pk()
                if global_fallback and global_fallback != model_pk:
                    fallback_pk = global_fallback
                    if not binding:
                        fallback_policy = "on_error"
        resolved = self._resolve_model_pk(model_pk, "当前", space_id=space_id)
        resolved["agent_id"] = agent_id
        resolved["task_type"] = task_type
        resolved["selection"] = selection
        resolved["fallback_policy"] = fallback_policy
        resolved["fallback"] = None
        resolved["fallback_error"] = None
        if fallback_pk and fallback_policy != "never":
            try:
                resolved["fallback"] = self._resolve_model_pk(fallback_pk, "备用", space_id=space_id)
            except BindingInvalidError as exc:
                # 主模型可用时备用失效只标注，不掩盖、不静默丢弃
                resolved["fallback_error"] = {"code": exc.code, "message": exc.message}
        return resolved
