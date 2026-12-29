"""gitlab-check: GitLab residual shapes after adapter-check-d.

Probe-proven at baseline 91ebc1276: device/double-dot/edge project
paths, malformed branch components, encoded-traversal/ADS file
paths, shadow-duplicate labels, shadow-digit ids reading as a real
connect identity, shadow/synonym credential keys and shadow URL
keys riding extra, credential query params riding read URLs, bad
ssh ports/hosts/traversal, deep JSON crashing with RecursionError,
giant RateLimit headers crashing int(), clearing labels/assignees
impossible, shadow states never reading merged, garbage
default_branch/sha riding parse faces, tampered invisible-char
tokens still sent.
"""
from __future__ import annotations

import pytest

from src.common.gitlab_value import (
    gitlab_branch_or_raise, gitlab_extra_clean,
    gitlab_file_path_or_raise, gitlab_id_value,
    gitlab_labels_or_raise, gitlab_path_or_raise,
    gitlab_ssh_url_value, gitlab_strict_json, gitlab_url_value,
    gitlab_usernames_value, gitlab_variables_or_raise,
)
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.gitlab_adapter import GitlabAdapter


class _Gate:
    def require(self, *args, **kwargs):
        return True


def _adapter(resp=None):
    cfg = IntegrationConfig(
        name="gl", base_url="https://gitlab.com/api/v4/",
        access_token="glpat-testtoken123456")
    adapter = GitlabAdapter(cfg)
    adapter._approval_gate = _Gate()
    calls = []

    def fake(method, path, params=None, json_body=None):
        calls.append((method, path, params, json_body))
        return resp if resp is not None else {"iid": 1, "title": "t"}

    adapter._api_call = fake
    return adapter, calls


def test_path_branch_file_identities():
    for bad in ("group/con", "group/con.txt", "group/a..b",
                "group/alice-", "group/proj.git", "group/com1",
                "group/nul.txt"):
        with pytest.raises(ValueError):
            gitlab_path_or_raise(bad)
    assert gitlab_path_or_raise("group/a_b-c.d") == "group%2Fa_b-c.d"
    assert gitlab_path_or_raise(123) == "123"
    for bad in ("feature//x", "feature/./x", "feature/.x",
                "feature/x.lock/y", "feature/x./y", "%2e%2e",
                "feature/%2e%2e", "a／b", "HEAD", "feature/-x"):
        with pytest.raises(ValueError):
            gitlab_branch_or_raise(bad)
    assert gitlab_branch_or_raise("release/1.2") == "release/1.2"
    assert gitlab_branch_or_raise("feature/x-1_y") == "feature/x-1_y"
    for bad in ("%2e%2e/evil", "a/%2fetc", "a/b:c", "a/CON.txt",
                "a/file.", "a/ file.txt", "&#46;&#46;/evil",
                "a/%2e%2e/b", "a//b", "a/./b"):
        with pytest.raises(ValueError):
            gitlab_file_path_or_raise(bad)
    assert gitlab_file_path_or_raise("src/main.py") == "src%2Fmain.py"
    assert gitlab_file_path_or_raise(".hidden/file") == \
        ".hidden%2Ffile"
    assert gitlab_file_path_or_raise("a/my file.txt") == \
        "a%2Fmy%20file.txt"


def test_shadow_duplicates_and_ids():
    assert gitlab_labels_or_raise(["bug", "ｂｕｇ", "bug"]) == "bug"
    assert gitlab_usernames_value(
        [{"username": "alice"}, {"username": "ａｌｉｃｅ"},
         "alice"]) == ["alice"]
    for bad in ("１２３", "00123", " 123 ", "١٢٣", "+123"):
        assert gitlab_id_value(bad) == 0
    assert gitlab_id_value("123") == 123
    assert gitlab_id_value(123) == 123
    adapter, _ = _adapter({"id": "１２３", "username": "alice"})
    with pytest.raises(Exception):
        adapter.connect()
    assert adapter._status.value != "connected"
    with pytest.raises(ValueError):
        gitlab_variables_or_raise({"FOO": "a\u200bb"})
    assert gitlab_variables_or_raise({"FOO": "bar"})[0]["value"] == "bar"


