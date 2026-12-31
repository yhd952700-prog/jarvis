"""vault/security cluster37: encoded-token mirror guard.

_B64_LABEL only enumerated a few lowercase labels at offset 0, so
base64 of "Password: v" / "passwd: v" / JSON / offset-prefixed forms
and hex/base32 of "password: v" leaked through all three faces
(redact residual, leak_violations clean, scan_text 0). Both evasion
pipelines now decode candidate tokens and substitute the decoded text
only when it carries a credential label, so benign tokens stay
verbatim; this guard pins the mirror function and three-face
behaviour.
"""
import ast
import base64
import hashlib
import pathlib

from src.common import leak_scan, redaction

VAL = "Xk9fQ2mZ8pL4"
FORMS = [
    base64.b64encode((lab + " " + VAL).encode()).decode()
    for lab in ("Password:", "PASSWORD:", "passwd:", "pwd:", "api-key:",
                "private_key:", "authorization:", "session:", "cookie:",
                "credentials:", "secret_key:")
] + [
    base64.b64encode((" password: " + VAL).encode()).decode(),
    base64.b64encode(('{"password":"' + VAL + '"}').encode()).decode(),
    base64.urlsafe_b64encode(("password: " + VAL).encode()).decode().rstrip("="),
    ("password: " + VAL).encode().hex(),
    base64.b32encode(("password: " + VAL).encode()).decode(),
]
BENIGN = [
    "sha256 " + hashlib.sha256(b"hello world").hexdigest(),
    "word antidisestablishmentarianism ok",
    "data " + base64.b64encode(bytes(range(64))).decode(),
    "note " + base64.b64encode(
        b"the meeting moved to friday afternoon").decode(),
    "id 550e8400-e29b-41d4-a716-446655440000",
]


def _func_source(module, name):
    tree = ast.parse(pathlib.Path(module.__file__).read_text())
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.dump(node)
    raise AssertionError(name)


def test_encoded_token_mirror_identical():
    assert _func_source(redaction, "_decode_encoded_tokens") == \
        _func_source(leak_scan, "_decode_encoded_tokens")
    assert redaction._ENCODED_TOKEN.pattern == leak_scan._ENCODED_TOKEN.pattern
    assert redaction._DECODED_LABEL.pattern == leak_scan._DECODED_LABEL.pattern


def test_encoded_forms_all_three_faces():
    for form in FORMS:
        assert VAL not in redaction.redact_text(form), form
        assert redaction.leak_violations(form), form
        assert sum(leak_scan.scan_text(form).values()) > 0, form


def test_benign_tokens_verbatim():
    for text in BENIGN:
        assert redaction.redact_text(text) == text, text
        assert not redaction.leak_violations(text), text
        assert not leak_scan.scan_text(text), text
