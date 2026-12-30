"""dedup-check-j: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("AgentStatus") == ["src/ai/employee.py"]
    assert defs("BackupRecord") == []  # repay4-next2 src/sre truly deleted
    assert defs("CacheEntry") == ["src/performance/cache_models.py"]
    assert defs("CacheStats") == ["src/performance/cache_models.py"]
    assert defs("CaseStatus") == []
    assert defs("ComplianceReport") == ["src/compliance/registry.py"]
    assert defs("PipelineStatus") == ["src/pipelines/base.py"]
    assert defs("TransportError") == ["src/sync/transport.py"]
    assert defs("ValidationReport") == ["src/pipelines/validation.py"]
def test_domain_names_exist():
    assert defs("CliAgentStatus") == ["src/cli/agent_commands.py"]
    assert defs("CliBackupRecord") == ["src/cli/backup_commands.py"]
    assert defs("PromptCacheEntry") == ["src/model_gateway/prompt_cache.py"]
    assert defs("PromptCacheStats") == ["src/model_gateway/prompt_cache.py"]
    assert defs("JiraCaseStatus") == ["src/integrations/jira_adapter.py"]
    assert defs("SalesforceCaseStatus") == ["src/integrations/salesforce_adapter.py"]
    assert defs("AuditTrailComplianceReport") == ["src/security/audit_trail.py"]
    assert defs("GitlabPipelineStatus") == ["src/integrations/gitlab_adapter.py"]
    assert defs("OAuthTransportError") == ["src/model_hub/oauth.py"]
    assert defs("HostCommandValidationReport") == ["src/ai/host_command/validate.py"]
