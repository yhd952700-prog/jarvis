"""Dual-engine 221A: adapter catalog judgement TS sole authority."""
from __future__ import annotations

import pytest

import src.integrations.adapter_contract as catalog
from src.dual_engine.adapter_catalog_judgement import build_request


def test_contract_shape():
    request = build_request(
        "adapter_catalog", "global_legacy", {"phase": "select"})
    assert request["method"] == "adapter_catalog"
    assert request["space_id"] == "global_legacy"


def _patch(monkeypatch, adapters, providers, registered=None,
           oauth=None, upstream=(), declared=None):
    monkeypatch.setattr(catalog, "ADAPTER_CLASS_NAMES", adapters)
    monkeypatch.setattr(catalog, "PROVIDERS", providers)
    monkeypatch.setattr(catalog, "coverage_report", lambda: {
        "registered": registered or {},
        "registered_write_methods": 7,
        "bypass_count": 1,
    })
    monkeypatch.setattr(
        catalog, "oauth_available",
        oauth or (lambda service_id: False))
    monkeypatch.setattr(
        catalog, "_declared_auth",
        declared or (lambda service_id: None))
    import src.integrations.connect_apps as connect_apps
    monkeypatch.setattr(
        connect_apps, "UPSTREAM_VERIFIABLE_SERVICES", upstream)


def test_catalog_union_fallbacks_and_counts(monkeypatch):
    _patch(
        monkeypatch,
        {"google_drive": "GoogleDriveAdapter", "slack": "SlackAdapter"},
        {
            "gmail": {
                "display_name": "Gmail", "auth_method": "oauth_authorization_code",
                "default_scopes": ["read"], "channel": True,
            },
            "slack": {},
        },
        registered={"GoogleDriveAdapter": ["a", "b", "c"]},
        oauth=lambda service_id: service_id == "gmail",
        upstream=("gmail",),
        declared=lambda service_id: "api_key",
    )
    result = catalog.adapter_catalog()
    assert [s["service_id"] for s in result["services"]] == [
        "gmail", "google_drive", "slack"]
    gmail, drive, slack = result["services"]
    assert gmail["display_name"] == "Gmail"
    assert gmail["adapter_class"] is None
    assert gmail["adapter_module"] is None
    assert gmail["write_methods"] == 0
    assert gmail["connect_path"] == "oauth"
    assert gmail["upstream_verifiable"] is True
    assert gmail["channel"] is True
    assert drive["display_name"] == "Google Drive"
    assert drive["adapter_module"] == (
        "src.integrations.google_drive_adapter")
    assert drive["write_methods"] == 3
    assert drive["auth_method"] == "api_key"
    assert drive["connect_path"] == "connect-api-key"
    assert slack["connect_path"] == "connect-slack"
    assert result["service_count"] == 3
    assert result["adapter_count"] == 2
    assert result["provider_count"] == 2
    assert result["registered_write_methods"] == 7
    assert result["write_bypass_count"] == 1


def test_catalog_empty_and_probe_error(monkeypatch):
    _patch(monkeypatch, {}, {})
    result = catalog.adapter_catalog()
    assert result["services"] == []
    assert result["service_count"] == 0

    def boom():
        raise RuntimeError("coverage down")

    monkeypatch.setattr(catalog, "coverage_report", boom)
    with pytest.raises(RuntimeError, match="coverage down"):
        catalog.adapter_catalog()
