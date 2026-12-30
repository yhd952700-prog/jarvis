"""shard39: secret-shaped desktop session ids fail closed neutral.

CI 52734254767 test_screen_frame_closed_error_neutral_and_status_flags
expected SessionClosedError for a session stored under a secret-shaped
id, but session lookup judgement refuses secret-shaped ids before
dict.get (fail-closed), so it raises SessionNotFoundError instead.
Pin both halves: innocent minted id reaches the closed branch with a
neutral error; secret-shaped id is refused at lookup, neutral, and
the secret never rides the error.
"""
from __future__ import annotations

import pytest

SECRET = "sk-" + "screen-secret-" + "1234567890"


def _svc(sid):
    from src.ai.desktop_control.service import DesktopSessionService

    svc = DesktopSessionService.__new__(DesktopSessionService)
    svc._sessions = {sid: {"session_id": sid, "status": "closed",
                           "bot_key": "bot-1"}}
    return svc


def test_innocent_closed_session_error_neutral():
    from src.ai.desktop_control.service import SessionClosedError

    sid = "dcs_0123456789abcdef"
    with pytest.raises(SessionClosedError) as excinfo:
        _svc(sid).screen_frame(sid)
    assert sid not in str(excinfo.value)


def test_secret_shaped_session_id_refused_at_lookup_neutral():
    from src.ai.desktop_control.service import SessionNotFoundError

    sid = "dcs_" + SECRET
    with pytest.raises(SessionNotFoundError) as excinfo:
        _svc(sid).screen_frame(sid)
    assert SECRET not in str(excinfo.value)
    assert sid not in str(excinfo.value)
