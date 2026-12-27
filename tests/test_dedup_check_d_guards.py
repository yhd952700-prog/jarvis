"""dedup-check-d: same-name twins renamed to domain names (sole authority per name)."""
import ast, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def classes(rel):
    t = ast.parse((ROOT/rel).read_text())
    return {n.name for n in t.body if isinstance(n, ast.ClassDef)}
def test_cli_twins_renamed():
    assert "BackupManager" not in classes("src/cli/backup_commands.py")
    assert "BackupCommandManager" in classes("src/cli/backup_commands.py")
    assert "MemoryManager" not in classes("src/cli/memory_commands.py")
    assert "MemoryCommandManager" in classes("src/cli/memory_commands.py")
def test_gateway_secret_store_renamed():
    assert "SecretStore" not in classes("src/gateway/auth.py")
    assert "CredentialFileStore" in classes("src/gateway/auth.py")
    assert "SecretStore" in classes("src/security/secret_store.py")
def test_network_mcp_adapter_renamed():
    assert "MCPAdapter" not in classes("src/ai/network_gateway.py")
    assert "LocalMCPDeliveryAdapter" in classes("src/ai/network_gateway.py")
def test_orm_session_manager_renamed():
    assert "SessionManager" not in classes("src/integrations/orm_models.py")
    assert "OrmSessionManager" in classes("src/integrations/orm_models.py")
def test_mlops_registry_renamed():
    assert "ModelRegistry" not in classes("src/mlops/model_registry.py")
    assert "FeedbackModelRegistry" in classes("src/mlops/model_registry.py")
