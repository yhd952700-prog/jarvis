"""path-quote-sweep: adapter path ID interpolation quoting (url-sweep residual).

IDs interpolated raw into API paths: '/' injects extra segments,
'?' injects query, '#' truncates as fragment, space trips the
_build_url whitespace reject, '..' escapes the base path via urljoin.
"""
import ast
import pathlib

import pytest


def test_quote_segment_authority():
    from src.common.path_quote import quote_path_segments, quote_segment
    assert quote_segment("abc-123_X.y~z") == "abc-123_X.y~z"
    assert quote_segment("a/b") == "a%2Fb"
    assert quote_segment("a?b#c d") == "a%3Fb%23c%20d"
    assert quote_segment("user@example.com") == "user%40example.com"
    assert quote_segment("..") == "%2E%2E"
    assert quote_segment(".") == "%2E"
    assert quote_segment(123) == "123"
    assert quote_path_segments("owner/repo") == "owner/repo"
    assert quote_path_segments("own er/re?po") == "own%20er/re%3Fpo"
    assert quote_path_segments("../etc") == "%2E%2E/etc"


def _adapter():
    from src.integrations.base_adapter import (
        BaseIntegrationAdapter, IntegrationConfig)

    class A(BaseIntegrationAdapter):
        def connect(self):
            return True

        def disconnect(self):
            pass

        def _make_request(self, *a, **k):
            pass

        def get_status(self):
            pass
    return A(IntegrationConfig(name="t", base_url="https://api.example.com/v1/"))


def test_build_url_rejects_dot_segments():
    from src.integrations.base_adapter import IntegrationError
    ad = _adapter()
    assert ad._build_url("users/123") == "https://api.example.com/v1/users/123"
    for path in ("../admin", "users/../../admin", "./users", "users/./x",
                 "users/%2e%2e/admin", "users/%2E/admin"):
        with pytest.raises(IntegrationError):
            ad._build_url(path)


def test_github_repo_and_branch_quoted():
    from src.integrations.github_adapter import GitHubAdapter
    from src.integrations.base_adapter import IntegrationConfig
    ad = GitHubAdapter(IntegrationConfig(
        name="gh", base_url="https://api.github.com", access_token="x"))
    seen = {}

    def _cap(method, path, **kw):
        seen["path"] = path
        raise RuntimeError("captured")
    ad._api_call = _cap
    with pytest.raises(RuntimeError):
        ad.get_repository("own er/re?po#x")
    assert seen["path"] == "repos/own%20er/re%3Fpo%23x"
    seen.clear()
    with pytest.raises(RuntimeError):
        ad.get_branch("o/r", "feature/a b")
    assert seen["path"] == "repos/o/r/branches/feature%2Fa%20b"


def test_brevo_identifier_and_airtable_ids_quoted():
    from src.integrations.airtable_adapter import AirtableAdapter
    from src.integrations.base_adapter import IntegrationConfig
    from src.integrations.brevo_adapter import BrevoAdapter
    brevo = BrevoAdapter(IntegrationConfig(
        name="brevo", base_url="https://api.brevo.com/v3", api_key="x"))
    seen = {}

    def _cap2(path, **kw):
        seen["path"] = path
        raise RuntimeError("captured")
    brevo._api_call = _cap2
    with pytest.raises(RuntimeError):
        brevo.get_contact("a/b@example.com?x=1")
    assert seen["path"] == "contacts/a%2Fb%40example.com%3Fx%3D1"
    air = AirtableAdapter(IntegrationConfig(
        name="air", base_url="https://api.airtable.com/v0", access_token="x"))
    seen2 = {}

    def _cap3(path, **kw):
        seen2["path"] = path
        raise RuntimeError("captured")
    air._api_call = _cap3
    with pytest.raises(RuntimeError):
        air.list_records("app/1", "tbl 2")
    assert seen2["path"] == "app%2F1/tbl%202"


# Interpolations that are not single path segments: URL prefixes,
# already-quoted values, cache keys and auth headers.
_ALLOWED_RAW = {
    "self._encode_path(project_id_or_path)",
    "self._encode_path(group_id_or_path)",
    "encoded_path",
    "self._content_url", "self._upload_url", "base_url",
    "self.config.base_url", "base.rstrip('/')",
    # Official-host constant bases (vendor pinning authority).
    "box_upload_base()", "dbx_content_base()",
}


def test_adapter_path_interpolations_quoted():
    """AST guard: every '/'-bearing f-string interpolation in adapters
    is quote_segment/quote_path_segments or an allowed raw prefix."""
    root = pathlib.Path(__file__).resolve().parents[1]
    offenders = []
    for f in sorted((root / "src/integrations").glob("*_adapter.py")):
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, ast.JoinedStr):
                continue
            lits = "".join(v.value for v in node.values
                           if isinstance(v, ast.Constant)
                           and isinstance(v.value, str))
            if "/" not in lits or " " in lits or \
                    any(ord(c) > 127 for c in lits):
                continue  # prose f-strings, not API paths
            for fv in node.values:
                if not isinstance(fv, ast.FormattedValue):
                    continue
                src = ast.unparse(fv.value)
                if src in _ALLOWED_RAW:
                    continue
                if src.startswith(("quote_segment(", "quote_path_segments(")):
                    continue
                # gitlab_*_or_raise (common.gitlab_value) already return
                # the encoded/int judged form: path/file_path are
                # quote(safe="") output, id is a bounded int.  Wrapping
                # them in quote_segment would double-encode %2F.
                if src.startswith(("gitlab_path_or_raise(",
                                   "gitlab_id_or_raise(",
                                   "gitlab_file_path_or_raise(")):
                    continue
                offenders.append(f"{f.name}:{node.lineno}:{src}")
    assert offenders == [], offenders[:20]
