"""Cold-start knife 5 guards (2026-12-29 line3).

Importing gateway health (startup path) used to drag the whole
src.security package root family (encryption/authentication/
input_sanitizer/rate_limit/api_keys/jwt_handler/vault_crypto,
cumulative ~2.1s importtime at load ~7-9) because health imports
three getters from the root and the root eagerly imported every
submodule. Root names must resolve lazily (PEP 562, same pattern
as automation/dual_engine), TokenType stays the JWT one, and the
getters health needs must still really resolve.
"""
import subprocess
import sys


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=180)


def test_health_import_does_not_drag_security_family():
    proc = _run(
        "import sys\n"
        "import src.gateway.health\n"
        "for heavy in ('src.security.authentication',\n"
        "              'src.security.input_sanitizer',\n"
        "              'src.security.rate_limit',\n"
        "              'src.security.vault_crypto'):\n"
        "    assert heavy not in sys.modules, heavy\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_security_root_names_still_resolve_lazily():
    proc = _run(
        "import sys\n"
        "import src.security as sec\n"
        "assert 'src.security.authentication' not in sys.modules\n"
        "assert 'SessionManager' in dir(sec)\n"
        "assert sec.get_jwt_handler is not None\n"
        "assert sec.get_api_key_manager is not None\n"
        "assert sec.get_encryption_manager is not None\n"
        "from src.security.jwt_handler import TokenType as JwtTokenType\n"
        "assert sec.TokenType is JwtTokenType\n"
        "assert sec.SessionManager is not None\n"
        "assert 'src.security.authentication' in sys.modules\n"
        "try:\n"
        "    sec.NoSuchName\n"
        "    raise AssertionError('must raise AttributeError')\n"
        "except AttributeError:\n"
        "    pass\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_security_submodule_attribute_still_resolves():
    proc = _run(
        "import src.security as sec\n"
        "assert sec.encryption is not None\n"
        "assert sec.encryption.AesGcmCipher is sec.AesGcmCipher\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]
