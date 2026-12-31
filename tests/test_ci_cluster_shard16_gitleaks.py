"""CI cluster shard16: verify-script fixture keys must be clearly fake.

CI 52763751291 Security Scan gitleaks findings=1:
scripts/verify_p08b_chain_matrix.py:361 generic-api-key on a hard-coded
integrity-key fixture. Root fix is a clearly-fake value (the existing
.gitleaks.toml allowlist already recognises example/placeholder), not a
new allowlist entry and not a baseline fingerprint that drifts by line.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify_p08b_chain_matrix.py"
FAKE_MARKERS = ("example", "placeholder", "changeme")


def _string_assignments(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            if isinstance(node.value.value, str):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        out.append((target.id, node.value.value, node.lineno))
    return out


def test_verify_script_key_fixtures_are_clearly_fake():
    offenders = [
        (name, lineno)
        for name, value, lineno in _string_assignments(SCRIPT)
        if "key" in name.lower()
        and value
        and not any(marker in value.lower() for marker in FAKE_MARKERS)
    ]
    assert offenders == []


def test_gitleaks_allowlist_still_recognises_fake_markers():
    config = (ROOT / ".gitleaks.toml").read_text(encoding="utf-8")
    assert "example|placeholder|changeme" in config
    # No blanket path allowlist for scripts/ was added to hide this.
    assert "scripts/" not in config
