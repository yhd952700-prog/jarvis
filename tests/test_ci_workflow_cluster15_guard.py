"""Dependabot must cover Docker manifests; write permissions need a consumer.

dependabot.yml covered uv/github-actions/npm/gomod/cargo but had no
docker ecosystem entry, while the tree ships two digest-pinned
Dockerfiles and eleven docker-compose files: base/service images never
got an update PR, so a pinned digest could rot forever unnoticed
(cluster13 fixed the same hole for npm manifests).

cluster40 correction: the docker ecosystem only reads Dockerfile FROM
lines; compose image: pins need the separate docker-compose ecosystem.
Seven infra entries pointed docker at compose-only directories (dead
entries) and every compose pin still never got an update PR, while
this guard conflated both manifest kinds under docker and stayed
green. Dockerfile dirs must match docker entries and compose dirs
must match docker-compose entries, both directions.

ci-cd.yml's security job also carried `security-events: write` with no
upload-sarif step in the job (ci.yml/scorecard/codeql upload SARIF and
keep theirs): a write token nobody spends. Every job-level write
permission must have its consuming step in the same job.
"""
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
DEPENDABOT = ROOT / ".github" / "dependabot.yml"
PRUNE = {".git", "node_modules", ".venv", "venv", "vendor",
         "third_party", "__pycache__"}
COMPOSE = re.compile(r"^(docker-)?compose(\..+)?\.ya?ml$")


def _manifest_dirs():
    dockerfile, compose = set(), set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in PRUNE]
        rel = pathlib.Path(dirpath).relative_to(ROOT).as_posix()
        here = "/" if rel == "." else "/" + rel
        if "Dockerfile" in filenames:
            dockerfile.add(here)
        if any(COMPOSE.match(f) for f in filenames):
            compose.add(here)
    return dockerfile, compose


def _dependabot_dirs(ecosystem_wanted):
    dirs = set()
    ecosystem = None
    for line in DEPENDABOT.read_text().splitlines():
        m = re.match(r"\s*-\s*package-ecosystem:\s*(\S+)", line)
        if m:
            ecosystem = m.group(1)
            continue
        m = re.match(r"\s*directory:\s*(\S+)", line)
        if m and ecosystem == ecosystem_wanted:
            dirs.add(m.group(1).strip("'\""))
    return dirs


def test_dependabot_covers_every_docker_manifest_dir():
    dockerfile, compose = _manifest_dirs()
    assert dockerfile and compose, "no Docker manifests found; scan broken"
    # docker reads Dockerfile FROM only; docker-compose reads compose
    # image: pins. Cross-wiring either ecosystem leaves pins unupdated.
    assert _dependabot_dirs("docker") == dockerfile, (
        f"docker entries {_dependabot_dirs('docker')} != "
        f"Dockerfile dirs {dockerfile}")
    assert _dependabot_dirs("docker-compose") == compose, (
        f"docker-compose entries {_dependabot_dirs('docker-compose')} "
        f"!= compose dirs {compose}")


def _job_blocks(text):
    lines = text.splitlines()
    start = next((i for i, ln in enumerate(lines)
                  if re.match(r"^jobs:\s*$", ln)), None)
    assert start is not None, "workflow without jobs:"
    blocks, name, buf = {}, None, []
    for ln in lines[start + 1:]:
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", ln)
        if m:
            if name is not None:
                blocks[name] = "\n".join(buf)
            name, buf = m.group(1), []
        elif name is not None:
            buf.append(ln)
    if name is not None:
        blocks[name] = "\n".join(buf)
    return "\n".join(lines[:start]), blocks


# write permission -> step markers that actually spend it
CONSUMERS = {
    "security-events": ("upload-sarif", "codeql-action/analyze"),
    "packages": ("docker/login-action", "docker/build-push-action"),
}


def test_write_permissions_have_a_consumer_step():
    bad = []
    for wf in sorted(WORKFLOWS.glob("*.yml")):
        head, jobs = _job_blocks(wf.read_text())
        if re.search(r"^\s+[a-z-]+:\s*write\s*$", head, re.M):
            bad.append(f"{wf.name}: top-level write permission")
        for job, block in jobs.items():
            for perm, markers in CONSUMERS.items():
                if re.search(rf"^\s+{perm}:\s*write\s*$", block, re.M) \
                        and not any(m in block for m in markers):
                    bad.append(f"{wf.name}:{job} {perm}:write unused")
    assert bad == []
