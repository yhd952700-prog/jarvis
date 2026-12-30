import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
def test_langfuse_single_exit_status_no_key_echo(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-secret-should-not-echo")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-secret-should-not-echo")
    from src.common.langfuse_status import langfuse_status
    s = langfuse_status()
    assert s["provider"] == "langfuse" and s["configured"] is True
    assert "secret" not in str(s) and s["sends_data"] is False
    assert s["ee"] is False
def test_catalog_entry():
    src = open(os.path.join(os.path.dirname(__file__), "..", "src/gateway/text_tools_api.py")).read()
    assert '"langfuse-check"' in src and "_run_langfuse_check" in src
