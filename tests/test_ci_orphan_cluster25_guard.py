"""Grafana 仪表盘必须真能被 provisioning 加载。

背景：configs/grafana/dashboards/*.json 直接挂进
/etc/grafana/provisioning/dashboards，但该目录只认 provider YAML，
且 JSON 是 API 导入格式（{"dashboard": {...}, "overwrite": ...}），
provisioning 只认裸 dashboard 模型；同时面板 datasource=Prometheus
却没有任何 datasource provisioning。仪表盘从未加载过。
"""

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DASH = REPO / "configs/grafana/dashboards/jarvis-ai-os-observability.json"
PROVIDER = REPO / "configs/grafana/provisioning/dashboards/provider.yaml"
DATASOURCE = REPO / "configs/grafana/provisioning/datasources/prometheus.yaml"


def test_dashboard_is_bare_model_not_api_wrapper():
    data = json.loads(DASH.read_text(encoding="utf-8"))
    assert "dashboard" not in data and "overwrite" not in data, (
        "provisioning 只认裸 dashboard 模型，API 导入包装不会被加载"
    )
    assert data.get("title") and data.get("panels"), "仪表盘缺 title/panels"


def test_provider_and_datasource_provisioning_wired():
    compose = (REPO / "docker-compose.observability.yml").read_text(
        encoding="utf-8"
    )
    assert "./configs/grafana/provisioning:/etc/grafana/provisioning" in compose
    assert "./configs/grafana/dashboards:/var/lib/grafana/dashboards" in compose
    assert "/etc/grafana/provisioning/dashboards\n" not in compose.replace(
        "./configs/grafana/provisioning:/etc/grafana/provisioning:ro\n", ""
    ) or "dashboards:/etc/grafana/provisioning/dashboards" not in compose
    provider = PROVIDER.read_text(encoding="utf-8")
    assert "path: /var/lib/grafana/dashboards" in provider
    datasource = DATASOURCE.read_text(encoding="utf-8")
    assert "name: Prometheus" in datasource
    assert "url: http://prometheus:9090" in datasource
