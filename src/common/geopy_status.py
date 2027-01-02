"""geopy status single exit (SBOM batch 33).

geopy 2.5.0 (geopy/geopy, MIT verbatim wheel LICENSE
Copyright (c) 2006-2018 geopy authors; hash-pinned
closure in packaging/ci-whiteboard-geo-poc-
requirements.txt) is proven whole offline in the batch
33 Actions POC (Point parse/format, geodesic +
great_circle cross-checked against shipped
geo_distance, units, Location, Nominatim constructed
without network, RateLimiter, bad coordinate
fail-closed). Division: shipped geo_distance
(GeographicLib) stays sole geodesic authority -- geopy
is a queue class-2 pinned preset only, not bundled, no
second distance authority, no live geocoding calls,
src zero geopy import. This exit only reports status;
it never runs geopy. Installing it and any wiring
needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["geopy_status"]


def geopy_status() -> Dict[str, Any]:
    return cli_tool_status(
        'geopy', 'MIT', '2.5.0', 'geopy',
        'status only; geocoding preset, geo_distance '
        'stays sole geodesic authority, no live geocoding, '
        'wiring needs QG/Hughes ruling')
