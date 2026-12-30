"""dedup-check-f: full-repo same-name rescan, authority names each one canonical."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("BackupManager") == ["src/backup/backup_manager.py"]
    assert defs("CircuitBreaker") == ["src/resilience/circuit_breaker.py"]
    assert defs("CircuitBreakerConfig") == ["src/resilience/circuit_breaker.py"]
    assert defs("CircuitBreakerState") == []
    assert defs("DiskCache") == ["src/performance/cache.py"]
    assert defs("Evaluator") == ["src/kernels/evaluation/__init__.py"]
    assert defs("OpenAIProvider") == ["src/ai/providers.py"]
    assert defs("Verifier") == ["src/kernels/execution/__init__.py"]
def test_domain_names_exist():
    assert defs("DisasterBackupManager") == []  # repay4-next2 src/sre truly deleted
    assert defs("ModelCircuitBreaker") == ["src/model_gateway/router.py"]
    assert defs("ModelCircuitBreakerState") == ["src/model_gateway/router.py"]
    assert defs("EndpointCircuitBreakerConfig") == ["src/model_gateway/load_balancer.py"]
    assert defs("EndpointCircuitBreakerState") == ["src/model_gateway/load_balancer.py"]
    assert defs("PromptDiskCache") == ["src/model_gateway/prompt_cache.py"]
    assert defs("MlopsEvaluator") == ["src/mlops/evaluator.py"]
    assert defs("OpenAIStubProvider") == ["src/providers/openai.py"]
    assert defs("EvidenceBundleVerifier") == ["src/security/evidence/interfaces.py"]
