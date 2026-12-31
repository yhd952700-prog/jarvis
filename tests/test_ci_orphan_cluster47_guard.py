"""orphan cluster47 guard (CI 52942131630 FAILED303).

Three uncovered faces: caldav CalendarStore under a
topic-naming tmp dir (test_sync_credential_shapes0) read as
labelled credential and refused; hyperframes node validator
unregistered in dual-engine registry; audit2 redis guard still
demanded --requirepass in argv after stdin收归.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_calendar_topic_dir_path_accepted_real_secret_refused():
    from src.common.calendar_value import path_or_none

    topic = ("/tmp/pytest-of-runner/pytest-0/"
             "test_sync_credential_shapes0/cal.db")
    assert path_or_none(Path(topic)) == Path(topic)
    assert path_or_none(Path("/tmp/password_hunter2/cal.db")) is None
    assert path_or_none(Path(
        "/tmp/test_sync_credential_shapes0/sk-live123456789/cal.db"
    )) is None


def test_topic_segment_single_authority():
    from src.common.path_value import topic_probe_path, topic_segment

    assert topic_segment("test_missing_password_is_reada0")
    assert topic_segment("test_sync_credential_shapes0")
    assert not topic_segment("password_hunter2")
    assert not topic_segment("credential_shapes")
    assert topic_probe_path("/tmp/test_a_credential_b0/x") == "/tmp/topic/x"
    backup = (REPO / "src/common/backup_value.py").read_text(
        encoding="utf-8")
    assert "_TOPIC_LABEL_WORDS" not in backup
    assert "topic_probe_path" in backup


def test_hyperframes_node_surface_registered():
    from src.common.dual_engine_registry import EXISTING_NODE_SURFACES

    surface = EXISTING_NODE_SURFACES["hyperframes_validator"]
    assert "hyperframes_status.py" in surface["evidence"]
    assert surface["disposition"]
    guard = (REPO / "tests/governance/test_dual_engine_registry.py"
             ).read_text(encoding="utf-8")
    assert "src/common/hyperframes_status.py" in guard


def test_prod_redis_password_via_stdin_not_argv():
    compose = (REPO / "docker-compose.prod.yml").read_text(
        encoding="utf-8")
    assert "requirepass" in compose
    assert "redis-server -" in compose
    assert "--requirepass" not in compose
