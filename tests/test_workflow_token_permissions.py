import pathlib, re
WF = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows"
def test_every_workflow_declares_least_privilege_top_level():
    for p in sorted(WF.glob("*.yml")):
        t = p.read_text()
        assert re.search(r"^permissions:\n  contents: read$", t, re.M), p.name
        assert "write-all" not in t and "permissions: write" not in t, p.name
def test_only_known_jobs_hold_write():
    # windows-installer id-token/attestations: Sigstore keyless provenance
    # attestation for the installer artifact (route G P0), job-scoped only.
    allowed = {("ci.yml","security-events"),("ci-cd.yml","security-events"),("ci-cd.yml","packages"),("codeql.yml","security-events"),("scorecard.yml","security-events"),("scorecard.yml","id-token"),("windows-installer.yml","id-token"),("windows-installer.yml","attestations")}
    for p in sorted(WF.glob("*.yml")):
        for m in re.finditer(r"^      ([\w-]+): write$", p.read_text(), re.M):
            assert (p.name, m.group(1)) in allowed, (p.name, m.group(1))
