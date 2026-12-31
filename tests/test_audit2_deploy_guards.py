"""AUDIT2 P1 部署护栏回归（A2-01/A2-04/A2-05）。

钉住：监控栈端口只绑回环、Grafana 密码必填无默认、高权限/Phoenix
服务 profile 门控、OTel 端口映射与 collector 配置一致；prod compose
镜像钉版、api 8080 只绑回环、postgres/redis 无弱默认且 fail-closed；
NSIS 安装目录黑名单 + 卸载递归删除前标志文件校验。
A2-02（SBOM 201）由 tests/test_sbom_generation_e26.py 钉住。
A2-03 证书方案按裁定不改，本文件不涉及。
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _compose(name: str) -> dict:
    return yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))


def _env(service: dict) -> dict[str, str]:
    env = service.get("environment") or []
    if isinstance(env, dict):
        return {str(k): str(v) for k, v in env.items()}
    out = {}
    for item in env:
        key, _, value = str(item).partition("=")
        out[key] = value
    return out


def _ports(service: dict) -> list[str]:
    return [str(p) for p in service.get("ports") or []]


# ---- A2-01 监控栈 -------------------------------------------------------

def test_observability_ports_loopback_only():
    services = _compose("docker-compose.observability.yml")["services"]
    published = {name: _ports(svc) for name, svc in services.items()}
    assert any(published.values()), "监控栈应仍发布回环端口供本机查看"
    for name, ports in published.items():
        for port in ports:
            assert port.startswith("127.0.0.1:"), f"{name} 端口未绑回环: {port}"


def test_grafana_password_required_no_default():
    grafana = _compose("docker-compose.observability.yml")["services"]["grafana"]
    password = _env(grafana)["GF_SECURITY_ADMIN_PASSWORD"]
    assert password.startswith("${GF_SECURITY_ADMIN_PASSWORD:?"), password
    assert ":-" not in password, "Grafana 密码不得带默认值"


def test_prometheus_lifecycle_api_disabled():
    prom = _compose("docker-compose.observability.yml")["services"]["prometheus"]
    assert "--web.enable-lifecycle" not in " ".join(prom.get("command") or [])


def test_otel_port_mapping_matches_collector_config():
    # configs/observability/otel-collector.yml: gRPC 4317 / HTTP 4318
    services = _compose("docker-compose.observability.yml")["services"]
    assert _ports(services["otel-collector"]) == [
        "127.0.0.1:4317:4317",
        "127.0.0.1:4318:4318",
        "127.0.0.1:8889:8889",
    ]
    # Tempo 的 4317 只走内网（collector -> tempo:4317），不再与宿主端口冲突
    assert not any("4317" in p for p in _ports(services["tempo"]))


def test_host_privileged_and_phoenix_services_profile_gated():
    services = _compose("docker-compose.observability.yml")["services"]
    for name in ("node-exporter", "cadvisor"):
        assert services[name].get("profiles") == ["host-metrics"], name
    phoenix = services["phoenix"]
    assert phoenix.get("profiles") == ["phoenix"]
    assert ":latest" not in phoenix["image"]
    assert "PHOENIX_IMAGE_TAG" in phoenix["image"], "Phoenix 镜像须钉版注入"


# ---- A2-05 prod compose -------------------------------------------------

def test_prod_api_image_pinned_and_port_loopback():
    api = _compose("docker-compose.prod.yml")["services"]["api"]
    assert api["image"] == "jarvis-ai-os:1.0.0"
    assert _ports(api) == ["127.0.0.1:${JARVIS_HOST_PORT:-8080}:8080"], "8080 不得绕过 nginx 直暴露"


def test_prod_no_weak_secret_defaults():
    text = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
    services = _compose("docker-compose.prod.yml")["services"]
    postgres_pw = _env(services["postgres"])["POSTGRES_PASSWORD"]
    assert postgres_pw == "${POSTGRES_PASSWORD:-}", postgres_pw
    redis = services["redis"]
    assert _env(redis)["REDIS_PASSWORD"] == "${REDIS_PASSWORD:-}"
    command = " ".join(str(c) for c in redis["command"])
    assert "REDIS_PASSWORD must be set" in command, "redis 未设密码须 fail-closed 退出"
    # 密码经 stdin 配置喂 redis-server（argv 里出现会被 ps 看见，
    # lint cluster36 已收归 stdin 形）；--requirepass 回 argv 即红。
    assert "requirepass" in command and "redis-server -" in command
    assert "--requirepass" not in command
    # 密钥类变量不得带非空默认值（POSTGRES_USER:-jarvis 是用户名，不在此列）
    import re

    assert not re.search(r"(?:PASSWORD|SECRET_KEY|_SECRET):-[^}\s]", text)
    for name, svc in services.items():
        assert ":latest" not in str(svc.get("image", "")), name


def test_prod_redis_healthcheck_authenticates():
    redis = _compose("docker-compose.prod.yml")["services"]["redis"]
    health = " ".join(str(c) for c in redis["healthcheck"]["test"])
    assert "REDIS_PASSWORD" in health and "ping" in health


# ---- A2-04 NSIS 目录护栏（证书/双安装器方案不改） ------------------------

def test_nsis_install_dir_blacklist():
    nsi = (ROOT / "installer" / "jarvis-setup.nsi").read_text(encoding="utf-8")
    assert "!macro JarvisGuardInstDir" in nsi
    verify = nsi.split("Function .onVerifyInstDir", 1)[1].split("FunctionEnd", 1)[0]
    assert "JarvisGuardInstDir" in verify
    for token in (r"D:\JarvisData", "$WINDIR", "$SYSDIR", "$PROGRAMFILES",
                  "$PROFILE", "$DOCUMENTS", "$DESKTOP"):
        assert token in nsi, token


def test_nsis_uninstall_guard_before_recursive_delete():
    nsi = (ROOT / "installer" / "jarvis-setup.nsi").read_text(encoding="utf-8")
    uninstall = nsi.split('Section "Uninstall"', 1)[1]
    guard_at = uninstall.index("JarvisGuardInstDir")
    delete_at = uninstall.index('RMDir /r "$INSTDIR"')
    assert guard_at < delete_at, "护栏必须在递归删除之前"
    for marker in (r"$INSTDIR\src\__init__.py", r"$INSTDIR\Jarvis.bat",
                   r"$INSTDIR\console\index.html", r"$INSTDIR\Uninstall-Jarvis.exe"):
        at = uninstall.index(marker)
        assert guard_at < at < delete_at, marker
    assert "uninstall_guard_fail" in uninstall
