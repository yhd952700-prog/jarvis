"""Every SDK Dependabot updates must have a blocking compile gate.

cargo-check (cluster29/32) closed this for the Rust SDK: a Dependabot
major bump breaking the build cannot land unseen. The same hole stayed
open for the other SDKs Dependabot already updates -- gomod
(sdk/go), npm (sdk/javascript), maven (sdk/java): govulncheck is a
continue-on-error findings baseline, the Java SDK compiled only inside
the continue-on-error SpotBugs job, and the JS SDK was never built in
CI at all, so a breaking bump or a direct push breaking any of the
three reported green. Pin blocking compile jobs for all three, behind
push+PR path triggers that mirror each other (cluster32), with the
toolchains pinned the way the rest of CI pins them (setup-go from the
SDK go.mod, setup-node 24.24.0 like .nvmrc).

Still uncovered, recorded not hidden: sdk/php, sdk/csharp, sdk/kotlin,
sdk/ruby, sdk/swift have no blocking compile gate yet.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "supply-chain-audit.yml"

SDK_JOBS = {
    "go-sdk-check": ("sdk/go/**", "go build ./...", "go vet ./..."),
    "js-sdk-check": ("sdk/javascript/**", "npm ci", "npm run build"),
    "java-sdk-check": ("sdk/java/**", "mvn", "compile"),
}


def _job_block(text, job):
    jobs = text.split("\njobs:\n", 1)[1]
    parts = re.split(rf"^  {re.escape(job)}:\s*$", jobs, flags=re.M)
    assert len(parts) == 2, f"supply-chain-audit has no {job} job"
    return re.split(r"^  [A-Za-z0-9_-]+:\s*$", parts[1], flags=re.M)[0]


def _trigger_paths(text, trigger):
    on = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    m = re.search(rf"^  {trigger}:\s*$", on, flags=re.M)
    assert m, f"supply-chain-audit has no {trigger} trigger"
    rest = on[m.end():]
    nxt = re.search(r"^  [A-Za-z_]+:\s*$", rest, flags=re.M)
    block = rest[:nxt.start()] if nxt else rest
    return re.findall(r'^\s+- "([^"]+)"\s*$', block, flags=re.M)


def test_sdk_compile_jobs_exist_and_block():
    text = WF.read_text()
    for job, (_path, *needles) in SDK_JOBS.items():
        block = _job_block(text, job)
        assert not re.search(r"^    continue-on-error:", block, flags=re.M), (
            f"{job} is continue-on-error: a compile check is not a "
            "findings baseline (cluster29), a broken SDK build would "
            "report green and land unseen"
        )
        assert re.search(r"^    timeout-minutes:", block, flags=re.M), (
            f"{job} has no timeout-minutes"
        )
        for needle in needles:
            assert needle in block, f"{job} lost its {needle!r} step"


def test_sdk_paths_gate_both_landing_paths():
    text = WF.read_text()
    pr_paths = _trigger_paths(text, "pull_request")
    push_paths = _trigger_paths(text, "push")
    assert push_paths == pr_paths, (
        "push paths must mirror pull_request paths (cluster32)"
    )
    for job, (path, *_rest) in SDK_JOBS.items():
        assert path in pr_paths, (
            f"{path} missing from triggers: {job} never runs when the "
            "SDK it gates changes"
        )


def test_sdk_toolchains_stay_pinned():
    text = WF.read_text()
    go = _job_block(text, "go-sdk-check")
    assert "go-version-file: sdk/go/jarvis/go.mod" in go, (
        "go-sdk-check must take its Go version from the SDK go.mod, "
        "not float with the runner image"
    )
    js = _job_block(text, "js-sdk-check")
    assert "node-version: '24.24.0'" in js, (
        "js-sdk-check must pin Node 24.24.0 like .nvmrc / the rest of "
        "CI, not float with the runner image"
    )
