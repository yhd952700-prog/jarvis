"""
Vault Transit Crypto Integration for Jarvis AI OS

Wraps the Vault Transit secrets engine to provide:
- Sign/verify (asymmetric) for JWT signing
- HMAC-SHA256 (via Transit) for API key hashing with pepper
- Encrypt/decrypt (envelope) for sensitive data at rest
- Fallback to EncryptionManager when Vault is offline

Author: Jarvis OS Security Module
"""

import base64
import hashlib
import hmac
import logging
from typing import TYPE_CHECKING, Optional, Dict, Any
from src.common.base64_codec import b64_decode
from src.common.vault_value import (
    vault_flag, vault_transit_data, vault_transit_key_type,
    vault_transit_name, vault_transit_text, vault_transit_version)

if TYPE_CHECKING:  # 仅类型检查期导入；运行期在 __init__ 内按需导入
    from ..integrations.vault.client import VaultClient

logger = logging.getLogger(__name__)


class VaultTransitCrypto:
    """
    Vault Transit engine wrapper for cryptographic operations.

    Vault Transit provides:
    - RSA sign/verify (no private key ever leaves Vault)
    - HMAC-SHA256 issuance/verification (pepper stored in Vault)
    - AES-256-GCM encrypt/decrypt (data key never exposed)

    When Vault is unavailable, falls back to EncryptionManager.
    """

    def __init__(self, vault_client: Optional["VaultClient"] = None):
        try:
            # 延迟导入：Vault 是可选的离线降级能力，启动期不加载 hvac/requests
            # （实测约 0.9–2.0s）。只有真正构造 Transit 客户端时才付这个成本。
            if vault_client is None:
                from ..integrations.vault.client import VaultClient

                vault_client = VaultClient.get_instance()
            self._vault = vault_client
            self._vault.connect()
        except Exception as e:
            logger.debug("Vault client initialization failed: %s",
                         type(e).__name__)
            self._vault = None
        try:
            connected = vault_flag(getattr(self._vault, "connected", False))
        except Exception:
            connected = False
        self._offline = not connected

    @property
    def is_online(self) -> bool:
        if getattr(self, "_offline", True) is not False:
            return False
        try:
            return vault_flag(getattr(self._vault, "connected", False))
        except Exception:
            return False

    # ── HMAC (API Key Peppered Hash) ───────────────────────────

    def hmac_sha256(self, key_name: str, data: str) -> Optional[str]:
        """
        Compute HMAC-SHA256 via Vault Transit's HMAC API.

        The HMAC key is stored and managed by Vault (never exposed).
        The 'key_name' maps to a Transit key (e.g., 'api-key-hash-pepper').

        Returns hex digest string, or None if Vault unavailable.
        """
        key_name = vault_transit_name(key_name)
        data = vault_transit_text(data, cap=1024 * 1024)
        if self._offline is not False or not key_name or not data:
            return None
        try:
            result = self._vault._client.secrets.transit.generate_hmac(
                name=key_name,
                hash_input=base64.b64encode(
                    data.encode("utf-8")).decode("ascii"),
            )
            return vault_transit_text(
                vault_transit_data(result).get("hmac")) or None
        except Exception as e:
            logger.debug("Vault Transit HMAC failed for '{key_name}': %s", type(e).__name__)
            return None

    def verify_hmac(self, key_name: str, hmac_value: str, data: str) -> bool:
        """Verify HMAC-SHA256 via Vault Transit."""
        key_name = vault_transit_name(key_name)
        hmac_value = vault_transit_text(hmac_value)
        data = vault_transit_text(data, cap=1024 * 1024)
        if self._offline is not False or not key_name or not hmac_value or not data:
            return False
        try:
            result = self._vault._client.secrets.transit.verify_hmac(
                name=key_name,
                hmac=hmac_value,
                input=base64.b64encode(
                    data.encode("utf-8")).decode("ascii"),
            )
            # valid 只有真 True 才验过（"false"/1 读假）。
            return vault_flag(vault_transit_data(result).get("valid"))
        except Exception:
            return False

    # ── Asymmetric Sign/Verify (JWT) ───────────────────────────

    def sign_rsa_pkcs1v15_sha256(
        self, key_name: str, data: bytes
    ) -> Optional[str]:
        """
        Sign data with RSA-PKCS1v15-SHA256 via Vault Transit.

        The private key never leaves Vault. Returns hex-encoded signature.
        """
        key_name = vault_transit_name(key_name)
        if self._offline is not False or not key_name \
                or type(data) not in (bytes, bytearray) or not data \
                or len(data) > 1024 * 1024:
            return None
        try:
            b64_data = base64.b64encode(bytes(data)).decode()
            result = self._vault._client.secrets.transit.sign(
                name=key_name,
                input_data=b64_data,
                hash_algorithm="sha2-256",
                signature_algorithm="pkcs1v15",
            )
            return vault_transit_text(vault_transit_data(result).get("signature")) or None
        except Exception as e:
            logger.debug("Vault Transit sign failed for '{key_name}': %s", type(e).__name__)
            return None

    def verify_rsa_pkcs1v15_sha256(
        self, key_name: str, signature: str, data: bytes
    ) -> bool:
        """Verify RSA-PKCS1v15-SHA256 signature via Vault Transit."""
        key_name = vault_transit_name(key_name)
        signature = vault_transit_text(signature)
        if self._offline is not False or not key_name or not signature \
                or type(data) not in (bytes, bytearray) or not data \
                or len(data) > 1024 * 1024:
            return False
        try:
            b64_data = base64.b64encode(bytes(data)).decode()
            result = self._vault._client.secrets.transit.verify_signed(
                name=key_name,
                input_data=b64_data,
                signature=signature,
                hash_algorithm="sha2-256",
                signature_algorithm="pkcs1v15",
            )
            return vault_flag(vault_transit_data(result).get("valid"))
        except Exception:
            return False

    # ── Envelope Encryption (AES-256-GCM) ───────────────────────

    def encrypt(self, key_name: str, plaintext: str) -> Optional[Dict[str, Any]]:
        """
        Encrypt data via Vault Transit (AES-256-GCM).

        Returns {'ciphertext': ..., 'key_name': ..., 'version': ...}
        """
        key_name = vault_transit_name(key_name)
        plaintext = vault_transit_text(plaintext, cap=1024 * 1024)
        if self._offline is not False or not key_name or not plaintext:
            return None
        try:
            result = self._vault._client.secrets.transit.encrypt(
                name=key_name,
                plaintext=base64.b64encode(
                    plaintext.encode("utf-8")).decode("ascii"),
            )
            data = vault_transit_data(result)
            ciphertext = vault_transit_text(
                data.get("ciphertext"), cap=2 * 1024 * 1024)
            if not ciphertext:
                return None
            return {
                "ciphertext": ciphertext,
                "key_name": key_name,
                "version": vault_transit_version(data.get("version")),
            }
        except Exception as e:
            logger.debug("Vault Transit encrypt failed for '{key_name}': %s", type(e).__name__)
            return None

    def decrypt(self, key_name: str, ciphertext: str) -> Optional[str]:
        """Decrypt data via Vault Transit."""
        key_name = vault_transit_name(key_name)
        ciphertext = vault_transit_text(ciphertext, cap=2 * 1024 * 1024)
        if self._offline is not False or not key_name or not ciphertext:
            return None
        try:
            result = self._vault._client.secrets.transit.decrypt(
                name=key_name,
                ciphertext=ciphertext,
            )
            plain = vault_transit_text(
                vault_transit_data(result).get("plaintext"),
                cap=2 * 1024 * 1024)
            if not plain:
                return None
            return b64_decode(plain).decode("utf-8")
        except Exception as e:
            logger.debug("Vault Transit decrypt failed for '{key_name}': %s", type(e).__name__)
            return None

    # ── Transit Key Management ─────────────────────────────────

    def ensure_key(self, key_name: str, key_type: str = "hmac") -> bool:
        """
        Ensure a Transit key exists. Creates if not present.

        Args:
            key_name: Transit key name
            key_type: One of 'hmac', 'rsa', 'aes256
        """
        key_name = vault_transit_name(key_name)
        key_type = vault_transit_key_type(key_type)
        if self._offline is not False or not key_name or not key_type:
            return False
        try:  # nosemgrep: jarvis-swallow-exception-return-success
            self._vault._client.secrets.transit.create_key(
                name=key_name,
                type=key_type,
                exportable=False,  # private key never exported
                allow_plaintext_backup=False,
            )
            logger.info(f"Created Vault Transit key: {key_name} (type={key_type})")
            return True
        except Exception as exc:
            # nosemgrep: jarvis-swallow-exception-return-success
            # 此处的 return True **不是**谎报成功 —— 静态图案识别不出前面那道
            # read_key 校验，故显式结辩：
            #   走到下面 return True 的唯一路径 = read_key(key_name) 成功，
            #   即 Vault 明确回答「这个 key 存在且可读」。这才允许声称 ensure 成功。
            #   read_key 也失败时则走到 return False。
            # 若以后有人改动这段，请务必保留「宣称 True 前必须读到 key」这条前提。
            #
            # 原实现在此无条件 return True（注释仅写 "Key already exists"），
            # 会把 Vault 宕机 / 网络错误 / 权限不足**全部**静默成成功，
            # 调用方随后拿着一个从未被创建的 key 去加密 —— 典型的谎报成功。
            try:
                self._vault._client.secrets.transit.read_key(name=key_name)
            except Exception:
                logger.error(
                    "Transit key %r was not created and is not readable: %s",
                    key_name,
                    type(exc).__name__,
                )
                return False
            logger.debug(f"Transit key already exists: {key_name}")
            return True

    def rotate_transit_key(self, key_name: str) -> bool:
        """Rotate a Transit key (creates new version)."""
        key_name = vault_transit_name(key_name)
        if self._offline is not False or not key_name:
            return False
        try:
            self._vault._client.secrets.transit.rotate_key(name=key_name)
            logger.info(f"Rotated Vault Transit key: {key_name}")
            return True
        except Exception as e:
            logger.error("Failed to rotate Transit key '{key_name}': %s", type(e).__name__)
            return False

    # ── API Key Hashing (with pepper) ───────────────────────────

    def hash_api_key(self, raw_key: str, key_name: str = "api-key-hash-pepper") -> str:
        """
        Hash an API key for secure storage.

        When Vault is online, uses HMAC-SHA256 via Transit (pepper in Vault).
        When offline, falls back to SHA256 with a static pepper derived
        from the EncryptionManager master key.

        Args:
            raw_key: The raw API key value
            key_name: Vault Transit HMAC key name

        Returns:
            Hex-encoded hash string
        """
        raw_key = vault_transit_text(raw_key)
        key_name = vault_transit_name(key_name)
        if not raw_key or not key_name:
            raise ValueError("api key shape invalid")
        if self._offline is not False:
            # Offline fallback: SHA256 + pepper derived from the (now persisted)
            # EncryptionManager master key. The pepper is stable across restarts
            # because the master key is persisted, so stored hashes remain
            # verifiable.
            from .encryption import get_encryption_manager
            mgr = get_encryption_manager()
            pepper = mgr.master_key.hex()[:32]
            return hashlib.sha256(
                (pepper + raw_key).encode()
            ).hexdigest()

        # Online: use Vault Transit HMAC
        hmac_val = self.hmac_sha256(key_name, raw_key)
        if hmac_val:
            return hmac_val

        # Vault 在线但 HMAC 失败：绝不降级成无 pepper SHA256——
        # 那会存下一份与在线口径不一致、且更弱的哈希。抛错让
        # 调用方 fail-closed（与离线口径区分，离线走上方分支）。
        raise RuntimeError(
            "Vault Transit HMAC failed; refusing unpeppered hash fallback")

    def verify_api_key_hash(self, raw_key: str, stored_hash: str, key_name: str = "api-key-hash-pepper") -> bool:
        """
        Verify an API key against a stored hash.

        Uses constant-time comparison to prevent timing attacks.
        """
        raw_key = vault_transit_text(raw_key)
        stored_hash = vault_transit_text(stored_hash)
        if not raw_key or not stored_hash:
            return False
        try:
            computed = self.hash_api_key(raw_key, key_name)
        except Exception:
            return False
        if type(computed) is not str or not computed:
            return False
        return hmac.compare_digest(
            computed.encode("utf-8"), stored_hash.encode("utf-8"))


def get_vault_crypto() -> VaultTransitCrypto:
    """Get singleton VaultTransitCrypto instance."""
    return VaultTransitCrypto()
