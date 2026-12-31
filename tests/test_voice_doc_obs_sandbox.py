from pathlib import Path


def test_e2b_single_exit_status_no_key_echo(monkeypatch):
    monkeypatch.setenv("E2B_API_KEY", "secret-should-not-echo")
    from src.common.e2b_sandbox import sandbox_status
    s = sandbox_status()
    assert s["provider"] == "e2b" and s["configured"] is True
    assert "secret" not in str(s) and s["executes"] is False


def test_catalog_entry():
    # other-b36: was a hardcoded scratch path,
    # absent in CI; read the shipped module repo-relative.
    src = (Path(__file__).resolve().parents[1]
           / "src/gateway/text_tools_api.py").read_text(
               encoding="utf-8")
    assert '"sandbox-check"' in src and "_run_sandbox_check" in src
