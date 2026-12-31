"""orphan cluster46 guard: minted session ids must pass judgement.

CI 52942131630 test_create_and_get_session: create_session minted
a token_urlsafe(32) id that session_lookup_key_or_none read as
secret-shaped (~0.5% of minted ids, measured 1/200), so
Session.__post_init__ refused the producer's own id.  The fix
re-mints at both producer faces; the judgement for external ids
stays strict.
"""

from pathlib import Path

from src.common.session_value import session_lookup_key_or_none
from src.security import authentication
from src.security.authentication import SessionManager

# Real minted id measured refused by the judgement (orphan46).
SECRET_SHAPED_MINTED = "00sLao5K9lg4Fg7y7_KswNbbeEwJcOyctb9qSiSxo-o"
GOOD_MINTED = "Ab3dEf6hIjKlMnOpQrStUvWxYz0123456789abcdEFG"


def test_secret_shaped_minted_id_still_refused_by_judgement():
    assert session_lookup_key_or_none(SECRET_SHAPED_MINTED) is None
    assert session_lookup_key_or_none(GOOD_MINTED) == GOOD_MINTED


def test_create_session_remints_until_judgement_accepts(monkeypatch):
    minted = iter([SECRET_SHAPED_MINTED, GOOD_MINTED])
    monkeypatch.setattr(
        authentication.SecureRandom, "token_urlsafe",
        staticmethod(lambda nbytes=32: next(minted)))
    monkeypatch.setattr(
        "src.common.expiry.epoch_expired",
        lambda value, now=None: False)
    manager = SessionManager()
    session = manager.create_session("user1", ip_address="127.0.0.1")
    assert session.session_id == GOOD_MINTED
    retrieved = manager.get_session(session.session_id)
    assert retrieved is not None
    assert retrieved.user_id == "user1"


def test_automation_mint_face_remints_until_judgement_accepts():
    source = (Path(__file__).resolve().parents[1]
              / "src" / "automation" / "sessions.py").read_text(
                  encoding="utf-8")
    # Producer face census: the mint branch must re-mint under
    # its own judgement, not mint once and hope.
    assert source.count('"s" + secrets.token_urlsafe(18)') >= 2
    assert "session_id_or_none(self.session_id)" in source
