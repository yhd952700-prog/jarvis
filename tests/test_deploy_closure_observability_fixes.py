"""Actions run 49572501314 失败对照回归。

1. observability stack never healthy：容器内 Prometheus 经
   host.docker.internal 抓宿主网关，workflow 却只绑回环且 Host 白名单
   无该名；脚本 docker 模式不等 ready、L3 单次判定竞态。
2. deploy-closure：旧 os 世代登录/雇佣/Goal UI 已删，脚本等不存在的
   文本超时；无账号墙后应直达工作台，artifact 走文件页上传。
   另：docker 发布端口下容器看到桥网关对端，本机会话须显式 opt-in
   才认私有对端，否则部署版直达打不开。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_observability_workflow_gateway_scrapable_from_container():
    wf = _read(".github/workflows/deployed-stack-verification.yml")
    assert "--host 0.0.0.0 --port 8010" in wf
    assert "JARVIS_TRUSTED_HOSTS: 127.0.0.1,localhost,host.docker.internal" in wf
    assert "JARVIS_METRICS_TOKEN" in wf  # 鉴权不降


def test_observability_script_waits_ready_and_polls_target():
    src = _read("scripts/verify_observability_loop.py")
    docker_block = src.split('elif args.mode == "docker":', 1)[1]
    assert 'wait_ready(args.prom_url, "/-/ready")' in docker_block
    assert 'wait_ready(args.am_url, "/-/ready")' in docker_block
    assert "deadline = time.time() + 90.0" in src  # L3 轮询而非单次判定


def test_closure_drives_no_account_wall_direct_entry_and_files_upload():
    src = _read("scripts/verify_deployed_product_closure.py")
    # 旧 os 世代 UI 驱动已清零
    for stale in ("#os-principal", "#os-secret", "雇佣员工", "创建 Goal"):
        assert stale not in src, stale
    # ui2 直达（run 50874819749：旧连模型整屏门/文件页 hash 路由已删，
    # 判定未跟 ui2 致 console loads 败、artifact 未落盘）
    for stale in ("先跳过，直接进控制台", "/#/p/Files", "上传到当前目录"):
        assert stale not in src, stale
    assert "尚未连接模型" in src
    assert "创建员工" in src
    assert "direct entry to workbench without account login" in src
    assert "#composerDesk input[type=file]" in src
    assert "set_file_input" in src
    assert "artifact uploaded through the UI is listed" in src


def test_prod_compose_enables_docker_gateway_local_session():
    compose = _read("docker-compose.prod.yml")
    assert "JARVIS_LOCAL_SESSION_DOCKER_GATEWAY=1" in compose
    # api 端口仍只绑宿主回环（opt-in 的前提不放松）
    assert '"127.0.0.1:${JARVIS_HOST_PORT:-8080}:8080"' in compose


class _Req:
    def __init__(self, peer, headers):
        self.client = type("C", (), {"host": peer})()
        self.headers = headers


def _allowed(monkeypatch, peer, headers, env=None):
    if env is None:
        monkeypatch.delenv("JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", raising=False)
    else:
        monkeypatch.setenv("JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", env)
    from src.gateway.auth import local_session_allowed

    return local_session_allowed(_Req(peer, headers))


_LOOPBACK = {"host": "127.0.0.1:18000", "origin": "http://127.0.0.1:18000"}


def test_docker_gateway_peer_rejected_by_default(monkeypatch):
    assert _allowed(monkeypatch, "172.18.0.1", dict(_LOOPBACK)) is False


def test_docker_gateway_peer_allowed_only_with_optin(monkeypatch):
    assert _allowed(monkeypatch, "172.18.0.1", dict(_LOOPBACK), env="1") is True


def test_docker_gateway_peer_with_forwarded_header_rejected(monkeypatch):
    headers = dict(_LOOPBACK, **{"x-forwarded-for": "192.168.1.9"})
    assert _allowed(monkeypatch, "172.18.0.1", headers, env="1") is False


def test_docker_gateway_public_peer_rejected_even_with_optin(monkeypatch):
    assert _allowed(monkeypatch, "203.0.113.9", dict(_LOOPBACK), env="1") is False


def test_docker_gateway_non_loopback_host_rejected(monkeypatch):
    headers = {"host": "evil.example.com", "origin": "http://evil.example.com"}
    assert _allowed(monkeypatch, "172.18.0.1", headers, env="1") is False


def test_loopback_peer_still_allowed_without_optin(monkeypatch):
    assert _allowed(monkeypatch, "127.0.0.1", dict(_LOOPBACK)) is True


# --- E3 (run 50828387688): HostGuard Origin 与 local_session 同 opt-in ---

def _guard(monkeypatch, env=None):
    if env is None:
        monkeypatch.delenv("JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", raising=False)
    else:
        monkeypatch.setenv("JARVIS_LOCAL_SESSION_DOCKER_GATEWAY", env)
    from src.gateway.main import HostGuardMiddleware

    return HostGuardMiddleware(
        app=None, allowed_hosts=["127.0.0.1", "localhost"],
    )


def test_hostguard_docker_gateway_origin_allowed_only_with_optin(monkeypatch):
    origin, host = "http://127.0.0.1:18000", "127.0.0.1:18000"
    assert _guard(monkeypatch)._same_origin_loopback_allowed(
        origin, host, "172.18.0.1") is False
    assert _guard(monkeypatch, env="1")._same_origin_loopback_allowed(
        origin, host, "172.18.0.1") is True


def test_hostguard_docker_gateway_origin_forwarded_rejected(monkeypatch):
    guard = _guard(monkeypatch, env="1")
    assert guard._same_origin_loopback_allowed(
        "http://127.0.0.1:18000", "127.0.0.1:18000", "172.18.0.1",
        forwarded=True) is False


def test_hostguard_docker_gateway_public_peer_and_wrong_port_rejected(monkeypatch):
    guard = _guard(monkeypatch, env="1")
    assert guard._same_origin_loopback_allowed(
        "http://127.0.0.1:18000", "127.0.0.1:18000", "203.0.113.9") is False
    assert guard._same_origin_loopback_allowed(
        "http://127.0.0.1:9999", "127.0.0.1:18000", "172.18.0.1") is False
    assert guard._same_origin_loopback_allowed(
        "http://evil.example", "127.0.0.1:18000", "172.18.0.1") is False


def test_observability_forcing_primes_series_before_burst():
    src = _read("scripts/verify_observability_loop.py")
    assert "prime_status = _status()" in src
    assert "time.sleep(12.0)" in src
    assert 'host="0.0.0.0" if args.mode == "docker"' in src
