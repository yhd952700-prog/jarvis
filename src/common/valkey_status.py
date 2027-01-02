"""Valkey cache face single exit (SBOM winner batch 8).

Licence first: Valkey server is BSD-3-Clause and wins the
cache-server face; Redis server 8+ is AGPLv3 (network
copyleft, restricted: never taken, not bundled, not even a
CI fixture, design learned only). The official Python
client valkey-py 6.2.0 is MIT (PyPI licence text re-read
2027-01-01) and is exercised whole in the Actions POC
(scripts/notify_cache_poc.py) via the hash-pinned CI
closure only: it is NOT shipped, because redis-py (MIT)
already is the shipped RESP client organ and speaks to
Valkey unchanged -- a second shipped RESP client would be
a duplicate organ. Whole official usage: official image
valkey/valkey digest pin in the POC (ping/set/get/expire/
hash/list/pipeline/pubsub/Lua/delete against a real
server); production cache authority stays Jarvis local
state + SQLite until Hughes rules a Valkey host in, so
this exit is status only, never executed, no server
connected. Zero self-built deleted honestly: no
self-built cache server existed to delete; cache_value
judgement layer retained. Production Valkey cluster/TLS/
auth/persistence NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["CLIENT_PIN", "IMAGE", "PINNED_VERSION",
           "valkey_status"]

PINNED_VERSION = "9.2.2"
CLIENT_PIN = "6.2.0"
IMAGE = ("valkey/valkey:9.2.2-alpine@sha256:"
         "63acba13b60aa26caba528dd1db935fc635607daf043cd49f76162187059784c")


def valkey_status() -> dict[str, Any]:
    # PATH probe only (docker presence); server never executed.
    return path_tool_status(
        'valkey', 'BSD-3-Clause', ('docker',),
        'runs_valkey',
        'status only; BSD-3-Clause server winner over AGPLv3 '
        'Redis server (restricted, never taken), official '
        'image 9.2.2-alpine digest pin, valkey-py 6.2.0 MIT '
        'CI-only not shipped (redis-py stays shipped RESP '
        'client), Actions whole-usage POC only, no server '
        'connected, production NOT_VERIFIED, zero self-built '
        'deleted',
        pinned_version=PINNED_VERSION)
