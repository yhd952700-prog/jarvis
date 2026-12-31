"""error_types single authority: repo-root module, one class identity.

2026-12-23 defect: a stub ``src/common/error_types.py`` was added and src
imports repointed to it, but its signatures drifted from every call site
(``ProviderError`` positional provider/error_code/severity,
``ProviderEmptyResponseError(attempts=...)``) and it split class identity
from the root module that tests, Dockerfile COPY and
``stage_payload.ROOT_FILES`` all pin. The root module is the deliberate
single authority (see Dockerfile comment: moving it into src/ would create
two module identities via the .pth top-level exposure). Resident-gateway
ModuleNotFoundError means a stale payload missing the declared root file,
not a missing module in the tree.
"""
import pathlib

from error_types import ProviderEmptyResponseError, ProviderError

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_provider_error_fields():
    e = ProviderError("x", "p", "EMPTY_EMBEDDING", "high")
    assert (e.provider, e.error_code, e.severity) == ("p", "EMPTY_EMBEDDING", "high")


def test_empty_response_is_provider_error():
    e = ProviderEmptyResponseError("deepseek", detail="blank", attempts=3)
    assert isinstance(e, ProviderError) and e.error_code == "EMPTY_RESPONSE"
    assert e.attempts == 3 and e.user_message


def test_no_duplicate_error_types_definition():
    assert not (ROOT / "src" / "common" / "error_types.py").exists(), (
        "src/common/error_types.py duplicate definition splits class identity "
        "from the repo-root authority"
    )
    bad = [str(p) for p in (ROOT / "src").rglob("*.py")
           if "src.common.error_types" in p.read_text(errors="ignore")]
    assert bad == []
