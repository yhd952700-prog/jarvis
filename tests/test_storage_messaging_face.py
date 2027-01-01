"""Storage/messaging face guard: licence split + whole-official pins.

SBOM winner batch 5: minio-py client (Apache-2.0) is the shipped
S3 sole authority while the MinIO server (AGPL-3.0, archived) is
restricted and never taken; nats-py client + NATS server are
Apache-2.0. This guard pins that adjudication so the AGPL server
never creeps in as a fixture or bundle, and neither shipped
entry loses its backing package.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_minio_client_winner_pin_and_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"minio>=7.2.20"' in pyproject
    assert "S3 object-storage sole authority" in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "minio==7.2.20" in req
    exit_src = (ROOT / "src/common/minio_endpoint.py").read_text()
    assert "from minio import Minio" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "minio_endpoint.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from minio import" not in text, path
        assert "\nimport minio" not in text, path


def test_nats_client_winner_pin_and_single_exit():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"nats-py>=2.17.0"' in pyproject
    assert "NATS client sole authority" in pyproject
    req = (ROOT / "requirements.txt").read_text()
    assert "nats-py==2.17.0" in req
    exit_src = (ROOT / "src/common/nats_url.py").read_text()
    assert "from nats.aio.client import Client" in exit_src
    for path in (ROOT / "src").rglob("*.py"):
        if path.name == "nats_url.py":
            continue
        text = path.read_text(errors="ignore")
        assert "from nats.aio" not in text, path
        assert "from nats import" not in text, path
        assert "\nimport nats\n" not in text, path


def test_entries_registry_notice_sbom_same_batch():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"minio-endpoint-check"' in api
    assert '"nats-url-check"' in api
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: minio" in registry
    assert "name: nats-py" in registry
    assert "AGPL-3.0" in registry  # server adjudication recorded
    notice = (ROOT / "NOTICE.md").read_text()
    assert "minio (Apache-2.0, 7.2.20)" in notice
    assert "nats-py (Apache-2.0, 2.17.0)" in notice
    sbom = (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text()
    assert "pkg:pypi/minio@7.2.20" in sbom
    assert "pkg:pypi/nats-py@2.17.0" in sbom


def test_poc_and_workflow_pinned_agpl_server_absent():
    poc = (ROOT / "scripts/storage_messaging_poc.py").read_text()
    assert '"minio": "7.2.20"' in poc
    assert '"nats-py": "2.17.0"' in poc
    assert "nats:2.15.4-alpine" in poc
    assert "chrislusf/seaweedfs:4.57" in poc
    assert "AGPL-3.0" in poc and "never taken" in poc
    assert "minio/minio" not in poc
    assert ":latest" not in poc
    for op in ("make_bucket", "put_object", "stat_object",
               "get_object", "list_objects",
               "presigned_get_object", "remove_object",
               "remove_bucket", "add_stream", "pull_subscribe",
               "delete_stream"):
        assert op in poc, op
    assert "NOT_VERIFIED" in poc
    wf = (ROOT / ".github/workflows"
          / "storage-messaging-verify.yml").read_text()
    assert "--require-hashes" in wf
    assert ("packaging/ci-storage-messaging-poc-requirements.txt"
            in wf)
    req = (ROOT / "packaging"
           / "ci-storage-messaging-poc-requirements.txt").read_text()
    assert "minio==7.2.20" in req
    assert "nats-py==2.17.0" in req
    assert "--hash=sha256:" in req
    assert "main" in wf and "recovery/ci-root-cause" in wf
