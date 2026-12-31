"""S3-3 sensitive-task local-model routing (minimal surface).

Spec (定版 §7 / 八-ter #5): sensitivity=sensitive tasks prefer on-device
Ollama, data never leaves this machine; when local is unavailable the task
HOLDS and reports -- it never auto-falls-back to cloud.

Sources for the mark (smallest surface, no new governance system):
explicit caller declaration, request/task metadata passthrough, or a Bot
role-card declaration. Absent = non-sensitive (baseline behaviour).
"""
from __future__ import annotations
import http.client
import logging
import os
import shutil
import ssl
import time
import json
from urllib.parse import urlsplit
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence
from src.common.policy_value import HTTP_SCHEMES

logger = logging.getLogger("jarvis.ai.sensitive_routing")
SENSITIVE = "sensitive"


def _truthy(v: Any) -> bool:
    from src.common.router_value import sensitivity_mark
    return sensitivity_mark(v)


def _from_mapping(m: Optional[Mapping[str, Any]]) -> bool:
    from src.common.router_value import sensitivity_from_mapping
    return sensitivity_from_mapping(m)


def resolve_sensitivity(explicit: Any = None, metadata: Optional[Mapping[str, Any]] = None,
                        bot_card: Optional[Mapping[str, Any]] = None) -> Optional[str]:
    """Return 'sensitive' if any declared source marks it, else None."""
    if _truthy(explicit):
        return SENSITIVE
    if isinstance(explicit, str) and explicit.strip().lower() == SENSITIVE:
        return SENSITIVE
    if _from_mapping(metadata) or _from_mapping(bot_card):
        return SENSITIVE
    return None


def is_sensitive(explicit: Any = None, metadata=None, bot_card=None) -> bool:
    return resolve_sensitivity(explicit, metadata, bot_card) == SENSITIVE


class OllamaState(str, Enum):
    NOT_INSTALLED = "not_installed"
    INSTALLED_NOT_RUNNING = "installed_not_running"
    RUNNING_NO_MODEL = "running_no_model"
    AVAILABLE = "available"


_MESSAGES = {
    OllamaState.NOT_INSTALLED: ("本机还没有安装本地模型服务（Ollama），敏感任务已暂停，不会改走云端。", "先在本机安装 Ollama，再重新发送这项任务。"),
    OllamaState.INSTALLED_NOT_RUNNING: ("本地模型服务（Ollama）已经安装，但现在没有运行，敏感任务已暂停，不会改走云端。", "先启动 Ollama 服务，再重新发送这项任务。"),
    OllamaState.RUNNING_NO_MODEL: ("本地模型服务正在运行，但还没有可用的本地模型，敏感任务已暂停，不会改走云端。", "先在本机拉取一个本地模型，再重新发送这项任务。"),
    OllamaState.AVAILABLE: ("本地模型可用，敏感任务只在本机处理，数据不出本机。", ""),
}
_LABELS = {OllamaState.NOT_INSTALLED: "未安装", OllamaState.INSTALLED_NOT_RUNNING: "已装未运行",
           OllamaState.RUNNING_NO_MODEL: "运行中但没有可用模型", OllamaState.AVAILABLE: "可用"}


@dataclass(frozen=True)
class OllamaStatus:
    state: OllamaState
    models: Sequence[str] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        from src.common.router_value import enum_member, model_names
        object.__setattr__(
            self, "state", enum_member(self.state, OllamaState, "state"))
        object.__setattr__(
            self, "models", model_names(self.models, strict=True))

    @property
    def available(self) -> bool:
        return self.state == OllamaState.AVAILABLE and bool(self.models)

    @property
    def message(self) -> str:
        return _MESSAGES[self.state][0]

    @property
    def action(self) -> str:
        return _MESSAGES[self.state][1]

    @property
    def label(self) -> str:
        return _LABELS[self.state]

    def payload(self) -> Dict[str, Any]:
        return {"state": self.state.value, "label": self.label, "available": self.available,
                "message": self.message, "action": self.action, "models": list(self.models)}


