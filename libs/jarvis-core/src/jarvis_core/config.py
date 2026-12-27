"""pydantic-settings configuration for jarvis AI OS.

No credential defaults: DSNs/secret come from the environment or
stay empty. Host binds loopback unless explicitly configured.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict

from ._value import algorithm_or_none, port_or_none


class JarvisSettings(BaseSettings):
    """Configuration class using pydantic-settings."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_dsn: str = ""
    redis_url: str = ""
    qdrant_url: str = "http://localhost:6333"
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False
    otel_endpoint: str = "http://localhost:4317"
    prometheus_port: int = 9100

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        raw = self.access_token_expire_minutes
        expire_ok = (isinstance(raw, int) and not isinstance(raw, bool)
                     and 1 <= raw <= 10080)
        if port_or_none(self.port) is None \
                or port_or_none(self.prometheus_port) is None \
                or algorithm_or_none(self.algorithm) is None \
                or not expire_ok:
            raise ValueError("invalid jarvis settings")


settings = JarvisSettings()
