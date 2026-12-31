"""config/ 不得再留第二份可观测性配置权威。

背景：config/prometheus.yml + alert-rules.yaml + grafana-dashboard.json
是死副本——docker-compose.observability.yml 真挂载的是
configs/observability/* 与 configs/grafana/dashboards/；死副本的
metrics_path=/metrics（无此路由）、exporter job 指向不存在的服务，
照它部署抓不到任何指标。唯一权威在 configs/。
"""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

DEAD_TRIO = ("prometheus.yml", "alert-rules.yaml", "grafana-dashboard.json")
LIVE = (
    "configs/observability/prometheus.yml",
    "configs/observability/rules/jarvis-ai-os-alerts.yml",
    "configs/grafana/dashboards/jarvis-ai-os-observability.json",
)


def test_no_dead_observability_duplicate_in_config():
    present = [name for name in DEAD_TRIO if (REPO / "config" / name).exists()]
    assert not present, (
        f"config/ 里又出现可观测性死副本 {present}；"
        "唯一权威是 configs/observability/ 与 configs/grafana/"
    )


def test_live_observability_configs_exist_and_are_mounted():
    compose = (REPO / "docker-compose.observability.yml").read_text(
        encoding="utf-8"
    )
    for rel in LIVE:
        assert (REPO / rel).is_file(), f"真挂载配置缺失：{rel}"
    assert "./configs/observability/prometheus.yml" in compose
    assert "./configs/grafana/dashboards" in compose
