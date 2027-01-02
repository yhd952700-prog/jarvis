"""Guard: PATH-probe tool status dicts have one authority
(ci-guard-value-cluster29).

Five preset faces (biome/ty/ollama pinned, comfyui/llama.cpp
unpinned) each copied the shutil.which presence probe plus the
same status dict with only provider/licence/binaries/runs-key/
note differing; they must delegate to the ``policy_value``
``path_tool_status`` authority only and never re-copy the dict
or the probe.  vllm stays out: its installed flag is metadata
OR PATH, a different judgement.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMON = ROOT / "src" / "common"

# face module -> (provider, binaries, runs_key, pinned or None)
FACES = {
    "biome_status": ("biome", ("biome",), "runs_biome", "2.6.12"),
    "ty_status": ("ty", ("ty",), "runs_ty", "1.5.0"),
    "ollama_status": ("ollama", ("ollama",), "runs_ollama",
                      "0.40.26"),
    "comfyui_status": ("ComfyUI", ("comfyui", "comfy"),
                       "runs_comfyui", None),
    "llama_cpp_status": ("llama.cpp",
                         ("llama-cli", "llama-server"),
                         "runs_llama_cpp", "b13895"),
}


def _tree(name):
    return ast.parse((COMMON / f"{name}.py").read_text(
        encoding="utf-8"))


def test_faces_delegate_only():
    for name, (provider, binaries, runs_key, pinned) in \
            FACES.items():
        tree = _tree(name)
        calls = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name)
                 and n.func.id == "path_tool_status"]
        assert len(calls) == 1, name
        call = calls[0]
        assert call.args[0].value == provider, name
        assert tuple(e.value for e in call.args[2].elts) == \
            binaries, name
        assert call.args[3].value == runs_key, name
        keywords = {k.arg: k.value.value for k in call.keywords}
        if pinned is None:
            assert keywords == {}, name
        else:
            assert keywords == {"pinned_version": pinned}, name
        # no re-copied dict/probe body in code
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                assert node.attr != "which", name
            assert not isinstance(node, ast.Dict), name


def test_authority_shape():
    import shutil
    import sys
    sys.path.insert(0, str(ROOT))
    from src.common.policy_value import path_tool_status

    pinned = path_tool_status("biome", "MIT", ("biome",),
                              "runs_biome", "n",
                              pinned_version="2.6.12")
    assert list(pinned) == ["provider", "licence",
                            "pinned_version", "installed",
                            "bundled", "runs_biome",
                            "approval_required", "note"]
    assert pinned["installed"] is (
        shutil.which("biome") is not None)
    assert pinned["bundled"] is False
    assert pinned["runs_biome"] is False
    assert pinned["approval_required"] is True

    unpinned = path_tool_status("ComfyUI", "GPL-3.0",
                                ("comfyui", "comfy"),
                                "runs_comfyui", "n")
    assert "pinned_version" not in unpinned
    assert list(unpinned) == ["provider", "licence",
                              "installed", "bundled",
                              "runs_comfyui",
                              "approval_required", "note"]
    assert unpinned["installed"] is (
        shutil.which("comfyui") is not None
        or shutil.which("comfy") is not None)
