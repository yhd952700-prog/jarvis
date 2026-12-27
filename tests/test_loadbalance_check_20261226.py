"""Load-balance check guards (20261226). docs/LOADBALANCE-CHECK-20261226.md"""
import time

import pytest

from src.model_gateway.load_balancer import (
    EndpointCircuitBreakerConfig, EndpointHealth, HealthCheckConfig,
    LoadBalancingStrategy, ModelEndpoint, ModelLoadBalancer,
)


def ep(eid="e1", model="m", **kw):
    kw.setdefault("health", EndpointHealth.HEALTHY)
    return ModelEndpoint(endpoint_id=eid, model_id=model, **kw)


def test_begin_gates_availability_and_capacity():
    lb = ModelLoadBalancer()
    lb.add_endpoint(ep(enabled=False))
    assert lb.begin_request("e1") is False
    lb2 = ModelLoadBalancer()
    lb2.add_endpoint(ep(health=EndpointHealth.UNHEALTHY))
    assert lb2.begin_request("e1") is False
    lb3 = ModelLoadBalancer()
    lb3.add_endpoint(ep(max_connections=1))
    assert lb3.begin_request("e1") is True
    assert lb3.begin_request("e1") is False
    assert lb3.get_endpoint("e1").current_connections == 1
    assert lb3.get_endpoint("e1").total_requests == 1


def test_select_peeks_half_open_begin_consumes():
    lb = ModelLoadBalancer(circuit_breaker_config=EndpointCircuitBreakerConfig(
        failure_threshold=1, reset_timeout_seconds=0.01, half_open_limit=1))
    lb.add_endpoint(ep())
    lb.end_request("e1", success=False)
    time.sleep(0.02)
    for _ in range(3):
        assert lb.select_endpoint("m") is not None
    assert lb.begin_request("e1") is True
    assert lb.select_endpoint("m") is None
    assert lb.begin_request("e1") is False


def test_health_thresholds_and_disabled_config():
    calls = []
    cfg = HealthCheckConfig(enabled=False, check_fn=lambda e: calls.append(1) or False)
    lb = ModelLoadBalancer(health_check_config=cfg)
    lb.add_endpoint(ep())
    assert lb.run_health_check("e1") == EndpointHealth.HEALTHY
    assert calls == []
    cfg2 = HealthCheckConfig(failure_threshold=3, success_threshold=2,
                             check_fn=lambda e: False)
    lb2 = ModelLoadBalancer(health_check_config=cfg2)
    lb2.add_endpoint(ep())
    assert lb2.run_health_check("e1") == EndpointHealth.DEGRADED
    assert lb2.run_health_check("e1") == EndpointHealth.DEGRADED
    assert lb2.run_health_check("e1") == EndpointHealth.UNHEALTHY
    cfg2.check_fn = lambda e: True
    assert lb2.run_health_check("e1") == EndpointHealth.UNHEALTHY
    assert lb2.run_health_check("e1") == EndpointHealth.HEALTHY


def test_pool_resize_and_empty_model_and_metadata_alias():
    lb = ModelLoadBalancer()
    lb.add_endpoint(ep(max_connections=100))
    lb.add_endpoint(ep(max_connections=1))
    assert lb.begin_request("e1") is True
    assert lb.begin_request("e1") is False
    with pytest.raises(ValueError):
        lb.add_endpoint(ep(eid="e2", model=["x"]))
    md = {"k": [1]}
    e = ep(eid="e3", metadata=md)
    md["k"].append(2)
    assert e.metadata == {"k": [1]}


def test_failover_unknown_latency_not_preferred_and_prune():
    lb = ModelLoadBalancer()
    lb.add_endpoint(ep(eid="primary", avg_latency_ms=10))
    lb.add_endpoint(ep(eid="unknown", avg_latency_ms=0))
    lb.add_endpoint(ep(eid="measured", avg_latency_ms=50))
    assert lb.get_failover_endpoint("primary", "m").endpoint_id == "measured"
    for eid in ("primary", "unknown", "measured"):
        lb.remove_endpoint(eid)
    assert lb._model_endpoints == {}
    assert lb._round_robin_counters == {}


def test_weighted_zero_never_and_stats_normalized():
    lb = ModelLoadBalancer(strategy=LoadBalancingStrategy.WEIGHTED)
    lb.add_endpoint(ep(eid="zero", weight=0))
    lb.add_endpoint(ep(eid="pos", weight=10))
    assert {lb.select_endpoint("m").endpoint_id for _ in range(50)} == {"pos"}
    lb.get_endpoint("pos").health = "bogus"
    stats = lb.get_stats()
    assert stats["endpoints"]["pos"]["health"] == "unknown"
    assert stats["healthy_endpoints"] == 1
