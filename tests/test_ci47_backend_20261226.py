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

This guard parses the error-code source with ``ast`` and
judges every DEFAULT_ERROR_DEFINITIONS entry field by field
through definition_value/registry_value alone, naming code
and field, so it runs (and pinpoints) even when
src.errors cannot import -- the ci46 egress-guard pattern.
"""
import ast
from pathlib import Path

from src.common.definition_value import (
    definition_code_or_none, definition_optional_text,
    definition_text)
from src.common.registry_value import flag_or_none, http_status_or_none
from src.common.session_value import secret_shaped_text

_REPO = Path(__file__).resolve().parent.parent
_SRC = _REPO / "src" / "errors" / "error_codes.py"


def _definitions():
    tree = ast.parse(_SRC.read_text(encoding="utf-8"))
    enums = {}
    entries = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name in (
                "ErrorCategory", "ErrorSeverity"):
            enums[node.name] = {
                stmt.targets[0].id for stmt in node.body
                if isinstance(stmt, ast.Assign)
                and isinstance(stmt.targets[0], ast.Name)}
        if isinstance(node, ast.Assign) and getattr(
                node.targets[0], "id", "") == \
                "DEFAULT_ERROR_DEFINITIONS":
            entries = node.value.elts
    return enums, entries


def test_every_default_error_definition_judges_clean():
    enums, entries = _definitions()
    assert len(entries) >= 27
    codes = []
    bad = []
    for elt in entries:
        kwargs = {kw.arg: kw.value for kw in elt.keywords}
        code = ast.literal_eval(kwargs["code"])
        codes.append(code)
        if definition_code_or_none(code) != code:
            bad.append(f"{code}: code")
        for field, enum_name in (("category", "ErrorCategory"),
                                 ("severity", "ErrorSeverity")):
            member = kwargs[field].attr
            if member not in enums[enum_name]:
                bad.append(f"{code}: {field}={member}")
        template = ast.literal_eval(kwargs["message_template"])
        if definition_text(template, "An error occurred") != template:
            bad.append(f"{code}: message_template")
        description = ast.literal_eval(kwargs["description"])
        if definition_optional_text(description) != description:
            bad.append(f"{code}: description")
        status = ast.literal_eval(kwargs["http_status"])
        if http_status_or_none(status) != status:
            bad.append(f"{code}: http_status")
        retryable = ast.literal_eval(kwargs["retryable"])
        if flag_or_none(retryable) != retryable:
            bad.append(f"{code}: retryable")
    assert len(codes) == len(set(codes)), "duplicate error code"
    assert "AUTH_TOKEN_EXPIRED" in codes
    assert "AUTH_TOKEN_INVALID" in codes
    assert bad == [], bad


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
