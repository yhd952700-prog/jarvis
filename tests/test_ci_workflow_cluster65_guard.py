"""Workflow cluster65: a Maven prefix goal floated to latest.

64 batches hardened permissions, timeouts, SHA pins, caches,
toolchains and the release builder -- and cluster59 pinned the
JDK, Maven itself (sha512-checked) and SpotBugs for the whitehat
spotbugs job. But that job then ran the bare prefix goal
``dependency:build-classpath``: maven-dependency-plugin is not
declared in sdk/java/jarvis-sdk/pom.xml, so Maven resolved the
plugin version from repository metadata, i.e. downloaded and
executed whatever the latest release was that day, unpinned, in
CI. Every other tool in the job was pinned; the plugin actually
generating the classpath was not.

Rule: every Maven plugin goal invoked from a workflow run block
must be fully qualified group:artifact:version:goal with an
exact version (no LATEST/RELEASE, no version range). Lifecycle
phases (compile, test, ...) are bound by the pinned Maven's
super POM and the pom's own plugin pins, so they stay allowed.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
EXACT_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
PINNED_GOAL = (
    "org.apache.maven.plugins:maven-dependency-plugin:"
    "3.11.0:build-classpath"
)


def _mvn_goals():
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    for path in files:
        doc = yaml.safe_load(path.read_text())
        for job_name, job in (doc.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if not isinstance(step, dict):
                    continue
                run = str(step.get("run") or "")
                for line in run.splitlines():
                    stripped = line.strip()
                    if not re.search(r"(^|\s)mvn(\s|$)", stripped):
                        continue
                    for token in stripped.split():
                        if ":" in token and not token.startswith("-"):
                            yield path.name, job_name, token


def test_maven_plugin_goals_are_fully_qualified_and_pinned():
    found = 0
    for wf, job, goal in _mvn_goals():
        found += 1
        parts = goal.split(":")
        assert len(parts) == 4, (
            f"{wf} {job}: Maven goal {goal!r} must be fully "
            "qualified group:artifact:version:goal; a bare prefix "
            "goal resolves to the latest plugin release from "
            "repository metadata and executes it unpinned"
        )
        assert EXACT_VERSION.match(parts[2]), (
            f"{wf} {job}: Maven goal {goal!r} version must be an "
            "exact pin, not LATEST/RELEASE or a version range"
        )
    assert found >= 1, "Maven plugin goal census shrank"


def test_spotbugs_classpath_goal_is_the_pinned_one():
    goals = [goal for _, _, goal in _mvn_goals()]
    assert PINNED_GOAL in goals, (
        "whitehat spotbugs classpath goal must stay the pinned "
        f"{PINNED_GOAL}"
    )