def test_extra_url_ssh_read_faces():
    extra = gitlab_extra_clean({
        "ｔｏｋｅｎ": "x", "client_secret": "x",
        "refresh_token": "x", "csrf_token": "x", "cookie": "x",
        "jwt": "x", "x-api-key": "x", "auth": "x",
        "credentials": "x", "tokens": "x", "password2": "x",
        "a": 1, "ａ": 2, "neg": -0.0,
        "webUrl": "https://user:pass@evil.example/x",
        "nested": {"ｐｒｉｖａｔｅ＿ｔｏｋｅｎ": "y", "keep": "v"},
        "author": "alice",
    })
    for key in ("ｔｏｋｅｎ", "client_secret", "refresh_token",
                "csrf_token", "cookie", "jwt", "x-api-key", "auth",
                "credentials", "tokens", "password2", "ａ"):
        assert key not in extra
    assert extra["a"] == 1 and extra["author"] == "alice"
    assert extra["webUrl"] == ""
    assert extra["nested"] == {"keep": "v"}
    assert str(extra["neg"]) == "0.0"
    assert gitlab_url_value(
        "https://gitlab.example.com/x?private_token=abc123") == ""
    assert gitlab_url_value(
        "https://gitlab.example.com/x?access_token=abc") == ""
    assert gitlab_url_value(
        "https://gitlab.example.com%2e.evil.example/x") == ""
    assert gitlab_url_value(
        "https://gitlab.example.com/x?page=2") == \
        "https://gitlab.example.com/x?page=2"
    for bad in ("git@gitlab.example.com:99999/g/p.git",
                "git@-evil.example:g/p.git",
                "git@evil..example:g/p.git",
                "git@gitlab.example.com:g/../p.git"):
        assert gitlab_ssh_url_value(bad) == ""
    assert gitlab_ssh_url_value(
        "git@gitlab.example.com:g/p.git") == \
        "git@gitlab.example.com:g/p.git"


def test_transport_and_clear_and_parse():
    with pytest.raises(ValueError):
        gitlab_strict_json(("[" * 10000 + "]" * 10000).encode())
    with pytest.raises(ValueError):
        gitlab_strict_json('{"a":1,"ａ":2}'.encode())
    assert gitlab_strict_json(b'{"a":1}') == {"a": 1}
    assert GitlabAdapter._rate_header(
        {"RateLimit-Remaining": "9" * 5000},
        "RateLimit-Remaining") is None
    assert GitlabAdapter._rate_header(
        {"RateLimit-Remaining": "１２３"},
        "RateLimit-Remaining") is None
    assert GitlabAdapter._rate_header(
        {"RateLimit-Remaining": "42"}, "RateLimit-Remaining") == 42
    adapter, calls = _adapter()
    adapter.update_issue("g/p", 1, labels=[])
    assert calls[-1][3] == {"labels": ""}
    adapter.update_issue("g/p", 1, assignee_ids=[])
    assert calls[-1][3] == {"assignee_ids": []}
    mr = adapter._parse_mr(
        {"iid": 1, "title": "t", "sha": "not-a-sha;rm",
         "state": "ｍｅｒｇｅｄ"}, "g/p")
    assert mr.state == "merged" and mr.merged is True and mr.sha == ""
    project = adapter._parse_project(
        {"id": 1, "name": "p", "default_branch": "../evil;rm"})
    assert project.default_branch == ""
    project = adapter._parse_project(
        {"id": 1, "name": "p", "default_branch": "release/1.2"})
    assert project.default_branch == "release/1.2"
    for tampered in ("tok\u200ben123", "tok\x7fen123",
                     "tok\u202eben123"):
        adapter.config.access_token = tampered
        with pytest.raises(Exception):
            adapter._judged_token()
