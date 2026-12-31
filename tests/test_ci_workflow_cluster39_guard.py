"""workflow cluster39 guard: zizmor actually runs, setup-node cache off.

zizmor==1.33.1 was pinned in the dev extra on 2026-12-25 as the
"dev/CI audit of own GitHub Actions workflows", and three workflow
headers cite its baselines -- but nothing ever ran it: not CI, not
scripts/security_gate.py (SURFACES was secrets/bandit/pip-audit), not
any script. The 2026-12-30 Node 24 root fix then added setup-node to
ci-cd.yml x2 and release-readiness.yml x2 without
``package-manager-cache: false`` (setup-node v7 enables the package
manager cache by default), silently reopening the cache-poisoning
surface on publishing workflows and turning
test_zizmor_cache_poisoning_guard red after merge -- exactly the
class of hole the pinned-but-unrun auditor exists to catch.

Fix: the four steps disable the cache, and zizmor is wired as the
fourth security_gate surface (merge-gate main + CI --hard report),
offline, JSON parsed, High blocks. Baseline after the fix is zero
findings across .github/workflows + .github/actions (verified with
the pinned binary), so any new finding is a real regression.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
GATE = (ROOT / "scripts/security_gate.py").read_text()
PYPROJECT = (ROOT / "pyproject.toml").read_text()


def test_zizmor_pin_consistent_and_surface_wired():
    pin = re.search(r'ZIZMOR_PIN = "(zizmor==[\d.]+)"', GATE)
    assert pin, "security_gate lost ZIZMOR_PIN"
    assert f'"{pin.group(1)}"' in PYPROJECT, \
        "pyproject dev extra and security_gate zizmor pins diverged"
    assert 'SURFACES = ("secrets", "bandit", "pip-audit", "zizmor")' in GATE
    assert "def run_zizmor(" in GATE and "def parse_zizmor(" in GATE
    assert "def scan_zizmor(" in GATE
    assert "scan_zizmor(REPO_ROOT)" in GATE, \
        "CI --hard report no longer runs zizmor"
    assert '"--offline"' in GATE and '"json-v1"' in GATE
    assert '".github/workflows"' in GATE and '".github/actions"' in GATE


def test_publishing_setup_node_cache_disabled():
    # Mirrors test_zizmor_cache_poisoning_guard's publishing set; kept
    # here so deleting that guard cannot silently drop the node face.
    for name in ("ci-cd.yml", "release-readiness.yml",
                 "windows-installer.yml"):
        text = (ROOT / ".github/workflows" / name).read_text()
        steps = list(re.finditer(
            r"uses:\s*actions/setup-node@\S+[^\n]*\n", text))
        assert steps, f"{name}: setup-node vanished, re-derive this guard"
        for m in steps:
            rest = text[m.end():]
            nxt = re.search(r"\n\s*- (name|uses):", rest)
            block = rest[:nxt.start()] if nxt else rest
            assert "package-manager-cache: false" in block, \
                f"{name}: setup-node cache on (cache-poisoning)"
