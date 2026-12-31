"""Workflow cluster59 guard: blocking SDK compile gates install their
pinned toolchain instead of riding the runner image.

Cluster34/35 added blocking compile jobs for every SDK Dependabot
updates and pinned the Go (go.mod) and Node (24.24.0) toolchains --
then left cargo-check, java/php/csharp/ruby-sdk-check on whatever
rustc/JDK/Maven/PHP/Composer/.NET/Ruby the ubuntu-24.04 runner image
shipped that week ("runner-preinstalled toolchain; version printed
for triage"). A runner image update could turn a blocking gate red
(or silently change what it proves) with no repo change at all --
the same floating-runtime hole Hughes ruled on for Node
(2026-12-31: really install the pinned version; printing/asserting
a version is not installing it). sdk/kotlin stays ungated for
exactly this reason (no Gradle wrapper), so gating the other SDKs
on unpinned toolchains was inconsistent.

Pinned here (action SHAs verified via gh api 2026-12-31):
rust 1.101.0 (cargo-check + cargo-audit), temurin 21 + Maven 3.9.11
sha512-checked tarball (java-sdk-check + whitehat SpotBugs compile),
php 8.3 + composer 2.11.4, dotnet 8.0.x, ruby 3.4. Setup steps must
precede the compile step they feed, and every setup-* action in
every workflow must stay SHA-pinned. Census floors keep the scan
from shrinking into a false green. Public-CI terminal proof is
owed by the exit line; this guard pins the wiring.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"

# (workflow, job) -> (setup action, version input, pinned value,
#                     compile needle in a later step's run)
PINNED = {
    ("supply-chain-audit.yml", "cargo-audit"): (
        "dtolnay/rust-toolchain", "toolchain", "1.101.0",
        "cargo generate-lockfile"),
    ("supply-chain-audit.yml", "cargo-check"): (
        "dtolnay/rust-toolchain", "toolchain", "1.101.0",
        "cargo check"),
    ("supply-chain-audit.yml", "java-sdk-check"): (
        "actions/setup-java", "java-version", "21", "mvn -q"),
    ("supply-chain-audit.yml", "php-sdk-check"): (
        "shivammathur/setup-php", "php-version", "8.3", "php -l"),
    ("supply-chain-audit.yml", "csharp-sdk-check"): (
        "actions/setup-dotnet", "dotnet-version", "8.0.x",
        "dotnet build"),
    ("supply-chain-audit.yml", "ruby-sdk-check"): (
        "ruby/setup-ruby", "ruby-version", "3.4", "ruby -c"),
    ("whitehat-trigger73.yml", "spotbugs"): (
        "actions/setup-java", "java-version", "21", "mvn -q"),
}

MAVEN_SHA512 = (
    "bcfe4fe305c962ace56ac7b5fc7a08b87d5abd8b7e89027ab251069faebee516"
    "b0ded8961445d6d91ec1985dfe30f8153268843c89aa392733d1a3ec956c9978"
)


def _all_jobs():
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, f"workflow census shrank: {len(files)}"
    jobs = {}
    for wf in files:
        data = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
        for job_name, job in (data.get("jobs") or {}).items():
            jobs[(wf.name, job_name)] = (job or {}).get("steps") or []
    assert len(jobs) >= 51, f"job census shrank: {len(jobs)}"
    return jobs


def test_sdk_compile_jobs_install_pinned_toolchain_first():
    jobs = _all_jobs()
    for (wf_name, job_name), (action, key, want, needle) in PINNED.items():
        steps = jobs.get((wf_name, job_name))
        assert steps is not None, f"{wf_name}:{job_name} job missing"
        setup_idx = None
        for i, step in enumerate(steps):
            uses = str(step.get("uses") or "")
            if uses.startswith(action + "@"):
                got = str((step.get("with") or {}).get(key))
                assert got == want, (
                    f"{wf_name}:{job_name} {action} {key}={got!r}, "
                    f"want pinned {want!r} -- a floating toolchain "
                    "turns the blocking gate red on a runner image "
                    "update with no repo change")
                setup_idx = i
        assert setup_idx is not None, (
            f"{wf_name}:{job_name} has no {action} setup step; it "
            "rides the runner image's floating toolchain")
        compile_idx = [i for i, s in enumerate(steps)
                       if needle in str(s.get("run") or "")]
        assert compile_idx, f"{wf_name}:{job_name} lost {needle!r}"
        assert setup_idx < compile_idx[0], (
            f"{wf_name}:{job_name} setup step must precede the "
            f"{needle!r} compile step")


def test_maven_downloads_are_sha512_pinned():
    jobs = _all_jobs()
    for wf_name, job_name in (("supply-chain-audit.yml", "java-sdk-check"),
                              ("whitehat-trigger73.yml", "spotbugs")):
        text = "\n".join(str(s.get("run") or "")
                         for s in jobs[(wf_name, job_name)])
        assert "apache-maven-3.9.11-bin.tar.gz" in text, (
            f"{wf_name}:{job_name} Maven version not pinned")
        assert MAVEN_SHA512 in text, (
            f"{wf_name}:{job_name} Maven tarball not sha512-checked")
        assert "sha512sum -c" in text


def test_every_setup_action_is_sha_pinned():
    bad = []
    for (wf_name, job_name), steps in _all_jobs().items():
        for step in steps:
            uses = str(step.get("uses") or "")
            if "setup-" in uses and not uses.startswith("$/"):
                ref = uses.rsplit("@", 1)[-1]
                if not re.fullmatch(r"[0-9a-f]{40}", ref):
                    bad.append(f"{wf_name}:{job_name} {uses}")
    assert not bad, f"setup actions not SHA-pinned: {bad}"
