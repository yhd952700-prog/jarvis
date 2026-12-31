"""Workflow service images are pinned by digest, not floating tags.

Dockerfiles and compose files already pin base/service images by digest
and Dependabot watches them, but the eight ``services:`` images in the
workflows floated on tags (``redis:7-alpine``, ``postgres:16-alpine``):
the registry can move the tag and CI silently tests against a different
image with no diff. Every workflow ``image:`` must carry an
``@sha256:`` digest, and one image:tag must resolve to one digest
everywhere it appears.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = re.compile(r"^\s*image:\s*(\S+)\s*$", re.M)
PINNED = re.compile(r"^[^@\s]+@sha256:[0-9a-f]{64}$")


def test_workflow_service_images_are_digest_pinned():
    bad = []
    seen = {}
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for ref in IMAGE.findall(wf.read_text()):
            if not PINNED.match(ref):
                bad.append(f"{wf.name}: image {ref} not digest-pinned")
                continue
            name, digest = ref.split("@", 1)
            if seen.setdefault(name, digest) != digest:
                bad.append(f"{wf.name}: {name} pinned to two digests")
    assert not bad, "\n".join(bad)
    assert seen, "no workflow service images found"

# cluster21: ``docker run`` image refs are the same floating-tag hole in
# run blocks (aquasec/trivy:0.42.0 x2) that ``image:`` pinning missed.
DOCKER = re.compile(r"\bdocker\s+(?:run|pull)\b([^\n;|&]*)")
VALUE_FLAGS = {
    "-v", "--volume", "-w", "--workdir", "-e", "--env", "--env-file",
    "--name", "--network", "--platform", "-p", "--publish", "--mount",
    "--entrypoint", "-u", "--user", "--add-host", "--dns", "-l",
    "--label", "--restart", "--hostname", "--memory", "--cpus",
    "--pull", "--log-driver", "--cap-add", "--cap-drop", "--device",
    "--group-add", "--ip", "--mac-address", "--security-opt",
    "--stop-timeout", "--tmpfs", "--ulimit", "--volumes-from",
}


def _docker_run_images(text):
    refs = []
    joined = re.sub(r"\$\{\{.*?\}\}", "EXPR", text.replace("\\\n", " "))
    for args in DOCKER.findall(joined):
        tokens = args.split()
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok in VALUE_FLAGS:
                i += 2
                continue
            if tok.startswith("-"):
                i += 1
                continue
            refs.append(tok.strip("\"'"))
            break
    return refs


def test_workflow_docker_run_images_are_digest_pinned():
    bad = []
    seen = {}
    for wf in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        text = wf.read_text()
        refs = IMAGE.findall(text) + _docker_run_images(text)
        for ref in refs:
            if not PINNED.match(ref):
                bad.append(f"{wf.name}: image {ref} not digest-pinned")
                continue
            name, digest = ref.split("@", 1)
            if seen.setdefault(name, digest) != digest:
                bad.append(f"{wf.name}: {name} pinned to two digests")
    assert not bad, "\n".join(bad)
    assert seen, "no workflow docker images found"
