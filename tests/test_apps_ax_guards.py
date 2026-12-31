"""apps-ax guards: new connect-apps entries honest, never fake-connected."""
import os
import tempfile

import pytest

from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault, PROVIDERS)
from src.integrations.connect_apps import ConnectAppsService

NEW = ["woocommerce", "freshdesk", "greenhouse", "docusign",
       "canvas", "fitbit", "homeassistant", "mercury"]


@pytest.fixture()
def svc():
    with tempfile.TemporaryDirectory() as d:
        yield ConnectAppsService(
            ConnectionCenter(path=os.path.join(d, "c.db"),
                             vault=InMemoryCredentialVault()),
            space_validator=lambda meta, owners=None: None)


def test_new_providers_registered_with_revoke_path():
    for sid in NEW:
        meta = PROVIDERS[sid]
        assert meta["display_name"] and meta["default_scopes"]
        assert meta["revoke_path"]
        assert meta["provider_revoke_supported"] is False


def test_api_key_entries_save_unverified_never_connected(svc):
    for sid in NEW:
        if PROVIDERS[sid]["auth_method"] != "api_key":
            continue
        acc = svc.create_account(sid, label="试用")
        assert acc["status"] == "not_connected"
        out = svc.connect_api_key(acc["account_id"],
                                  api_key="fake-test-key-not-real")
        assert out["status"] == "saved_unverified"
        assert out["verified"] is False


def test_oauth_entries_honest_without_client_and_build_url(svc):
    for sid in NEW:
        if PROVIDERS[sid]["auth_method"] != "oauth_authorization_code":
            continue
        acc = svc.create_account(sid, label="试用")
        assert acc["oauth_available"] is True
        with pytest.raises(ValueError, match="未配置"):
            svc.begin_oauth(acc["account_id"],
                            redirect_uri="http://127.0.0.1:19052/cb")
        r = svc.begin_oauth(acc["account_id"],
                            redirect_uri="http://127.0.0.1:19052/cb",
                            client_id="dummy-client")
        assert r["authorize_url"].startswith(
            PROVIDERS[sid]["authorize_url"] + "?")
        assert r["scopes"] == PROVIDERS[sid]["default_scopes"]
