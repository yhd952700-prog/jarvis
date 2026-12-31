"""Every workflow pip install must be hash-pinned, closure included.

Cluster24 hash-pinned flake8/bandit/pip-audit, but the SBOM job still
installed ``cyclonedx-bom==9.0.2`` with only a lock-export constraint:
shared deps were held at lock versions while its non-lock transitive
closure (cyclonedx-python-lib, license-expression, jsonschema stack,
...) resolved to whatever was latest on the day, so the SBOM gate ran
unverified code that changed without a diff.  It now installs from
``packaging/ci-cyclonedx-requirements.txt`` (compiled with the lock
export as constraint, so shared deps stay at lock versions) with
``--require-hashes``.  This guard generalises the rule: no workflow
``pip install`` line may lack ``--require-hashes``, and the cyclonedx
pins must not drift from uv.lock for shared packages.
"""
import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
REQ = ROOT / "packaging" / "ci-cyclonedx-requirements.txt"


def _pins():
    pins = {}
    for line in REQ.read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s;\\]+)", line)
        if m:
            pins[m.group(1).lower().replace("_", "-")] = m.group(2)
    return pins


def test_no_workflow_pip_install_without_require_hashes():
    bad = []
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for lineno, line in enumerate(wf.read_text().splitlines(), 1):
            code = line.split("#", 1)[0]
            if "pip install" in code and "--require-hashes" not in code:
                bad.append(f"{wf.name}:{lineno}: {line.strip()}")
    assert not bad, "unhashed pip installs:\n" + "\n".join(bad)


def test_cyclonedx_pins_all_hashed():
    text = REQ.read_text()
    pins = _pins()
    assert pins.get("cyclonedx-bom") == "9.0.2"
    assert len(pins) >= 30
    # every pin block carries at least one sha256 hash
    blocks = re.split(r"(?m)^(?=[A-Za-z0-9_.-]+==)", text)
    for block in blocks:
        if "==" in block.splitlines()[0] if block.splitlines() else False:
            assert "--hash=sha256:" in block, block.splitlines()[0]


def test_cyclonedx_shared_pins_match_uv_lock():
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    locked = {
        p["name"].lower().replace("_", "-"): p["version"]
        for p in lock.get("package", [])
    }
    drift = {
        name: (version, locked[name])
        for name, version in _pins().items()
        if name in locked and locked[name] != version
    }
    assert not drift, (
        "ci-cyclonedx-requirements.txt drifted from uv.lock "
        f"(regenerate per its header): {drift}"
    )
