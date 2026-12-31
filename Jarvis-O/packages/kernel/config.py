"""
JARVIS X - Configuration Package

Settings using Pydantic Settings with environment variable support.
All configuration loaded from .env file and environment.

改名兼容（LHX_ → JRX_）：新名 ``JRX_*`` 优先，旧名 ``LHX_*`` 回退——
老安装只配了 ``LHX_*`` 时仍能读到配置，不丢配置。回退逻辑只在
:func:`Settings._apply_legacy_env_fallback` 一处实现。
"""

import os
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

#: 新环境变量前缀与旧前缀（旧前缀只作回退，见下）。
_NEW_ENV_PREFIX = "JRX_"
_LEGACY_ENV_PREFIX = "LHX_"


def _legacy_alias(new_alias: str) -> str:
    """新别名对应的旧别名（``JRX_FOO`` → ``LHX_FOO``）。"""
    if new_alias.startswith(_NEW_ENV_PREFIX):
        return _LEGACY_ENV_PREFIX + new_alias[len(_NEW_ENV_PREFIX):]
    return new_alias


class Settings(BaseSettings):
    """Root settings for JARVIS X v3.0."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="JRX_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="jarvis-x", alias="JRX_APP_NAME")
    app_version: str = Field(default="3.0.0", alias="JRX_APP_VERSION")
    debug: bool = Field(default=False, alias="JRX_DEBUG")

    # Database
    postgres_dsn: str = Field(alias="JRX_POSTGRES_DSN")
    redis_dsn: str = Field(alias="JRX_REDIS_DSN")
    vector_dsn: str = Field(alias="JRX_VECTOR_DSN", default="")

    # Security
    secret_key: str = Field(alias="JRX_SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="JRX_ALGORITHM")
    access_token_expire_minutes: int = Field(default=30, alias="JRX_ACCESS_TOKEN_EXPIRE_MINUTES")

    # Model Gateway
    model_gateway_url: str = Field(alias="JRX_MODEL_GATEWAY_URL", default="http://localhost:8001")

    # Observability
    # 4318 是 OTLP/HTTP 标准端口（4317 是 gRPC，无法用 HTTP 探测连通性）。
    otel_endpoint: str = Field(alias="JRX_OTEL_ENDPOINT", default="http://localhost:4318")
    prometheus_port: int = Field(default=9090, alias="JRX_PROMETHEUS_PORT")
    grafana_url: str = Field(alias="JRX_GRAFANA_URL", default="http://localhost:3000")

    # Vault
    vault_address: str = Field(alias="JRX_VAULT_ADDRESS", default="http://localhost:8200")
    vault_token: str = Field(alias="JRX_VAULT_TOKEN", default="")

    # Feature flags
    enable_agent_spawning: bool = Field(default=True, alias="JRX_ENABLE_AGENT_SPAWNING")
    enable_multi_agent: bool = Field(default=True, alias="JRX_ENABLE_MULTI_AGENT")
    enable_long_horizon: bool = Field(default=True, alias="JRX_ENABLE_LONG_HORIZON")
    enable_perception: bool = Field(default=True, alias="JRX_ENABLE_PERCEPTION")

    # L10K
    vhl_baseline_threshold: float = Field(default=10000.0, alias="JRX_VHL_BASELINE_THRESHOLD")

    # Organization
    default_organization_name: str = Field(default="default", alias="JRX_DEFAULT_ORGANIZATION")

    # Paths
    data_dir: str = Field(default="/data", alias="JRX_DATA_DIR")
    logs_dir: str = Field(default="/logs", alias="JRX_LOGS_DIR")
    workspace_dir: str = Field(default=".", alias="JRX_WORKSPACE_DIR")

    @model_validator(mode="before")
    @classmethod
    def _apply_legacy_env_fallback(cls, data):
        """旧名回退：``JRX_*`` 未设则读 ``LHX_*``（老安装不丢配置）。

        只补缺失项：字段已由新名（或显式传入）提供时绝不覆盖，新名优先。
        注入时字段名与别名双键都写——pydantic-settings 的环境源与别名
        校验对键名的要求不一，双键可保证任一侧都能接住。
        """
        if not isinstance(data, dict):
            return data
        data = dict(data)
        for name, field in cls.model_fields.items():
            alias = field.alias if isinstance(field.alias, str) else name
            if name in data or alias in data:
                continue
            legacy = _legacy_alias(alias)
            if legacy == alias:
                continue
            raw = os.environ.get(legacy)
            if raw:
                data[name] = raw
                data[alias] = raw
        return data

    @field_validator("postgres_dsn", "redis_dsn", "secret_key", mode="before")
    @classmethod
    def require_not_empty(cls, v, info):
        if not v:
            raise ValueError(f"{info.field_name} must be set")
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Lazy singleton.

    Validation (fail-fast on missing JRX_* vars — legacy LHX_* vars are
    still accepted as fallback, see ``Settings._apply_legacy_env_fallback``)
    happens on first access, not at import time — importing this module
    must stay side-effect free.
    """
    return Settings()


def __getattr__(name: str):
    # Backward compatibility: `from .config import settings` keeps working,
    # but the instance is only created (and validated) on attribute access.
    if name == "settings":
        return get_settings()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")