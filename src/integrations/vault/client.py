"""
Vault Integration for Jarvis AI OS

Provides a Vault client with KV and Transit secrets engines.
Supports local development mode and production Vault clusters.
"""

from typing import Any, Dict, Optional, List
import base64
import secrets
import threading
import os
import logging
from datetime import datetime

from ...common.redaction import redact_log_text
from src.common.base64_codec import b64_decode
from src.common.vault_value import (
    vault_addr, vault_dict, vault_flag, vault_keys, vault_kv_version,
    vault_path, vault_segment, vault_text, vault_transit_data,
    vault_transit_text)

logger = logging.getLogger(__name__)

# Try importing hvac (HashiCorp Vault client)
try:
    import hvac
    _HAS_HVAC = True
    _InvalidPath = hvac.exceptions.InvalidPath
except ImportError:
    _HAS_HVAC = False
    # hvac 缺失时 except 子句仍须可求值，否则真错误被 NameError 掩盖。
    _InvalidPath = ()  # type: ignore[assignment]
    logger.warning("hvac library not installed. Vault integration will run in offline mode.")


# Vault development server configuration
VAULT_DEV_ROOT_TOKEN = os.environ.get("VAULT_DEV_ROOT_TOKEN", "dev-only-secret-token")
VAULT_DEV_ADDR = os.environ.get("VAULT_DEV_ADDR", "http://127.0.0.1:8200")

# Production Vault configuration
VAULT_ADDR = os.environ.get("VAULT_ADDR", VAULT_DEV_ADDR)
VAULT_TOKEN = os.environ.get("VAULT_TOKEN", VAULT_DEV_ROOT_TOKEN)
VAULT_MOUNT = os.environ.get("VAULT_MOUNT", "secret")
VAULT_KV_VERSION = os.environ.get("VAULT_KV_VERSION", "2")


class VaultConfig:
    """Configuration for Vault client."""

    def __init__(
        self,
        addr: str = VAULT_ADDR,
        token: str = VAULT_TOKEN,
        mount: str = VAULT_MOUNT,
        kv_version: str = VAULT_KV_VERSION,
        skip_tls_verify: bool = False,
    ):
        self.addr = vault_addr(addr)
        self.token = vault_text(token, cap=8192)
        self.mount = vault_segment(mount)
        self.kv_version = vault_kv_version(kv_version)
        # 只有真 True 才跳过 TLS 校验（"false" 串此前真值禁用校验）。
        self.skip_tls_verify = vault_flag(skip_tls_verify)
        if not self.addr or not self.mount or not self.kv_version:
            raise ValueError("invalid vault config")

    @classmethod
    def from_env(cls) -> "VaultConfig":
        """Create configuration from environment variables."""
        return cls()

    def is_dev_mode(self) -> bool:
        """Check if running in development mode."""
        return self.token == VAULT_DEV_ROOT_TOKEN and self.addr == VAULT_DEV_ADDR


