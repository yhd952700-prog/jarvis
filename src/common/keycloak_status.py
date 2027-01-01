"""Keycloak identity face single exit (SBOM winner batch 2).

Choose-one: Keycloak 26.8.4 (keycloak/keycloak, Apache-2.0
whole repo, CNCF incubating, no enterprise directory or paid
tier) wins the identity face; authentik (MIT core but
authentik/enterprise/ under its own licence, server+worker+
PostgreSQL, worker mounts the Docker socket) is the loser and
is not installed, design learned only (auth_value judged
step-up/flow-stage). Whole official usage: official image
quay.io/keycloak/keycloak digest pin, start-dev only in
the Actions POC (scripts/keycloak_poc.py, bootstrap admin
generated on the runner, OIDC discovery asserted); production
form is start + PostgreSQL + hostname/TLS behind Hughes
host/authority ruling. Jarvis has no owner login wall
(localhost + approval gates), so Keycloak is a second
identity authority until ruled in: status only, never
executed here, no realm/user connected. Zero self-built
deleted honestly: no self-built IdP existed to delete.
Real realm/login/SAML federation NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["IMAGE", "PINNED_VERSION", "keycloak_status"]

PINNED_VERSION = "26.8.4"
IMAGE = ("quay.io/keycloak/keycloak:26.8.4@sha256:"
         "d6fa62cdbf02f731d58ecc23d26dc90d3696a7bd839d6452189ad19b454bb165")


def keycloak_status() -> dict[str, Any]:
    # PATH probe only (docker presence); server never executed.
    return path_tool_status(
        'keycloak', 'Apache-2.0', ('docker',),
        'runs_keycloak',
        'status only; Apache-2.0 whole official image 26.8.4 '
        'digest pin, authentik loser not installed '
        '(enterprise directory), Actions start-dev OIDC POC '
        'only, no realm connected, real login NOT_VERIFIED, '
        'zero self-built deleted',
        pinned_version=PINNED_VERSION)
