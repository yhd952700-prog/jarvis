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
