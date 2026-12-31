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
    assert defs("CacheEntry") == []  # repay4-next27 src.performance truly deleted
    assert defs("CacheStats") == []
    assert defs("CaseStatus") == []
    assert defs("ComplianceReport") == []  # src.compliance truly deleted
    assert defs("PipelineStatus") == []  # src.pipelines truly deleted
    assert defs("TransportError") == ["src/sync/transport.py"]
    assert defs("ValidationReport") == []
def test_domain_names_exist():
    assert defs("CliAgentStatus") == ["src/cli/agent_commands.py"]
    assert defs("CliBackupRecord") == ["src/cli/backup_commands.py"]
    assert defs("PromptCacheEntry") == []  # prompt_cache truly deleted
    assert defs("PromptCacheStats") == []
    assert defs("JiraCaseStatus") == ["src/integrations/jira_adapter.py"]
    assert defs("SalesforceCaseStatus") == ["src/integrations/salesforce_adapter.py"]
    assert defs("AuditTrailComplianceReport") == ["src/security/audit_trail.py"]
    assert defs("GitlabPipelineStatus") == ["src/integrations/gitlab_adapter.py"]
    assert defs("OAuthTransportError") == ["src/model_hub/oauth.py"]
    assert defs("HostCommandValidationReport") == ["src/ai/host_command/validate.py"]
