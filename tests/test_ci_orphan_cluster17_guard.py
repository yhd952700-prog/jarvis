"""ci-orphan-cluster17: infra config files must have a real consumer.

infra/redis/redis.conf sat unmounted while every compose file passed
redis settings as CLI args, and the audit doc still listed the dead
conf as the Redis config. A non-compose file under infra/ must be
named by a compose file or a script (mount / launch), not only docs.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _consumer_text():
    texts = []
    for pattern in ("docker-compose*.yml", "infra/**/docker-compose*.yml",
                    "scripts/*.py"):
        for path in sorted(ROOT.glob(pattern)):
            texts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(texts)


def test_infra_config_files_have_consumer():
    consumers = _consumer_text()
    orphans = [
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "infra").rglob("*"))
        if path.is_file() and path.name != "docker-compose.yml"
        and path.name not in consumers
    ]
    assert orphans == [], orphans


def test_audit_doc_redis_pointer_is_live():
    doc = (ROOT / "docs/architecture/existing-codebase-audit.md").read_text(
        encoding="utf-8")
    assert "infra/redis/redis.conf" not in doc
    assert "infra/redis/docker-compose.yml" in doc
