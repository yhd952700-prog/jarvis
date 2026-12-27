"""token-check-d guards: local-proof token lifecycle + SecureRandom size."""
import math

import pytest

from src.gateway import local_proof as lp
from src.security.encryption import SecureRandom as SR


@pytest.fixture(autouse=True)
def _clean():
    lp.reset_token_store()
    yield
    lp.reset_token_store()


def test_garbage_raw_never_crashes_and_never_validates():
    tok = lp.issue_token(scope=lp.SCOPE_HANDOFF)
    for raw in (['x'], {'a': 1}, b'x', None, 123, '', '   ', 'a b', 'x' * 600):
        assert lp.validate_token(raw) is False
        assert lp.claim_token(raw) is False
        assert lp.redeem_token(raw) is False
        lp.release_token(raw)
        lp.consume_token(raw)
    assert lp.validate_token(tok, scope=lp.SCOPE_HANDOFF) is True


def test_issue_rejects_garbage_scope_and_bound_pid():
    for scope in (['handoff'], 'banana', '', None, 'HANDOFF', ' handoff'):
        with pytest.raises(ValueError):
            lp.issue_token(scope=scope)
    for pid in (['x'], '123', True, 0, -1, 1.5, float('nan')):
        with pytest.raises(ValueError):
            lp.issue_token(bound_pid=pid)
    assert lp.validate_token(lp.issue_token(scope=lp.SCOPE_RESET),
                             scope=lp.SCOPE_RESET) is True
    # unknown requested scope never matches, even an any-scope token
    any_tok = lp.issue_token()
    assert lp.validate_token(any_tok, scope='banana') is False
    assert lp.validate_token(any_tok, scope=['any']) is False


def test_tampered_entry_fails_closed():
    tok = lp.issue_token()
    entry = next(iter(lp._tokens.values()))
    entry.expires_at = float('nan')
    assert lp.validate_token(tok) is False
    tok = lp.issue_token()
    entry = next(iter(lp._tokens.values()))
    entry.expires_at = '9999999999'
    assert lp.validate_token(tok) is False
    tok = lp.issue_token()
    entry = next(iter(lp._tokens.values()))
    entry.bound_pid = ['x']
    assert lp.validate_token(tok) is False
    tok = lp.issue_token()
    entry = next(iter(lp._tokens.values()))
    entry.scope = 'banana'
    assert lp.validate_token(tok, scope='banana') is False


def test_token_store_bounded():
    for _ in range(600):
        lp.issue_token()
    assert len(lp._tokens) <= 512


def test_request_token_only_text():
    class H:
        headers = {'x-proof': ['a', 'b']}
    assert lp.request_token(H(), 'x-proof') == ''
    class H2:
        headers = {'x-proof': '  abc  '}
    assert lp.request_token(H2(), 'x-proof') == 'abc'
    class H3:
        headers = {'x-proof': 'x' * 600}
    assert lp.request_token(H3(), 'x-proof') == ''


def test_secure_random_token_size_judged():
    for n in (0, 1, 15, True, '32', 1.5, float('nan'), -1, 10 ** 9):
        with pytest.raises(ValueError):
            SR.token_hex(n)
        with pytest.raises(ValueError):
            SR.token_urlsafe(n)
    assert len(SR.token_hex(16)) == 32
    assert len(SR.token_urlsafe(32)) >= 40
    assert not math.isnan(0)
