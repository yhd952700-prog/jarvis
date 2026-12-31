import logging
from src.integrations.vault.client import VaultClient, VaultConfig

def test_vault_error_log_redacts_secret(caplog):
    c = VaultClient(VaultConfig())
    c._enforce_usable_backend = lambda: True
    class Boom:
        class secrets:
            class kv:
                class v2:
                    @staticmethod
                    def create_or_update_secret(**kw):
                        raise RuntimeError("api_key=sk-live-1234567890abcdef failed")
    c._client = Boom()
    with caplog.at_level(logging.ERROR):
        assert c.write_secret("p", {"k": "v"}) is False
    assert "sk-live-1234567890abcdef" not in caplog.text
