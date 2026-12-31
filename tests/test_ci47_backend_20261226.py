"""ci47-backend guards (CI 52541756497).

Root cause: 0 FAILED, collection cascade.  ci46's spaced
joined-label secret judgement (``session token <v>`` /
``auth token <v>``) accepted any >=4-char word as the value,
so the status phrase ``auth token expired`` judged secret;
the separator-folded copy then made the AUTH_TOKEN_EXPIRED /
AUTH_TOKEN_INVALID error-code definitions invalid at import
(``ValueError: invalid error definition``), cascading every
test shard, Guardrails C-1 (src.errors import) and the
console gateway start.  Renaming the codes is not an option:
AUTH_TOKEN_INVALID is the public 401 contract code.  The
spaced joined label now requires a credential-shaped value
(digit / long / internal mixed case, the compliance/profile
digit-or-long gate); the explicit underscore/hyphen label
spelling keeps the len>=4 gate, so no labelled-secret shape
that refused before keeps now except plain prose tails.
CONFIG_MISSING's template wording (``key: '{key}'`` label
shape) silently fell back to the default message; wording
changed, validator not weakened.

The error-code source guard that parsed
DEFAULT_ERROR_DEFINITIONS was removed with its subject:
selfbuilt-swap shard1 deleted the dead src/errors face
(zero refs), leaving that test reading a missing file.
The spaced-label judgement guard below remains.
"""
from src.common.session_value import secret_shaped_text


def test_spaced_token_label_prose_keeps_credential_refuses():
    for keep in ("auth token expired", "auth token invalid",
                 "session token expired", "auth token count",
                 "session token count is 3",
                 "magic link expired", "reset code expired"):
        assert not secret_shaped_text(keep), keep
    for bad in ("auth_token abcdefghij",
                "auth-token expired",
                "session_token abcdefghij",
                "auth token abcdefghij1234",
                "session token abcdefghij1234",
                "auth token abcdefghijkl",
                "auth token AbCdEfGhIj",
                "magic link abc123xyz"):
        assert secret_shaped_text(bad), bad
