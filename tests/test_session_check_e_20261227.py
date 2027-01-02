"""Session check e: Hermes lifecycle verdict refill shapes fail-closed."""
import pytest

import src.dual_engine.session_lifecycle_judgement as dj
import src.integrations.hermes.session_lifecycle as sl


@pytest.fixture
def fake(monkeypatch):
    def set_verdict(verdict):
        # Memoised clean verdicts must not bypass the fake
        # (CI 53274855113: garbage action read cached "hi").
        sl._VERDICT_CACHE.clear()
        monkeypatch.setattr(dj, "judge", lambda m, p: verdict)
    return set_verdict


def test_enabled_allowed_only_true_bool(fake):
    fake({"action": "enabled", "enabled": "false"})
    with pytest.raises(RuntimeError):
        sl.session_lifecycle_enabled()
    fake({"action": "enabled", "enabled": ["SECRET"]})
    with pytest.raises(RuntimeError):
        sl.session_lifecycle_enabled()
    fake({"action": "enabled"})
    with pytest.raises(RuntimeError):
        sl.session_lifecycle_enabled()
    fake({"action": "enabled", "enabled": True})
    assert sl.session_lifecycle_enabled() is True
    fake({"action": "allowed", "allowed": "false"})
    with pytest.raises(RuntimeError):
        sl.auto_title_allowed("t", "derived")
    fake({"action": "allowed", "allowed": False})
    assert sl.auto_title_allowed("t", "derived") is False


def test_validate_source_no_echo(fake):
    fake({"action": "invalid"})
    with pytest.raises(ValueError) as ei:
        sl.validate_title_source(["SECRET"])
    assert "SECRET" not in str(ei.value)
    fake({"action": ["SECRET"]})
    with pytest.raises(RuntimeError):
        sl.validate_title_source("user")
    fake({"action": "valid"})
    assert sl.validate_title_source("user") == "user"


def test_next_title_n_judged(fake):
    for bad in ("2", -5, 1, True, 10 ** 30, ["SECRET"]):
        fake({"action": "title", "n": bad})
        with pytest.raises(RuntimeError):
            sl.next_title_in_lineage("Base", [])
    fake({"action": "garbage", "n": 0})
    with pytest.raises(RuntimeError):
        sl.next_title_in_lineage("Base", [])
    fake({"action": "title", "n": 0})
    assert sl.next_title_in_lineage("Base", []) == "Base"
    fake({"action": "title", "n": 2})
    assert sl.next_title_in_lineage("Base", []) == "Base (2)"
    fake({"action": "empty_base"})
    with pytest.raises(ValueError):
        sl.next_title_in_lineage("Base", [])


def test_clean_segments_judged(fake):
    fake({"action": "clean", "segments": [[0, 9999]]})
    with pytest.raises(RuntimeError):
        sl.clean_activity_label("hi")
    fake({"action": "clean", "segments": [[-1, -1]] * 100000})
    with pytest.raises(RuntimeError):
        sl.clean_activity_label("hi")
    fake({"action": "clean", "segments": "ab"})
    with pytest.raises(RuntimeError):
        sl.clean_activity_label("hi")
    fake({"action": "clean", "segments": [[0, 2]]})
    assert sl.clean_activity_label("hi") == "hi"
    fake({"action": "default", "take": 999})
    with pytest.raises(RuntimeError):
        sl.clean_end_reason("x")
    fake({"action": "default", "take": -1})
    with pytest.raises(RuntimeError):
        sl.clean_end_reason("x")
    fake({"action": "default", "take": 5})
    assert sl.clean_end_reason("") == "ended"
    fake({"action": "garbage", "segments": []})
    with pytest.raises(RuntimeError):
        sl.clean_activity_label("hi")


def test_component_and_raise_judged(fake):
    fake({"action": "component", "use_session": "false", "start": 0,
          "end": 3, "needs_digest": "false"})
    with pytest.raises(RuntimeError):
        sl.safe_session_filename_component("abc/def")
    fake({"action": "component", "use_session": False, "start": -5,
          "end": 9999, "needs_digest": False})
    with pytest.raises(RuntimeError):
        sl.safe_session_filename_component("abc")
    fake({"action": "component", "use_session": False, "start": 0,
          "end": 3, "needs_digest": False})
    assert sl.safe_session_filename_component("abc") == "abc"
    fake({"action": "raise", "source": ["SECRET"]})
    with pytest.raises(RuntimeError) as ei:
        sl.session_lifecycle_enabled()
    assert "SECRET" not in str(ei.value)
    fake({"action": "raise", "source": "nope"})
    with pytest.raises(RuntimeError):
        sl.session_lifecycle_enabled()
    fake("garbage")
    with pytest.raises(RuntimeError):
        sl.session_lifecycle_enabled()
