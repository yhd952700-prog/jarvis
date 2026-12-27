"""dedup-check-h: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("RetentionPolicy") == ["src/kernels/retention/policy.py"]
    assert defs("KnowledgeSecurityPolicy") == ["src/knowledge/security.py"]
    assert defs("ProviderType") == ["src/ai/providers.py"]
    assert defs("ProviderCapabilities") == ["src/ai/providers.py"]
    assert defs("PluginStatus") == ["src/kernels/plugin/__init__.py"]
    assert defs("ModelStatus") == ["src/models/registry.py"]
    assert defs("HealthStatus") == ["src/health/health_check.py"]
    assert defs("CheckType") == ["src/health/health_check.py"]
    assert defs("BackupType") == ["src/backup/backup_manager.py"]
    assert defs("BackupStatus") == ["src/backup/backup_manager.py"]
    assert defs("BackupSource") == ["src/backup/backup_manager.py"]
def test_domain_names_exist():
    assert defs("BackupRetentionPolicy") == ["src/backup/backup_manager.py"]
    assert defs("KnowledgePiiPolicy") == ["src/knowledge/pii.py"]
    assert defs("GatewayProviderType") == ["src/model_gateway/provider_adapter.py"]
    assert defs("GatewayProviderCapabilities") == ["src/model_gateway/provider_adapter.py"]
    assert defs("PluginBaseStatus") == ["src/plugins/base.py"]
    assert defs("GatewayModelStatus") == ["src/model_gateway/model_registry_extended.py"]
    assert defs("CliHealthStatus") == ["src/cli/health_commands.py"]
    assert defs("CliCheckType") == ["src/cli/health_commands.py"]
    assert defs("CliBackupType") == ["src/cli/backup_commands.py"]
    assert defs("CliBackupStatus") == ["src/cli/backup_commands.py"]
    assert defs("CliBackupSource") == ["src/cli/backup_commands.py"]
