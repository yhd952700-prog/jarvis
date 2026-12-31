"""Guard: preset/opponent/CLI status dicts have one authority
each (ci-guard-value-cluster28).

Ten whole-machine opponent faces, six pinned CLI faces and
five dev preset faces each copied the same status dict (plus
PATH probe) with only names/pins/notes differing; they must
delegate to the ``policy_value`` authorities only and never
re-copy the dict or the probe.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

# face module -> (authority, provider)
FACES = {
    "deepseek_harness_status": ("opponent_status",
                                "deepseek-harness"),
    "goose_status": ("opponent_status", "goose"),
    "opencode_status": ("opponent_status", "opencode"),
    "openmausbot_status": ("opponent_status", "openmausbot"),
    "orca_status": ("opponent_status", "orca"),
    "paperclip_status": ("opponent_status", "paperclip"),
    "rakazo_status": ("opponent_status", "rakazo"),
    "t3code_status": ("opponent_status", "t3code"),
    "hermes_status": ("opponent_status", "hermes-agent"),
    "openclaw_status": ("opponent_status", "openclaw"),
    "deno_status": ("cli_tool_status", "deno"),
    "esbuild_status": ("cli_tool_status", "esbuild"),
    "oxc_status": ("cli_tool_status", "oxc"),
    "rolldown_status": ("cli_tool_status", "rolldown"),
    "ruff_status": ("cli_tool_status", "ruff"),
    "uv_status": ("cli_tool_status", "uv"),
    "crawl4ai_status": ("preset_status", "crawl4ai"),
    "funasr_status": ("preset_status", "funasr"),
    "lightrag_status": ("preset_status", "lightrag"),
    "litellm_status": ("preset_status", "litellm"),
    "paddleocr_status": ("preset_status", "paddleocr"),
}


def _tree(name):
    return ast.parse((COMMON / f"{name}.py").read_text(
        encoding="utf-8"))


def test_faces_delegate_only():
    for name, (authority, provider) in FACES.items():
        tree = _tree(name)
        calls = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)
                 and n.func.id == authority]
        assert len(calls) == 1, name
        assert calls[0].args[0].value == provider, name
        # no re-copied dict/probe body in code
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert node.attr != "which", name
            if isinstance(node, ast.Import):
                assert all(a.name != "shutil"
                           for a in node.names), name
        fn = [n for n in tree.body
              if isinstance(n, ast.FunctionDef)
              and n.name.endswith("_status")][0]
        assert not any(isinstance(n, ast.Dict)
                       for n in ast.walk(fn)), name


def test_authority_behavior():
    from src.common.policy_value import (
        cli_tool_status, opponent_status, preset_status)

    opp = opponent_status("x", "MIT", "jarvis-no-such-bin-xyz",
                          "note")
    assert list(opp) == ["provider", "licence", "installed",
                         "installed_version", "bundled",
                         "runs_agent", "second_authority",
                         "approval_required", "note"]
    assert opp["installed"] is False
    assert opp["installed_version"] is None
    assert opp["bundled"] is False
    assert opp["runs_agent"] is False
    assert opp["second_authority"] is False
    assert opp["approval_required"] is True
    gw = opponent_status("x", "MIT", "python3", "n",
                         runs_key="runs_gateway")
    assert gw["installed"] is True
    assert gw["runs_gateway"] is False
    assert "runs_agent" not in gw

    cli = cli_tool_status("x", "MIT", "1.0",
                          "jarvis-no-such-bin-xyz", "note")
    assert list(cli) == ["provider", "licence",
                         "pinned_version", "cli_present",
                         "bundled", "runs_code",
                         "approval_required", "note"]
    assert cli["cli_present"] is False
    assert cli["runs_code"] is False

    pre = preset_status("x", "1.0", "MIT", None,
                        ("pip", "install", "x==1.0"),
                        "runs_crawl", "note")
    assert list(pre) == ["provider", "pinned_version",
                         "licence", "installed",
                         "installed_version", "preset_args",
                         "bundled", "runs_crawl", "note"]
    assert pre["installed"] is False
    assert pre["preset_args"] == ["pip", "install", "x==1.0"]
    pre2 = preset_status("x", "1.0", "MIT", "1.0", (),
                         "routes_models", "note")
    assert pre2["installed"] is True
    assert pre2["routes_models"] is False
