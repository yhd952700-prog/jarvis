"""Model Hub（D 线，SPEC §2）：供应商/账号/模型/绑定核心实体。

凭证 write-only 进 SecretStore，public 视图与审计永不含原文。
"""

from .service import (
    ADAPTER_DEFAULTS,
    AUTH_KINDS,
    BINDING_MODES,
    CAPABILITY_SOURCES,
    FALLBACK_POLICIES,
    KNOWN_ADAPTER_TYPES,
    KNOWN_CAPABILITIES,
    MODEL_SOURCES,
    PROTOCOLS,
    PROVIDER_STATUSES,
    BindingInvalidError,
    ConflictError,
    ModelHubError,
    ModelHubService,
    NotFoundError,
    ValidationError,
    normalize_capabilities,
    provider_defaults,
    redact,
)
from .store import DB_ENV_VAR, ModelHubStore, default_db_path
from .weights import LocalWeightsManager, WeightsError

__all__ = [
    "ADAPTER_DEFAULTS",
    "AUTH_KINDS",
    "BINDING_MODES",
    "CAPABILITY_SOURCES",
    "DB_ENV_VAR",
    "FALLBACK_POLICIES",
    "KNOWN_ADAPTER_TYPES",
    "KNOWN_CAPABILITIES",
    "MODEL_SOURCES",
    "PROTOCOLS",
    "PROVIDER_STATUSES",
    "BindingInvalidError",
    "ConflictError",
    "ModelHubError",
    "ModelHubService",
    "ModelHubStore",
    "NotFoundError",
    "ValidationError",
    "LocalWeightsManager",
    "WeightsError",
    "default_db_path",
    "normalize_capabilities",
    "provider_defaults",
    "redact",
]
