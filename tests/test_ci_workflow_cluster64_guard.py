"""Workflow cluster64: the release image builder was unpinned.

63 batches hardened permissions, timeouts, SHA pins, caches and
toolchains, and every Dockerfile FROM is digest-pinned -- but the
one job that pushes the release image (ci-cd build, packages:
write) set up its builder with a bare setup-buildx-action step.
That action's defaults (verified against its action.yml at the
pinned SHA): no version input downloads the LATEST buildx binary,
cache-binary defaults true so the binary rides the Actions cache,
and the default docker-container driver starts BuildKit from the
floating moby/buildkit:buildx-stable-1 tag. The builder executing
the release Dockerfile was the only unpinned, cache-fed link in
the chain. build-push-action likewise must never grow cache-from
/ cache-to inputs, which would let a poisoned cache layer into
the pushed image.

Rule: every setup-buildx-action step pins an exact buildx
version, disables cache-binary, and either uses the docker
driver or digest-pins the BuildKit image in driver-opts; no
build-push-action step takes cache-from/cache-to.
"""
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"
VERSION = re.compile(r"^v\d+\.\d+\.\d+$")
IMAGE_DIGEST = re.compile(r"image=\S+@sha256:[0-9a-f]{64}\b")


def _steps(action):
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    for path in files:
        doc = yaml.safe_load(path.read_text())
        for job_name, job in (doc.get("jobs") or {}).items():
            if not isinstance(job, dict):
                continue
            for step in job.get("steps") or []:
                if isinstance(step, dict) and action in str(
                    step.get("uses") or ""
                ):
                    yield path.name, job_name, step.get("with") or {}


def test_setup_buildx_is_pinned_and_uncached():
    found = 0
    for wf, job, with_ in _steps("docker/setup-buildx-action@"):
        found += 1
        version = str(with_.get("version") or "")
        assert VERSION.match(version), (
            f"{wf} {job}: setup-buildx version {version!r} must be "
            "an exact vX.Y.Z pin, not the floating latest binary"
        )
        assert with_.get("cache-binary") is False, (
            f"{wf} {job}: setup-buildx must set cache-binary: "
            "false; the default caches the builder binary in the "
            "Actions cache"
        )
        if str(with_.get("driver") or "") != "docker":
            opts = str(with_.get("driver-opts") or "")
            assert IMAGE_DIGEST.search(opts), (
                f"{wf} {job}: docker-container builder must "
                "digest-pin the BuildKit image in driver-opts, "
                "not ride the floating buildx-stable-1 tag"
            )
    assert found >= 1, "setup-buildx census shrank"


def test_build_push_takes_no_cache_inputs():
    found = 0
    for wf, job, with_ in _steps("docker/build-push-action@"):
        found += 1
        for key in ("cache-from", "cache-to"):
            assert key not in with_, (
                f"{wf} {job}: build-push {key} would let an "
                "external cache layer into the pushed image"
            )
    assert found >= 1, "build-push census shrank"
