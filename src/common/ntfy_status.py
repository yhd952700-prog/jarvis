"""ntfy notify face single exit (SBOM winner batch 8).

Licence first: ntfy server is dual licensed Apache-2.0 OR
GPL-2.0 (upstream LICENSE / LICENSE.GPLv2, Docker Hub image
labels re-read 2027-01-01); Jarvis elects the Apache-2.0
path only, no GPL code taken, modified or distributed.
Whole official usage: official image binwiederhier/ntfy
digest pin, ``serve`` only in the Actions POC
(scripts/notify_cache_poc.py) exercising the official HTTP
publish (POST topic, Title/Priority/Tags headers), JSON
subscribe stream and poll/cache replay; production form is
self-hosted serve + auth-default-access deny-all + TLS
behind Hughes host/authority ruling. Jarvis notification
authority stays its own approval/outbox path, so ntfy is
status only here, never executed, no topic/account
connected, no message sent. Zero self-built deleted
honestly: no self-built push server existed to delete.
Real phone push/APNS/FCM NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["IMAGE", "PINNED_VERSION", "ntfy_status"]

PINNED_VERSION = "v2.41.0"
IMAGE = ("binwiederhier/ntfy:v2.41.0@sha256:"
         "08ef0c00ff7d0d6b2bbd706944fdd3e0da30f317905426ffbc76c3d73d33cb90")


def ntfy_status() -> dict[str, Any]:
    # PATH probe only (docker presence); server never executed.
    return path_tool_status(
        'ntfy', 'Apache-2.0', ('docker',),
        'runs_ntfy',
        'status only; dual Apache-2.0/GPL-2.0, Apache-2.0 '
        'path elected, official image v2.41.0 digest pin, '
        'Actions serve + HTTP publish/subscribe/poll POC '
        'only, no topic connected, real push NOT_VERIFIED, '
        'zero self-built deleted',
        pinned_version=PINNED_VERSION)
