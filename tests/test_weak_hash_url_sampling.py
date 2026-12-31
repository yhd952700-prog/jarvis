"""弱哈希5+URL校验24抽样配套：真缺陷修复回归。"""
import base64
import hashlib

from src.ai.model_config import ModelConfigStore, _derive_env_key, _derive_key


def test_env_key_uses_pbkdf2_not_bare_sha256():
    strong = _derive_env_key("passphrase")
    assert strong != hashlib.sha256(b"passphrase").digest()
    assert strong == _derive_env_key("passphrase")  # 确定性，重启可解
    assert len(strong) == 32


def test_legacy_env_ciphertext_still_decrypts(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_MODEL_CONFIG_KEY", "legacy-pass")
    store = ModelConfigStore(db_path=str(tmp_path / "m.db"),
                             key_path=str(tmp_path / "k.key"))
    # 用旧裸 SHA-256 派生手工造存量密文
    from src.security.encryption import AesGcmCipher
    enc = AesGcmCipher(_derive_key("legacy-pass")).encrypt(
        b"sk-old", associated_data=b"ai-model:m1")
    from src.ai import model_config as mc
    stored = mc._ENC_PREFIX + base64.b64encode(enc.nonce).decode() + ":" + \
        base64.b64encode(enc.ciphertext).decode()
    assert store._decrypt_secret("m1", stored) == "sk-old"
    # 新写入走强派生且可解
    new_stored = store._encrypt_secret("m1", "sk-new")
    assert store._decrypt_secret("m1", new_stored) == "sk-new"


def test_evidence_chain_no_substring_wikipedia():
    src = open("sidecar/src/evidence-chain.ts", encoding="utf-8").read()
    assert 'endsWith("wikipedia.org")' not in src
    assert 'host === "wikipedia.org"' in src


def test_secret_verify_constant_time():
    src = open("src/integrations/vault/secret_manager.py",
               encoding="utf-8").read()
    assert "hmac.compare_digest" in src