class VaultClient:
    """Thread-safe Vault client wrapper with KV and Transit engines."""

    _instance: Optional["VaultClient"] = None
    _lock = threading.Lock()

    def __new__(cls, config: Optional[VaultConfig] = None) -> "VaultClient":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, config: Optional[VaultConfig] = None):
        if self._initialized:
            return
        self._initialized = True
        self._config = config or VaultConfig.from_env()
        self._client: Optional["hvac.Client"] = None
        self._connected = False
        self._offline_cache: Dict[str, Any] = {}
        # Ephemeral AES-GCM key for the dev-only offline transit path. NEVER
        # used in production (the gate below raises first).
        self._offline_aesgcm = None

    @classmethod
    def get_instance(cls, config: Optional[VaultConfig] = None) -> "VaultClient":
        """Get singleton VaultClient instance."""
        return cls(config=config)

    @classmethod
    def reset_instance(cls):
        """Reset the singleton instance (for testing)."""
        with cls._lock:
            cls._instance = None

    @property
    def connected(self) -> bool:
        """Check if connected to Vault."""
        return self._connected is True

    @property
    def config(self) -> VaultConfig:
        return self._config

    def _mount(self) -> str:
        return vault_segment(getattr(self._config, "mount", ""))

    def _kv(self) -> int:
        return vault_kv_version(getattr(self._config, "kv_version", 0))

    def connect(self) -> bool:
        """Connect to Vault and verify token."""
        if not _HAS_HVAC:
            logger.info("hvac not installed, running in offline cache mode")
            self._connected = False
            return False

        addr = vault_addr(getattr(self._config, "addr", ""))
        token = vault_text(getattr(self._config, "token", ""), cap=8192)
        if not addr or not vault_segment(getattr(self._config, "mount", "")) \
                or not vault_kv_version(getattr(self._config, "kv_version", 0)):
            self._connected = False
            return False
        try:
            self._client = hvac.Client(
                url=addr,
                token=token,
                verify=not vault_flag(
                    getattr(self._config, "skip_tls_verify", False)),
            )

            if self._client.is_authenticated() is True:
                self._connected = True
                logger.info("Connected to Vault at %s", addr)
                return True
            else:
                logger.warning("Vault token not authenticated")
                self._connected = False
                return False
        except Exception as e:
            logger.warning("Vault connection failed: %s",
                           redact_log_text(str(e)))
            self._connected = False
            return False

    # --- Fail-closed backend gate ---------------------------------------

    def _enforce_usable_backend(self) -> bool:
        """Ensure a real backend is in use.

        Returns True when Vault is connected. When Vault is offline:
          * in production, the in-memory plaintext cache is FORBIDDEN -- we
            raise ``SecretBackendUnavailable`` (fail-closed) instead of
            silently caching secrets in memory;
          * in dev/test it is allowed and we return False so the caller may use
            the (clearly non-production) offline cache.
        """
        # Lazy import to avoid a circular import at module load time
        # (secret_store -> src.security.__init__ -> vault_crypto -> client).
        from ...security.secret_store import SecretBackendUnavailable
        from ...security.posture import is_production  # unified posture source of truth
        if self._connected is True:
            return True
        if is_production():
            raise SecretBackendUnavailable(
                "Vault is offline and the in-memory offline cache is forbidden "
                "in production. Configure a real secret backend (Vault, or "
                "JARVIS_SECRET_MASTER_PASSPHRASE) before autonomous execution."
            )
        return False

    # --- KV Secret Engine ---

    def write_secret(self, path: str, data: Dict[str, Any]) -> bool:
        """Write a secret to the KV store."""
        path = vault_path(path)
        if not path or type(data) is not dict or not self._mount() \
                or not self._kv():
            return False
        data = vault_dict(data)
        if not self._enforce_usable_backend():
            # Dev/test only: cache in memory (explicitly non-production).
            if path not in self._offline_cache \
                    and len(self._offline_cache) >= 10000:
                return False
            self._offline_cache[path] = {
                "data": data,
                "created_at": datetime.now().isoformat(),
            }
            logger.info(f"[offline] Cached secret at {path} (dev/test only)")
            return True

        try:
            if self._kv() == 2:
                self._client.secrets.kv.v2.create_or_update_secret(
                    path=path,
                    secret=data,
                    mount_point=self._mount(),
                )
            else:
                self._client.secrets.kv.v1.create_or_update_secret(
                    path=path,
                    secret=data,
                    mount_point=self._mount(),
                )
            logger.info("Wrote secret to Vault at %s/%s", self._mount(), path)
            return True
        except Exception as e:
            logger.error("Failed to write secret to Vault: %s", redact_log_text(str(e)))
            return False

    def read_secret(self, path: str) -> Optional[Dict[str, Any]]:
        """Read a secret from the KV store."""
        path = vault_path(path)
        if not path:
            return None
        if not self._enforce_usable_backend():
            cached = self._offline_cache.get(path)
            if type(cached) is dict and type(cached.get("data")) is dict:
                return vault_dict(cached["data"])
            return None

        try:
            if self._kv() == 2:
                response = self._client.secrets.kv.v2.read_secret_version(
                    path=path,
                    mount_point=self._mount(),
                )
                inner = vault_transit_data(response).get("data")
                return vault_dict(inner) if type(inner) is dict else None
            else:
                response = self._client.secrets.kv.v1.read_secret(
                    path=path,
                    mount_point=self._mount(),
                )
                data = vault_transit_data(response)
                return vault_dict(data) if data else None
        except _InvalidPath:
            return None
        except Exception as e:
            # 后端错误绝不伪装成「密钥不存在」：上游归属读取会把
            # None 当 legacy-global，Space 密钥随即 widen。
            from ...security.secret_store import SecretBackendUnavailable
            logger.error("Failed to read secret from Vault: %s", redact_log_text(str(e)))
            raise SecretBackendUnavailable(
                f"Vault read failed for {path}: {redact_log_text(str(e))}"
            ) from e

    def delete_secret(self, path: str) -> bool:
        """Delete a secret from the KV store."""
        path = vault_path(path)
        if not path:
            return False
        if not self._enforce_usable_backend():
            self._offline_cache.pop(path, None)
            return True

        try:
            if self._kv() == 2:
                self._client.secrets.kv.v2.delete_secret(
                    path=path,
                    mount_point=self._mount(),
                )
            else:
                self._client.secrets.kv.v1.delete_secret(
                    path=path,
                    mount_point=self._mount(),
                )
            return True
        except Exception as e:
            logger.error("Failed to delete secret from Vault: %s", redact_log_text(str(e)))
            return False

    def list_secrets(self, prefix: str = "") -> List[str]:
        """List secrets under a given prefix (keys relative to prefix,
        matching real Vault KV LIST semantics online and offline)."""
        if type(prefix) is not str:
            return []
        prefix = prefix.strip().strip("/")
        if prefix and not vault_path(prefix):
            return []
        prefix = prefix + "/" if prefix else ""
        if not self._enforce_usable_backend():
            return vault_keys([k[len(prefix):]
                               for k in list(self._offline_cache)[:10000]
                               if type(k) is str and k.startswith(prefix)])

        try:
            if self._kv() == 2:
                response = self._client.secrets.kv.v2.list_secrets(
                    path=prefix,
                    mount_point=self._mount(),
                )
            else:
                response = self._client.secrets.kv.v1.list_secret(
                    path=prefix,
                    mount_point=self._mount(),
                )

            return vault_keys(vault_transit_data(response).get("keys"))
        except _InvalidPath:
            return []
        except Exception as e:
            from ...security.secret_store import SecretBackendUnavailable
            logger.error("Failed to list secrets from Vault: %s", redact_log_text(str(e)))
            raise SecretBackendUnavailable(
                f"Vault list failed for {prefix}: {redact_log_text(str(e))}"
            ) from e

    # --- Transit Secret Engine ---

    def encrypt(self, key_name: str, plaintext: str) -> Optional[str]:
        """Encrypt plaintext using Vault Transit engine."""
        key_name = vault_segment(key_name)
        plaintext = vault_transit_text(plaintext, cap=1024 * 1024)
        if not key_name or not plaintext:
            return None
        if not self._enforce_usable_backend():
            # Dev/test only: REAL AES-GCM under an ephemeral per-process key.
            # The previous sha256 "encryption" was irreversible and NOT
            # encryption; this is actual authenticated encryption, but it is
            # not for production (key is in-memory and per-process).
            if self._offline_aesgcm is None:
                from cryptography.hazmat.primitives.ciphers.aead import AESGCM
                self._offline_aesgcm = AESGCM(secrets.token_bytes(32))
            nonce = secrets.token_bytes(12)
            ct = self._offline_aesgcm.encrypt(
                nonce, plaintext.encode(), key_name.encode()
            )
            self._offline_cache[f"transit/{key_name}"] = base64.b64encode(
                nonce + ct
            ).decode()
            return "offline-encrypted:" + base64.b64encode(nonce + ct).decode()

        try:
            response = self._client.secrets.transit.encrypt_data(
                name=key_name,
                plaintext=base64.b64encode(
                    plaintext.encode()).decode("ascii"),
            )
            return vault_transit_text(
                vault_transit_data(response).get("ciphertext"),
                cap=2 * 1024 * 1024) or None
        except Exception as e:
            logger.error("Vault transit encrypt failed: %s",
                         redact_log_text(str(e)))
            return None

    def decrypt(self, key_name: str, ciphertext: str) -> Optional[str]:
        """Decrypt ciphertext using Vault Transit engine."""
        key_name = vault_segment(key_name)
        ciphertext = vault_transit_text(ciphertext, cap=2 * 1024 * 1024)
        if not key_name or not ciphertext:
            return None
        if not self._enforce_usable_backend():
            if ciphertext.startswith(
                "offline-encrypted:"
            ):
                try:
                    raw = b64_decode(ciphertext[len("offline-encrypted:"):])
                    nonce, ct = raw[:12], raw[12:]
                    if self._offline_aesgcm is None:
                        return None
                    return self._offline_aesgcm.decrypt(
                        nonce, ct, key_name.encode()
                    ).decode("utf-8")
                except Exception:
                    return None
            return None

        try:
            response = self._client.secrets.transit.decrypt_data(
                name=key_name,
                ciphertext=ciphertext,
            )
            plain = vault_transit_text(
                vault_transit_data(response).get("plaintext"),
                cap=2 * 1024 * 1024)
            if not plain:
                return None
            return b64_decode(plain).decode("utf-8")
        except Exception as e:
            logger.error("Vault transit decrypt failed: %s",
                         redact_log_text(str(e)))
            return None
