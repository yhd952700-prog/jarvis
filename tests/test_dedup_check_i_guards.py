"""dedup-check-i: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("MemoryType") == ["src/kernels/memory/__init__.py"]
    assert defs("MemoryEntry") == ["src/kernels/memory/__init__.py"]
    assert defs("ToolStatus") == ["src/ai/tool_registry.py"]
    assert defs("ToolResult") == ["src/ai/tools/base.py"]
    assert defs("TokenType") == ["src/security/jwt_handler.py"]
    assert defs("KeyType") == ["src/security/encryption.py"]
    assert defs("ModelTier") == ["src/ai/model_router.py"]
    assert defs("APIKey") == ["src/security/api_keys.py"]
    assert defs("Plugin") == ["src/plugins/base.py"]
def test_domain_names_exist():
    assert defs("CliMemoryType") == ["src/cli/memory_commands.py"]
    assert defs("CliMemoryEntry") == ["src/cli/memory_commands.py"]
    assert defs("BaseToolStatus") == ["src/ai/tools/base.py"]
    assert defs("ReactToolResult") == ["src/ai/reasoning/react.py"]
    assert defs("AuthTokenType") == ["src/security/authentication.py"]
    assert defs("RotationKeyType") == ["src/security/rotation.py"]
    assert defs("GatewayModelTier") == ["src/model_gateway/model_registry_extended.py"]
    assert defs("OrmAPIKey") == ["src/integrations/orm_models.py"]
    assert defs("OrmPlugin") == ["src/integrations/orm_models.py"]
