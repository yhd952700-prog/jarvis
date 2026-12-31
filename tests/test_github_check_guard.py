"""github-check guards: adapter shapes fail-closed."""
import pytest
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.github_adapter import GitHubAdapter

def make(base="https://api.github.com/"):
    a=GitHubAdapter(IntegrationConfig(name="g",base_url=base,auth_type=AuthType.BEARER_TOKEN,access_token="tok"))
    a._approval_gate=type("G",(),{"require":lambda s,*x,**k: True})()
    return a

def test_http_base_refused_token_not_plaintext():
    with pytest.raises(ValueError):
        make("http://evil.example.com/")
    with pytest.raises(ValueError):
        make("https://user:pass@api.github.com/")

def test_parse_garbage_no_crash_no_secret_no_false_flag():
    a=make()
    r=a._parse_repo({"name":{"x":"SECRET"},"private":"false","fork":"false","owner":{"login":["SECRET"]},"stargazers_count":"999","api_key":"SECRET"})
    assert r.name=="" and r.is_private is False and r.is_fork is False and r.owner=="" and r.stargazers_count==0
    assert r.extra.get("api_key") != "SECRET"
    i=a._parse_issue({"labels":"bug","assignees":[{"login":"x"}],"user":"bob","number":"1"}, "o/r")
    assert i.labels==[] and i.assignees==["x"] and i.user_login=="" and i.number==0
    p=a._parse_pr({"labels":[{"name":"x"}],"base":"main","merged":"false","mergeable":"false"}, "o/r")
    assert p.base_branch=="" and p.merged is False and p.mergeable is None

def test_write_payload_flags_and_lists_judged():
    a=make(); calls=[]
    a._api_call=lambda m,p,params=None,json_body=None: calls.append(json_body) or {"name":"r","full_name":"o/r","number":1,"title":"t"}
    with pytest.raises(ValueError): a.create_repository("r",private="false")
    with pytest.raises(ValueError): a.create_issue("o/r","t",labels="bug")
    with pytest.raises(ValueError): a.create_issue("o/r","t",milestone="false")
    with pytest.raises(ValueError): a.create_pull_request("o/r","t","h","b",draft="false")
    with pytest.raises(ValueError): a.create_release("o/r","v1",draft="false")
    assert calls==[]

def test_list_and_search_garbage_no_crash():
    a=make(); a._api_call=lambda *x,**k: {"not":"list"}
    assert a.list_repositories()==[]
    a._api_call=lambda *x,**k: {"items":[{"number":1,"repository_url":{"x":"SECRET"}}],"total_count":"999"}
    issues,total=a.search_issues("q"); assert total==0 and issues[0].repo==""

def test_state_string_accepted_garbage_refused():
    a=make(); a._api_call=lambda *x,**k: []
    assert a.list_issues("o/r",state="open")==[]
    with pytest.raises(ValueError): a.list_issues("o/r",state="bogus")

def test_connect_garbage_login_not_connected():
    a=make(); a._api_call=lambda *x,**k: {"login":{"x":"SECRET"}}
    with pytest.raises(Exception): a.connect()
