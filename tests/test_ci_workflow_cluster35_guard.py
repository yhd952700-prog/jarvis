"""PHP/C#/Ruby SDKs get blocking compile gates like the other SDKs.

cluster34 closed go/js/java and recorded the rest uncovered:
sdk/php, sdk/csharp, sdk/kotlin, sdk/ruby, sdk/swift. Dependabot
already updates php (composer) and csharp (nuget), so a breaking
bump -- or a direct push breaking either -- reported green with
nothing compiling them. The Ruby SDK was in the same state. Pin
blocking compile jobs for all three behind push+PR path triggers
that mirror each other (cluster32), using the runner-preinstalled
toolchains the same way java-sdk-check uses the runner JDK/Maven
(versions printed for triage).

Still uncovered, recorded not hidden: sdk/kotlin has no Gradle
wrapper committed, so a CI build would ride whatever Gradle the
runner happens to ship (unpinned, non-reproducible); sdk/swift
needs a macOS runner, which the runner-label pin does not allow.
Both need an owner decision, not a silent coe job.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "supply-chain-audit.yml"

SDK_JOBS = {
    "php-sdk-check": ("sdk/php/**", "composer validate", "php -l"),
    "csharp-sdk-check": ("sdk/csharp/**", "dotnet build"),
    "ruby-sdk-check": ("sdk/ruby/**", "ruby -c", "gem build"),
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
        assert "runs-on: ubuntu-24.04" in block, (
            f"{job} left the pinned runner label"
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


def test_uncovered_sdks_stay_recorded_not_silent():
    text = WF.read_text()
    for sdk in ("sdk/kotlin", "sdk/swift"):
        assert sdk in text, (
            f"{sdk} vanished from the workflow record: uncovered SDKs "
            "must stay named with their reason, not silently dropped"
        )
