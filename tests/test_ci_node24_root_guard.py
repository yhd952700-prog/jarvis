"""Jobs that spawn the dual-engine sidecar must pin Node 24, not runner Node 22.

CI run 52902082977 terminal: 39 failure / 7 cancelled / 1 success, 1813
unique FAILED tests. Root: the sidecar requires Node >=24.24.0 <25
(sidecar/package.json engines, .nvmrc 24.24.0), but every pytest/gateway
job had no setup-node step, so it ran the runner's default Node v22.23.5
and the sidecar refused to start (SidecarError x1469 in the log). Only
frontend-gates / dual-engine-contract pinned Node -- and dual-engine was
the green one. Pin: any job whose steps run pytest or the uvicorn gateway
must carry setup-node at exactly the .nvmrc version, and every setup-node
in every workflow must agree with .nvmrc (no drift back below engines).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF_DIR = ROOT / ".github" / "workflows"


def _jobs(text):
    """Yield (job_name, job_block) splitting on 2-space job keys."""
    body = text.split("\njobs:\n", 1)[1] if "\njobs:\n" in text else ""
    parts = re.split(r"(?m)^  ([A-Za-z0-9_-]+):\s*$", body)
    for i in range(1, len(parts), 2):
        yield parts[i], parts[i + 1]


def _node_versions(block):
    return re.findall(r"node-version:\s*['\"]?([0-9][^'\"\s]*)", block)


def test_pytest_and_gateway_jobs_pin_nvmrc_node():
    pinned = (ROOT / ".nvmrc").read_text().strip()
    engines = json.loads((ROOT / "sidecar" / "package.json").read_text())["engines"]["node"]
    assert engines.startswith(">="), engines
    offenders = []
    for wf in sorted(WF_DIR.glob("*.yml")):
        for job, block in _jobs(wf.read_text()):
            runs_tests = "pytest" in block or "uvicorn src.gateway" in block
            if runs_tests and _node_versions(block) != [pinned]:
                offenders.append(f"{wf.name}:{job} node={_node_versions(block)}")
    assert not offenders, (
        "pytest/gateway jobs must setup-node at .nvmrc "
        f"{pinned} (sidecar engines {engines}); runner default Node 22 "
        f"kills the sidecar: {offenders}"
    )


def test_all_setup_node_versions_agree_with_nvmrc():
    pinned = (ROOT / ".nvmrc").read_text().strip()
    bad = []
    for wf in sorted(WF_DIR.glob("*.yml")):
        for ver in _node_versions(wf.read_text()):
            if ver != pinned:
                bad.append(f"{wf.name} node-version={ver}")
    assert not bad, f"setup-node must equal .nvmrc {pinned} everywhere: {bad}"
