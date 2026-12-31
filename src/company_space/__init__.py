"""Company / Space package.

Exports are lazy (PEP 562): importing a submodule such as
``src.company_space.roles`` (zero-dependency role vocabulary) must
not eagerly import ``.store``, because ``src.common.member_value``
imports the role vocabulary while ``.store`` imports
``member_value`` back -- eager package init made that a circular
import (``member_row_out`` from partially initialized
``member_value``) whenever ``member_value`` was imported first.
Attribute access (``from src.company_space import X``) resolves
exactly the same names as before, on first use.
"""
from __future__ import annotations

import importlib
from typing import Any

_LAZY_EXPORTS = {
    "MemberPolicyError": ".member_policy",
    "validate_company_delete": ".member_policy",
    "validate_member_grant": ".member_policy",
    "validate_member_removal": ".member_policy",
    "LEGACY_SPACE_ASSIGNABLE_ROLES": ".roles",
    "ROLE_ADMIN": ".roles",
    "ROLE_MEMBER": ".roles",
    "ROLE_OWNER": ".roles",
    "ROLE_VIEWER": ".roles",
    "SPACE_ADMIN_ROLES": ".roles",
    "SPACE_ROLES": ".roles",
    "SPACE_WRITE_ROLES": ".roles",
    "CompanySpaceStore": ".store",
    "DuplicateCompanyName": ".store",
    "OFFICE_TEMPLATES": ".store",
    "IsolationError": ".store",
    "JARVIS_AGENT_ID": ".store",
    "SpaceContext": ".store",
    "get_company_space_store": ".store",
    "_reset_company_space_store": ".store",
    "resolve_bot_space": ".store",
    "resolve_space_context": ".store",
    "bot_space_map_if_exists": ".store",
    "assert_ownership_space_exists": ".store",
    "company_space_store_if_exists": ".store",
    "is_space_member": ".store",
}


def __getattr__(name: str) -> Any:
    module_name = _LAZY_EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(module_name, __name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS))


__all__ = ["CompanySpaceStore", "DuplicateCompanyName", "IsolationError",
           "JARVIS_AGENT_ID", "SPACE_ROLES", "SPACE_ADMIN_ROLES",
           "SPACE_WRITE_ROLES", "LEGACY_SPACE_ASSIGNABLE_ROLES",
           "ROLE_OWNER", "ROLE_ADMIN", "ROLE_MEMBER", "ROLE_VIEWER",
           "SpaceContext", "get_company_space_store",
           "_reset_company_space_store", "resolve_bot_space",
           "resolve_space_context", "bot_space_map_if_exists",
           "assert_ownership_space_exists", "company_space_store_if_exists",
           "is_space_member", "OFFICE_TEMPLATES",
           "MemberPolicyError",
           "validate_company_delete", "validate_member_grant",
           "validate_member_removal"]
