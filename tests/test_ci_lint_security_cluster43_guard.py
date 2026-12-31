"""Shipped Alertmanager configs must be loadable by Alertmanager.

The main config used the singular ``email_config:`` map (schema wants
the ``email_configs:`` list), carried a top-level ``alerts:`` block
(rules belong in Prometheus rule_files), and set no SMTP smarthost --
strict config decode rejected the whole file, so the container
crash-looped while the stack looked configured. Census every shipped
Alertmanager config: top-level and receiver keys must be schema keys,
every ``*_configs`` must be a list, email needs a smarthost, and
every routed receiver must exist.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = [
    ROOT / "configs" / "alertmanager" / "alertmanager.yml",
    ROOT / "infra" / "observability" / "alertmanager.docker.yml",
]
TOP_KEYS = {"global", "route", "receivers", "templates",
            "inhibit_rules", "mute_time_intervals", "time_intervals"}
RECEIVER_KEYS = {"name", "email_configs", "webhook_configs",
                 "slack_configs", "pagerduty_configs",
                 "opsgenie_configs", "victorops_configs",
                 "pushover_configs", "wechat_configs",
                 "telegram_configs", "discord_configs",
                 "msteams_configs", "msteamsv2_configs",
                 "sns_configs", "webex_configs", "jira_configs",
                 "rocketchat_configs"}


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _routed_receivers(route):
    names = []
    if isinstance(route, dict):
        if route.get("receiver"):
            names.append(route["receiver"])
        for child in route.get("routes") or []:
            names.extend(_routed_receivers(child))
    return names


def test_alertmanager_configs_match_schema_shape():
    assert len(CONFIGS) >= 2
    for path in CONFIGS:
        cfg = _load(path)
        assert set(cfg) <= TOP_KEYS, (path, set(cfg) - TOP_KEYS)
        receivers = cfg.get("receivers") or []
        assert receivers, path
        names = set()
        for receiver in receivers:
            assert set(receiver) <= RECEIVER_KEYS, (
                path, set(receiver) - RECEIVER_KEYS)
            names.add(receiver["name"])
            for key, value in receiver.items():
                if key.endswith("_configs"):
                    assert isinstance(value, list), (path, key)
            if receiver.get("email_configs"):
                global_cfg = cfg.get("global") or {}
                assert global_cfg.get("smtp_smarthost") or all(
                    item.get("smarthost")
                    for item in receiver["email_configs"]), path
        for routed in _routed_receivers(cfg.get("route")):
            assert routed in names, (path, routed)


def test_main_alertmanager_routes_critical_and_default():
    cfg = _load(CONFIGS[0])
    names = {r["name"] for r in cfg["receivers"]}
    assert {"default", "critical-alerts"} <= names
    assert cfg["route"]["receiver"] == "default"
    critical = [r for r in cfg["route"]["routes"]
                if r.get("receiver") == "critical-alerts"]
    assert critical, cfg["route"]
