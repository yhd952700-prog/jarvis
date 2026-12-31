from src.common.note_value import (
    judged_meeting_capture,
    meeting_capture_may_start,
)

BASE = dict(
    capture_mode="device_audio",
    participants_consented=True,
    storage="local",
    transcription="local",
    summary="local",
)


def test_bot_free_local_capture_may_start():
    assert judged_meeting_capture(**BASE) == "capture_local_private"
    assert meeting_capture_may_start(**BASE) is True


def test_no_consent_never_captures():
    kw = {**BASE, "participants_consented": False}
    assert judged_meeting_capture(**kw) == "refuse_no_consent"
    assert meeting_capture_may_start(**kw) is False


def test_bot_joining_call_is_not_the_private_mode():
    kw = {**BASE, "capture_mode": "bot_join"}
    assert judged_meeting_capture(**kw) == "refuse_bot_join"
    assert meeting_capture_may_start(**kw) is False


def test_cloud_faces_are_named_not_called_private():
    # Transcription and summary are separate choices; either
    # going cloud means the session is not local-private.
    for field in ("transcription", "summary", "storage"):
        kw = {**BASE, field: "cloud"}
        assert judged_meeting_capture(**kw) == "capture_cloud_disclosed"
    kw = {**BASE, "transcription": "byok_cloud"}
    assert judged_meeting_capture(**kw) == "capture_cloud_disclosed"


def test_garbage_never_captures():
    for field, bad in (
        ("capture_mode", "mic"), ("capture_mode", None),
        ("storage", "disk"), ("transcription", ""),
        ("summary", "gpt"), ("participants_consented", "yes"),
        ("participants_consented", 1),
    ):
        kw = {**BASE, field: bad}
        assert judged_meeting_capture(**kw) is None
        assert meeting_capture_may_start(**kw) is False
