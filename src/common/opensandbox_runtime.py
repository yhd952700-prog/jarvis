"""OpenSandbox self-hosted sandbox single exit (OSS face sandbox).

OpenSandbox 1.3.2 (Apache-2.0, AAIF project; opensandbox-group/
OpenSandbox) whole official set is the sole authority for
self-hosted sandbox runtime in Jarvis: lifecycle, command/file
execution, egress policy and credential vault all belong to the
upstream server + SDK, never reimplemented here. Callers must not
import opensandbox elsewhere.

Winner over NVIDIA OpenShell (Apache-2.0 but v0.1.x experimental,
Landlock kernel floor, agent-inside-sandbox gateway model): mature
1.3.2, official Python SDK, Docker locally / Kubernetes later
behind one API, light deps already in tree (httpx/pydantic/OTel).

Fail-closed: without OPEN_SANDBOX_DOMAIN pointing at a running
official opensandbox-server, status reports not configured and
run_command refuses. Sandbox command execution is egress: it is
approval-gated here, not just by caller convention -- run_command
refuses unless the caller passes approved=True after obtaining
approval through the approval system. Images are allowlisted
(OPEN_SANDBOX_ALLOWED_IMAGES, default "alpine" only) and every run
has a bounded wall-clock timeout enforced by destroying the
sandbox on expiry. This exit never auto-starts a server or pulls
images. Status never echoes the configured domain.
"""
from __future__ import annotations

import math
import os
import threading
from typing import Any

__all__ = ["opensandbox_status", "run_command"]

_DEFAULT_ALLOWED_IMAGES = ("alpine",)
_DEFAULT_TIMEOUT_S = 60.0
_MAX_TIMEOUT_S = 300.0


def _allowed_images() -> frozenset[str]:
    raw = os.environ.get("OPEN_SANDBOX_ALLOWED_IMAGES", "")
    names = [n.strip() for n in raw.split(",") if n.strip()]
    return frozenset(names) if names else frozenset(
        _DEFAULT_ALLOWED_IMAGES)


def opensandbox_status() -> dict[str, Any]:
    try:
        __import__("opensandbox")
        from importlib.metadata import version
        ver: str | None = version("opensandbox")
    except Exception:
        ver = None
    configured = bool(
        os.environ.get("OPEN_SANDBOX_DOMAIN", "").strip())
    return {
        "provider": "opensandbox",
        "sdk_version": ver,
        "configured": configured,
        "executes": bool(configured and ver),
        "allowed_images": sorted(_allowed_images()),
        "note": ("official opensandbox-server required; "
                 "sandbox execution approval-gated"),
    }


def run_command(command: str, image: str = "alpine", *,
                approved: bool = False,
                timeout_s: float = _DEFAULT_TIMEOUT_S
                ) -> dict[str, Any]:
    """Run one command in a fresh official sandbox, then destroy it.

    Whole official usage (README quickstart): SandboxSync.create ->
    commands.run -> destroy. Egress approval is mandatory:
    approved=True only after approval-system consent. Image must be
    on the allowlist; timeout_s must be finite, > 0 and <= 300 and
    is enforced wall-clock (sandbox destroyed on expiry).
    """
    if approved is not True:
        raise PermissionError(
            "opensandbox egress approval required: obtain approval "
            "before run_command")
    if image not in _allowed_images():
        raise PermissionError(
            f"opensandbox image not allowlisted: {image!r}")
    if (isinstance(timeout_s, bool)
            or not isinstance(timeout_s, (int, float))
            or not math.isfinite(timeout_s)
            or timeout_s <= 0 or timeout_s > _MAX_TIMEOUT_S):
        raise ValueError(
            f"timeout_s must be in (0, {_MAX_TIMEOUT_S:g}]")
    status = opensandbox_status()
    if not status["executes"]:
        raise RuntimeError(
            "opensandbox not configured: install [sandbox] extra and "
            "set OPEN_SANDBOX_DOMAIN to a running opensandbox-server")
    from opensandbox import SandboxSync

    sandbox = SandboxSync.create(image)
    result: dict[str, Any] = {}

    def _run() -> None:
        try:
            execution = sandbox.commands.run(command)
            result["stdout"] = "".join(
                log.text for log in execution.logs.stdout)
        except BaseException as exc:  # surfaced to caller below
            result["error"] = exc

    worker = threading.Thread(
        target=_run, name="opensandbox-run", daemon=True)
    try:
        worker.start()
        worker.join(timeout_s)
        if worker.is_alive():
            raise TimeoutError(
                f"opensandbox command exceeded {timeout_s:g}s; "
                "sandbox destroyed")
        if "error" in result:
            raise result["error"]
        return {"image": image, "stdout": result.get("stdout", "")}
    finally:
        sandbox.destroy()
