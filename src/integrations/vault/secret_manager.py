"""
Secret Manager for Jarvis AI OS

Business logic layer over VaultClient.
Integrates with the existing api_keys and ai_models database tables.
"""

from typing import Any, Dict, Optional
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets as _secrets
import logging

from .client import VaultClient
from src.common.atomic_value import strict_json_loads
from src.common.vault_value import (
    vault_count, vault_dict, vault_keys, vault_max_age, vault_segment,
    vault_text)

logger = logging.getLogger(__name__)


class SecretManager:
    """
    Business logic for secret management.

    Integrates Vault with the database layer:
    - API keys stored in Vault KV store, referenced by DB id
    - Model provider credentials encrypted via Vault Transit
    - Automatic key rotation with versioning
    """

    def __init__(self, client: Optional[VaultClient] = None):
        self._client = client or VaultClient.get_instance()

    # --- API Key Management ---

    def store_api_key(self, key_id: str, key_name: str, api_key: str, metadata: Optional[Dict] = None) -> bool:
        """Store an API key in Vault, referenced by database id."""
        kid, name, key = vault_segment(key_id), vault_text(key_name), vault_text(api_key, cap=8192)
        if not kid or not name or not key:
            return False
        if metadata is not None and type(metadata) is not dict:
            return False
        secret_data = {
            "key_name": name,
            "api_key": key,
            "key_hash": self._hash_key(key),
            "metadata": vault_dict(metadata),
            "created_at": datetime.now().isoformat(),
        }
        return self._client.write_secret(f"api-keys/{kid}", secret_data) is True

    def retrieve_api_key(self, key_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve an API key from Vault by database id."""
        kid = vault_segment(key_id)
        if not kid:
            return None
        secret = self._client.read_secret(f"api-keys/{kid}")
        return vault_dict(secret) if type(secret) is dict else None

    def verify_api_key(self, key_id: str, provided_key: str) -> bool:
        """Verify an API key against the stored hash."""
        provided = vault_text(provided_key, cap=8192)
        secret = self.retrieve_api_key(key_id)
        stored = vault_text(secret.get("key_hash"), cap=64) if secret else ""
        if not provided or len(stored) != 64 or any(
                c not in "0123456789abcdef" for c in stored):
            return False
        return hmac.compare_digest(
            self._hash_key(provided).encode(), stored.encode())

    def rotate_api_key(self, key_id: str, new_key: Optional[str] = None) -> str:
        """Rotate an API key. Generates new key if not provided.

        Returns the new key (old key remains for grace period).
        """
        kid = vault_segment(key_id)
        old_secret = self.retrieve_api_key(kid) if kid else None
        if not old_secret:
            logger.error("Cannot rotate key: not found")
            return ""
        if new_key is not None and not vault_text(new_key, cap=8192):
            return ""
        new_key = vault_text(new_key, cap=8192) or self._generate_key()
        new_secret = {
            **old_secret,
            "api_key": new_key,
            "key_hash": self._hash_key(new_key),
            "rotation_count": vault_count(old_secret.get("rotation_count")) + 1,
            "rotated_at": datetime.now().isoformat(),
        }
        # 先归档旧钥、再写新钥；任一写失败诚实返回空，不假报轮换成功。
        old_key_id = f"api-keys/{kid}/archive/{vault_count(old_secret.get('rotation_count'))}"
        archived = {**old_secret, "archived_at": datetime.now().isoformat(),
                    "status": "rotated"}
        if self._client.write_secret(old_key_id, archived) is not True:
            return ""
        if self._client.write_secret(f"api-keys/{kid}", new_secret) is not True:
            return ""
        logger.info("Rotated API key")
        return new_key

    # --- Provider Credential Management ---

    def store_provider_credential(self, provider: str, model: str, credentials: Dict[str, Any]) -> bool:
        """Store LLM provider credentials."""
        prov = vault_segment(provider)
        model_parts = [vault_segment(x) for x in model.split("/")] \
            if type(model) is str and len(model) <= 512 else []
        if len(model_parts) > 8:
            model_parts = []
        if not prov or not model_parts or not all(model_parts) \
                or type(credentials) is not dict or not credentials:
            return False
        model_path = "/".join(model_parts)
        key_name = f"provider-{prov}-" + "-".join(model_parts)
        import json
        try:
            payload = json.dumps(vault_dict(credentials), allow_nan=False)
        except (TypeError, ValueError):
            return False
        if len(payload) > 65536:
            return False
        encrypted = vault_text(self._client.encrypt(key_name, payload), cap=65536)
        if not encrypted:
            return False
        return self._client.write_secret(f"providers/{prov}/{model_path}", {
            "provider": prov, "model": model_path,
            "encrypted_credentials_ref": encrypted, "key_name": key_name,
            "created_at": datetime.now().isoformat(),
        }) is True

    def retrieve_provider_credential(self, provider: str, model: str) -> Optional[Dict[str, Any]]:
        """Retrieve and decrypt LLM provider credentials."""
        prov = vault_segment(provider)
        model_parts = [vault_segment(x) for x in model.split("/")] \
            if type(model) is str and len(model) <= 512 else []
        if len(model_parts) > 8:
            model_parts = []
        if not prov or not model_parts or not all(model_parts):
            return None
        secret = self._client.read_secret(
            f"providers/{prov}/" + "/".join(model_parts))
        if type(secret) is not dict:
            return None
        encrypted_ref = vault_text(secret.get("encrypted_credentials_ref"), cap=65536)
        key_name = vault_segment(secret.get("key_name"))
        if not encrypted_ref or not key_name:
            return None
        plaintext = self._client.decrypt(key_name, encrypted_ref)
        if type(plaintext) is not str or not plaintext \
                or len(plaintext) > 65536:
            return None
        ok, parsed = strict_json_loads(plaintext)
        return parsed if ok and type(parsed) is dict else None

    # --- Key Rotation Policy ---

    def check_rotation_needed(self, key_id: str, max_age_days: int = 90) -> bool:
        """Check if an API key needs rotation based on age."""
        secret = self.retrieve_api_key(key_id)
        if not secret:
            return False
        created_str = vault_text(secret.get("created_at"))
        if not created_str:
            return True
        # 本方法语义是「是否需要轮换」，返回 True = 判定为需要轮换；
        # 无法解析 created_at 时取 True 是 **fail-closed**（宁可提前轮换，
        # 也不让可能已过期的凭证继续服役），不是谎报成功。
        try:  # nosemgrep: jarvis-swallow-exception-return-success
            created = datetime.fromisoformat(created_str)
            # aware 戳（外部/新写入面）与 aware now 比；naive 存量
            # 是本机本地口径，与本地 now 比。混比抛 TypeError 会被
            # 下方 fail-closed 误判成「需轮换」。
            now = (datetime.now(timezone.utc) if created.tzinfo is not None
                   else datetime.now())
            if created > now:
                return True
            return now - created > timedelta(days=vault_max_age(max_age_days))
        except (ValueError, TypeError):
            return True

    def rotate_due_keys(self, max_age_days: int = 90) -> Dict[str, str]:
        """Find and rotate all keys due for rotation.

        Returns dict of key_id -> status.
        """
        results = {}
        keys = vault_keys(self._client.list_secrets("api-keys/"))
        for key_id in keys:
            if not vault_segment(key_id):
                continue
            if "/archive/" in key_id:
                continue
            if self.check_rotation_needed(key_id, max_age_days):
                try:
                    new_key = self.rotate_api_key(key_id)
                    results[key_id] = "rotated" if new_key else "failed"
                except Exception:
                    results[key_id] = "failed"
            else:
                results[key_id] = "ok"
        return results

    # --- Helpers ---

    @staticmethod
    def _hash_key(api_key: str) -> str:
        """Hash an API key for verification (SHA-256)."""
        return hashlib.sha256(api_key.encode()).hexdigest()

    @staticmethod
    def _generate_key() -> str:
        """Generate a new API key."""
        return f"sk-liu-{_secrets.token_urlsafe(32)}"