def _default_fetch(base_url: str) -> List[str]:
    # Never urllib.request.urlopen here: building its opener eagerly
    # creates a default HTTPS context, which on Windows enumerates the
    # system certificate store in native code while holding the GIL
    # (ssl._load_windows_store_certs). That froze the whole gateway --
    # event loop included -- for minutes on the L06 lifecycle run
    # (2026-12-24, run 51649606731) even though Ollama is plain HTTP on
    # loopback. http.client only builds an SSL context for https URLs.
    parts = urlsplit(base_url.rstrip("/") + "/api/tags")
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname:
        raise ValueError(f"unsupported Ollama base URL: {base_url!r}")
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    if parts.scheme == "https":
        conn: http.client.HTTPConnection = http.client.HTTPSConnection(
            parts.hostname, parts.port or 443, timeout=2,
            context=ssl.create_default_context())
    else:
        conn = http.client.HTTPConnection(
            parts.hostname, parts.port or 80, timeout=2)
    try:
        conn.request("GET", path, headers={"Accept": "application/json"})
        resp = conn.getresponse()
        body = resp.read(1024 * 1024 + 1)
        if len(body) > 1024 * 1024:
            raise OSError("Ollama probe response exceeds 1 MiB")
        if resp.status != 200:
            raise OSError(f"Ollama probe HTTP {resp.status}")
    finally:
        conn.close()
    data = json.loads(body.decode("utf-8") or "{}")
    return [str(m.get("name") or m.get("model")) for m in data.get("models", []) if isinstance(m, dict) and (m.get("name") or m.get("model"))]


_ollama_installed_cached: Optional[bool] = None
_ollama_installed_at: float = 0.0
_OLLAMA_INSTALLED_TTL_S = 60.0


def _ollama_installed() -> bool:
    # Cached 60s: shutil.which rescans PATH on every status poll, but a
    # permanent cache never sees Ollama installed/removed after start
    # (cache-sweep 2026-12-26).
    global _ollama_installed_cached, _ollama_installed_at
    now = time.monotonic()
    if _ollama_installed_cached is None \
            or now - _ollama_installed_at >= _OLLAMA_INSTALLED_TTL_S:
        _ollama_installed_cached = shutil.which("ollama") is not None
        _ollama_installed_at = now
    return _ollama_installed_cached


def probe_ollama(*, installed: Optional[bool] = None, fetch: Optional[Callable[[str], List[str]]] = None,
                 base_url: Optional[str] = None) -> OllamaStatus:
    """Three-state (+available) probe; installed/fetch injectable for tests."""
    from src.common.router_value import model_names
    base = base_url or os.environ.get("OLLAMA_BASE_URL") or "http://127.0.0.1:11434"
    if not isinstance(base, str) or not base.strip():
        base = "http://127.0.0.1:11434"
        if base_url is not None:
            return OllamaStatus(
                OllamaState.INSTALLED_NOT_RUNNING
                if installed is True else OllamaState.NOT_INSTALLED)
    is_installed = _ollama_installed() if installed is None \
        else installed is True
    try:
        raw = (fetch or _default_fetch)(base)
        models = model_names(raw)
    except Exception:
        return OllamaStatus(OllamaState.INSTALLED_NOT_RUNNING if is_installed else OllamaState.NOT_INSTALLED)
    if not models:
        return OllamaStatus(OllamaState.RUNNING_NO_MODEL)
    return OllamaStatus(OllamaState.AVAILABLE, models)


# --- audit (in-memory record + log line; durable store is S3-4 governance) ---
_AUDIT: List[Dict[str, Any]] = []


_AUDIT_MAX = 1000


def record_audit(event: Dict[str, Any]) -> None:
    from src.common.router_value import audit_event
    cleaned = audit_event(event)
    _AUDIT.append(cleaned)
    del _AUDIT[:-_AUDIT_MAX]
    logger.info("sensitive routing audit: %s", cleaned)


def audit_records() -> List[Dict[str, Any]]:
    return [dict(r) for r in _AUDIT]


def clear_audit() -> None:
    _AUDIT.clear()


class SensitiveTaskHeldError(RuntimeError):
    """Sensitive task held pending a local model; never a cloud fallback."""
    status = "sensitive_pending_local_model"

    def __init__(self, ollama_status: OllamaStatus):
        self.ollama_status = ollama_status
        super().__init__(ollama_status.message)

    @property
    def message(self) -> str:
        return self.ollama_status.message

    def payload(self) -> Dict[str, Any]:
        return {"status": self.status, "message": self.message, "action": self.ollama_status.action,
                "ollama": self.ollama_status.payload()}
