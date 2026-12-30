import sys; sys.path.insert(0, "/tmp/voice3")
def test_e2b_single_exit_status_no_key_echo(monkeypatch):
    monkeypatch.setenv("E2B_API_KEY", "secret-should-not-echo")
    from src.common.e2b_sandbox import sandbox_status
    s = sandbox_status()
    assert s["provider"] == "e2b" and s["configured"] is True
    assert "secret" not in str(s) and s["executes"] is False
def test_catalog_entry():
    src = open("/tmp/voice3/src/gateway/text_tools_api.py").read()
    assert '"sandbox-check"' in src and "_run_sandbox_check" in src
