"""Beauty6 b19: connect-model item-by-item vs backend.

Backend KNOWN_ADAPTER_TYPES has deepseek/nvidia the API-Key wizard
could not select; SUBSCRIPTION_PRESETS has 8 entries but the page
hardcoded 3 (Grok/Copilot/Qwen/Kimi/GLM invisible); provider PATCH
(name/base/protocol/key), manual model add, model enable/delete,
binding fallback_policy, auto-pick context and catalog key-status
had backend routes with no frontend entry.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
SERVICE = (ROOT / "src/model_hub/service.py").read_text(encoding="utf-8")
OAUTH = (ROOT / "src/model_hub/oauth.py").read_text(encoding="utf-8")
API = (ROOT / "src/gateway/model_hub_api.py").read_text(encoding="utf-8")


def _known_adapter_types():
    tree = ast.parse(SERVICE)
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "KNOWN_ADAPTER_TYPES":
            return [e.value for e in node.value.elts]
    raise AssertionError("KNOWN_ADAPTER_TYPES not found")


def test_b19_provider_types_cover_backend():
    known = _known_adapter_types()
    # local_weights is registered via the local-weights panel, not the
    # API-Key wizard; every other backend type must be selectable.
    for t in known:
        if t == "local_weights":
            continue
        assert f'"{t}"' in INDEX or f'["{t}"' in INDEX, t
    assert '["deepseek","DeepSeek"]' in INDEX
    assert '["nvidia","NVIDIA"]' in INDEX


def test_b19_subs_full_backend_list():
    for name in ("ChatGPT", "Claude", "Gemini", "Grok", "Copilot",
                 "Qwen", "Kimi", "GLM"):
        assert name in OAUTH, name
        assert name in INDEX, name
    # Live list comes from backend presets, with the honest note shown.
    assert "__mhPresets" in INDEX and "note" in ISLAND


def test_b19_provider_edit_and_model_manage():
    assert "onEditProvider" in ISLAND and "onEditProvider" in INDEX
    assert "编辑供应商" in ISLAND
    assert "onAddModel" in ISLAND and "手动添加模型" in ISLAND
    assert "onToggleModel" in ISLAND and "onRemoveModel" in ISLAND
    assert "/models/" in INDEX  # PATCH/DELETE model_pk adapter
    assert "patchModel" in INDEX and "deleteModel" in INDEX


def test_b19_binding_policy_context_keystatus():
    assert "fallback_policy" in API
    assert "fallbackPolicy" in ISLAND and "fallback_policy" in INDEX
    assert "备用触发" in ISLAND
    assert "autoContext" in ISLAND
    assert "key-status" in INDEX and "catalogKeyStatus" in ISLAND
