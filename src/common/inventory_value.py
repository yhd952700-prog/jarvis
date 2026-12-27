"""Sole authority for inventory shapes (inventory-check 20261227).

Residual surface: PCI CDE component inventory (add/get/list/remove/
summary). Shopify/dataguard inventory already judged by tally_value;
plugin/migration/diagnostics inventory already judged elsewhere.
Generic text/flag/enum judgement delegates to compliance_value;
IP shape uses stdlib ipaddress. Garbage never rides as repr/secret,
"false" never reads true, tampered rows never crash or inflate.
"""
from __future__ import annotations

import ipaddress
from typing import Any, Optional

from src.common.compliance_value import (
    compliance_enum, compliance_flag, compliance_id,
    compliance_optional_text, compliance_text,
)
from src.common.memory_value import judged_text_or_none


def inventory_name(value: Any) -> str:
    return compliance_text(value, "inventory name")


def inventory_ip(value: Any) -> str:
    text = judged_text_or_none(value)
    if text is None:
        raise ValueError("invalid inventory ip_address")
    try:
        return str(ipaddress.ip_address(text.strip()))
    except ValueError:
        raise ValueError("invalid inventory ip_address") from None


def inventory_type(value: Any, enum_cls: Any) -> Any:
    return compliance_enum(value, enum_cls, "inventory component_type")


def inventory_flag(value: Any) -> bool:
    """Write-side flag: true bool only, garbage refused."""
    if not isinstance(value, bool):
        raise ValueError("invalid inventory flag")
    return value


def inventory_filter_flag(value: Any) -> bool:
    """Read-side filter: only exactly True filters."""
    return compliance_flag(value)


def inventory_zone(value: Any) -> str:
    return compliance_optional_text(value, "network_zone") or "cde"


def inventory_optional_text(value: Any, what: str) -> str:
    return compliance_optional_text(value, what)


def inventory_id(value: Any) -> Optional[str]:
    return compliance_id(value)


def valid_inventory_row(row: Any, enum_cls: Any) -> bool:
    """Tampered-row check for list/summary: real judged fields only."""
    return (
        judged_text_or_none(getattr(row, "name", None)) is not None
        and isinstance(getattr(row, "component_type", None), enum_cls)
        and _ip_ok(getattr(row, "ip_address", None))
        and isinstance(getattr(row, "in_cde", None), bool)
        and isinstance(getattr(row, "in_scope", None), bool)
        and judged_text_or_none(getattr(row, "network_zone", None)) is not None
    )


def _ip_ok(value: Any) -> bool:
    try:
        inventory_ip(value)
        return True
    except ValueError:
        return False
