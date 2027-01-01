"""Face 12 guard: qdrant whole-package pin, entry, deleted verdict."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_status_pin_and_honest_backend():
    from src.common.qdrant_status import PINNED_VERSION, qdrant_status
    assert PINNED_VERSION == "1.20.0"
    status = qdrant_status()
    assert status["provider"] == "qdrant-client"
    assert status["licence"] == "Apache-2.0"
    assert status["runs_vector_search"] is False
    assert "local SQLite" in status["note"]


def test_self_built_payload_verdict_deleted():
    import src.common.vector_value as vector_value
    assert not hasattr(vector_value, "judged_payload_filter")
    assert not hasattr(vector_value, "payload_filter_may_search")


def test_poc_official_embedded_usage():
    poc = (ROOT / "scripts/qdrant_vector_poc.py").read_text()
    for needle in ("QdrantClient(path=", "create_collection",
                   "VectorParams", "PointStruct", "query_points",
                   "FieldCondition", "MatchValue", "space-a",
                   "PointIdsList"):
        assert needle in poc
    assert "6333" not in poc
    assert "api_key" not in poc


def test_entry_and_ci_wiring():
    api = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert '"qdrant-check"' in api
    assert "_run_qdrant_check" in api
    workflow = (ROOT / ".github/workflows/tools-verify.yml").read_text()
    assert "scripts/qdrant_vector_poc.py" in workflow
    assert "packaging/ci-qdrant-poc-requirements.txt" in workflow
    req = (ROOT / "packaging/ci-qdrant-poc-requirements.txt").read_text()
    assert "qdrant-client==1.20.0" in req
    assert "--hash=sha256:" in req
