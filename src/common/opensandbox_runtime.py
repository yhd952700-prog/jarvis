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
run_command refuses. Creating sandboxes is approval-gated by the
caller; this exit never auto-starts a server or pulls images.
"""
from __future__ import annotations

import os
from typing import Any

__all__ = ["opensandbox_status", "run_command"]


def opensandbox_status() -> dict[str, Any]:
    try:
        __import__("opensandbox")
        from importlib.metadata import version
        ver: str | None = version("opensandbox")
    except Exception:
        ver = None
    domain = os.environ.get("OPEN_SANDBOX_DOMAIN", "").strip()
    return {
        "provider": "opensandbox",
        "sdk_version": ver,
        "configured": bool(domain),
        "domain": domain or None,
        "executes": bool(domain and ver),
        "note": ("official opensandbox-server required; "
                 "sandbox creation approval-gated"),
    }


def run_command(command: str, image: str = "alpine") -> dict[str, Any]:
    """Run one command in a fresh official sandbox, then destroy it.

    Whole official usage (README quickstart): SandboxSync.create ->
    commands.run -> destroy. Raises RuntimeError when unconfigured.
    """
    status = opensandbox_status()
    if not status["executes"]:
        raise RuntimeError(
            "opensandbox not configured: install [sandbox] extra and "
            "set OPEN_SANDBOX_DOMAIN to a running opensandbox-server")
    from opensandbox import SandboxSync

    sandbox = SandboxSync.create(image)
    try:
        execution = sandbox.commands.run(command)
        stdout = "".join(
            log.text for log in execution.logs.stdout)
        return {"image": image, "stdout": stdout}
    finally:
        sandbox.destroy()
