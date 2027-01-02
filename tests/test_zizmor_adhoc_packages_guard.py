"""zizmor adhoc-packages guard (2027-01-02, run 53218272052).

Security-gate report flagged adhoc-packages (Low) x2 at 59d14c24f:
feishu-cli-verify.yml:52 `npm install -g @larksuite/cli@1.0.102` and
pi-verify.yml:52 `npm install -g @earendil-works/pi-coding-agent@1.11.0`.
Direct pins + --ignore-scripts were already set, but transitive deps
were freshly resolved with no lockfile/integrity -- a true positive.
A third same-shape install (tools-verify.yml @tauri-apps/cli, added
after that run) was fixed in the same change. All three now install
via `npm ci` from committed manifests under packaging/ci-npm-*/ with
package-lock.json integrity for every registry entry.

This guard keeps ad-hoc installs out of every workflow: package
installs must go through a lockfile/hash manifest (npm ci,
pip --require-hashes -r ..., uv tool install with an exact pin is
covered by its own hashed requirements where used for POCs).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"

LOCKED_NPM = {
    "feishu-cli-verify.yml": "packaging/ci-npm-feishu-cli",
    "pi-verify.yml": "packaging/ci-npm-pi",
    "tools-verify.yml": "packaging/ci-npm-tauri-cli",
}


def test_no_adhoc_package_installs_in_workflows():
    bad = []
    for wf in sorted(WF.glob("*.yml")):
        for line in wf.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if re.search(r"\bnpm\s+(?:install|i|add)\b", stripped) and \
                    re.search(r"(?:^|\s)@?[\w.-]+/[\w.-]+@|"
                              r"\bnpm\s+(?:install|i|add)\s+(?:-\S+\s+)*"
                              r"[A-Za-z0-9][\w.-]*@", stripped):
                bad.append(f"{wf.name}: {stripped}")
            elif re.search(r"\b(?:yarn\s+add|pnpm\s+add|gem\s+install|"
                           r"bundle\s+add)\b", stripped):
                bad.append(f"{wf.name}: {stripped}")
    assert bad == [], bad


def test_locked_npm_manifests_have_integrity():
    for wf_name, rel in LOCKED_NPM.items():
        wf = (WF / wf_name).read_text()
        assert f"npm ci --ignore-scripts --prefix {rel}" in wf, wf_name
        manifest = json.loads((ROOT / rel / "package.json").read_text())
        assert manifest["private"] is True, rel
        lock = json.loads((ROOT / rel / "package-lock.json").read_text())
        assert lock["lockfileVersion"] == 3, rel
        root_entry = lock["packages"][""]
        assert root_entry["dependencies"] == manifest["dependencies"], rel
        for path, entry in lock["packages"].items():
            if not path or entry.get("link"):
                continue
            assert entry.get("version"), (rel, path)
            if str(entry.get("resolved", "")).startswith("http"):
                assert entry.get("integrity"), (rel, path)
