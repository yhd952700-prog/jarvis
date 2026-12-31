"""orphan cluster24: dead deploy-config copies stay deleted.

config/docker.env was a second env template no compose stack loads
(docker-compose.yml env_file is .env, templated by .env.example) and
it carried nonempty placeholder secrets; config/nginx.conf was a
second nginx site no stack mounts (docker-compose.prod.yml mounts
nginx.conf/jarvis.conf) pointing at an example.com certificate.
scripts/check_env_drift.py must check the live template only.
Packaging/purge exclusion lists keep naming both files so old
installs still get purged; that is not a consumer.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dead_deploy_config_copies_stay_deleted():
    assert not (ROOT / "config" / "docker.env").exists(), (
        "config/docker.env is back; .env.example is the sole template"
    )
    assert not (ROOT / "config" / "nginx.conf").exists(), (
        "config/nginx.conf is back; nginx.conf/jarvis.conf is the "
        "sole nginx site"
    )


def test_live_deploy_config_authorities_wired():
    assert (ROOT / ".env.example").exists()
    assert (ROOT / "nginx.conf" / "jarvis.conf").exists()
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "env_file:" in compose and "- .env" in compose
    assert "docker.env" not in compose
    prod = (ROOT / "docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "./nginx.conf/jarvis.conf:/etc/nginx/conf.d/default.conf" in prod
    assert "config/nginx" not in prod
    drift = (ROOT / "scripts" / "check_env_drift.py").read_text(
        encoding="utf-8"
    )
    assert "docker.env" not in drift, (
        "check_env_drift must check .env.example, not the deleted copy"
    )
    assert ".env.example" in drift
