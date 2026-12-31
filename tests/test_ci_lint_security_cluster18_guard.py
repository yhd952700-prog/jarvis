"""Compose service images are pinned by digest, not floating tags.

Dockerfile FROMs and workflow ``services:`` images already carry
``@sha256:`` digests, but every ``docker-compose*.yml`` service image
floated on a mutable tag (``postgres:15-alpine``, ``redis:7-alpine``):
the registry can move the tag and a stack silently runs a different
image with no diff. Every non-comment compose ``image:`` must carry a
digest and one name:tag must resolve to one digest everywhere.

Reviewed exceptions: ``jarvis-ai-os:*`` is built locally from this
repo's Dockerfile (no registry digest exists), and
``arizephoenix/phoenix:${PHOENIX_IMAGE_TAG:-pinned-tag-required}``
fails closed until the operator supplies a pinned tag.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = re.compile(r"^\s*image:\s*(\S+)\s*$", re.M)
PINNED = re.compile(r"^[^@\s]+@sha256:[0-9a-f]{64}$")
EXCEPTIONS = ("jarvis-ai-os:", "arizephoenix/phoenix:${")


def _refs():
    for compose in sorted(ROOT.rglob("docker-compose*.yml")):
        for line in compose.read_text().splitlines():
            if line.lstrip().startswith("#"):
                continue
            match = IMAGE.match(line)
            if match:
                yield compose.relative_to(ROOT), match.group(1)


def test_compose_images_are_digest_pinned():
    bad, seen, pinned = [], {}, 0
    for path, ref in _refs():
        if ref.startswith(EXCEPTIONS):
            continue
        if not PINNED.match(ref):
            bad.append(f"{path}: image {ref} not digest-pinned")
            continue
        pinned += 1
        name, digest = ref.split("@", 1)
        if seen.setdefault(name, digest) != digest:
            bad.append(f"{path}: {name} pinned to two digests")
    assert not bad, "\n".join(bad)
    assert pinned >= 31, f"only {pinned} pinned compose images; stack deleted?"


def test_compose_image_exceptions_stay_reviewed():
    refs = [ref for _, ref in _refs()]
    assert sum(r.startswith("jarvis-ai-os:") for r in refs) == 2
    assert sum(r.startswith("arizephoenix/phoenix:${") for r in refs) == 1
