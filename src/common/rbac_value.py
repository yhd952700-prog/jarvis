"""RBAC shape judgement (rbac check 2026-12-26).

Single authority for the RBAC faces not owned elsewhere: scope
tiers L0-L7 and ceilings, ABAC condition evaluation, and Casbin
required-role / role-vocabulary judgement.  Role grants stay with
``grant_value``, membership rows with ``member_value``, principal
names with ``principal_names``.

Before this, the scope level table was built by enumerating a
frozenset, so the L0-L7 order was hash-scrambled per process: a
principal capped at L1 could be allowed at L7 and denied at L0.
ABAC checks ignored both the engine lifecycle and the scope
ceiling, missing attributes satisfied eq/ne conditions, garbage
permissions crashed the combined decision, a Casbin required-role
list naming only unknown roles widened to "any member", and the
Casbin enforcer cache fingerprint ignored the role vocabulary.
Abac check 2026-12-26: policy-kernel comparisons also live here
(``abac_compare``) -- substring ``contains`` satisfied capability
rules, ``not_in`` against garbage read True, invalid regex crashed
evaluation, and bool/inf compared as numbers.
"""
from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from .grant_value import grant_id_or_none
from .policy_value import finite_number_or_none, int_in_range_or_default
from .schema_value import catastrophic_pattern

SCOPE_TIERS: Tuple[str, ...] = tuple(f"L{i}" for i in range(8))
_SCOPE_LEVEL = {tier: i for i, tier in enumerate(SCOPE_TIERS)}
MAX_RBAC_ITEMS = 1000
MAX_ATTR_CHARS = 4096

__all__ = [
    "MAX_ATTR_CHARS", "MAX_RBAC_ITEMS", "SCOPE_TIERS",
    "abac_compare", "attr_value_or_none", "condition_holds",
    "precedence_or_none", "required_roles_or_none",
    "roles_or_none", "scope_level_or_none", "scope_or_none",
    "scope_within_ceiling",
]

POLICY_OPERATORS = frozenset({
    "eq", "neq", "gt", "gte", "lt", "lte", "in", "not_in",
    "contains", "regex", "exists", "not_exists",
})


def scope_or_none(value: Any) -> Optional[str]:
    """Exact L0-L7 tier text, else None (never stripped/coerced)."""
    return value if type(value) is str and value in _SCOPE_LEVEL \
        else None


def scope_level_or_none(value: Any) -> Optional[int]:
    tier = scope_or_none(value)
    return _SCOPE_LEVEL[tier] if tier is not None else None


def scope_within_ceiling(request: Any, ceiling: Any) -> bool:
    """True iff both are tiers and request level <= ceiling level."""
    req = scope_level_or_none(request)
    cap = scope_level_or_none(ceiling)
    return req is not None and cap is not None and req <= cap


def attr_value_or_none(value: Any, allow_list: bool = True) -> Optional[Any]:
    """ABAC attribute/condition value: bounded JSON scalar or list.

    ``None`` is the refusal marker (a stored None attribute is
    indistinguishable from missing and never satisfies a rule).
    Booleans stay booleans; numbers must be finite; containers
    other than a bounded list/tuple of scalars are refused.
    """
    if type(value) is bool:
        return value
    if type(value) in (int, float):
        return value if finite_number_or_none(value) is not None else None
    if type(value) is str:
        return value if len(value) <= MAX_ATTR_CHARS else None
    if allow_list is True and type(value) in (list, tuple) and len(value) <= 256:
        # A container item is refused outright below, so never
        # recurse into it -- a 3000-deep nested list crashed
        # RecursionError before the refusal (a25).
        if any(type(item) in (list, tuple) for item in value):
            return None
        judged = [attr_value_or_none(item) for item in value]
        if any(item is None or type(item) is list
               for item in judged):
            return None
        return judged
    return None


def _strict_equal(actual: Any, expected: Any) -> bool:
    if type(actual) not in (bool, int, float, str) \
            or type(expected) not in (bool, int, float, str):
        return False
    if type(actual) is bool or type(expected) is bool:
        return type(actual) is type(expected) and actual == expected
    if type(actual) in (int, float) \
            and type(expected) in (int, float):
        left = finite_number_or_none(actual)
        right = finite_number_or_none(expected)
        return left is not None and right is not None and left == right
    return type(actual) is type(expected) and actual == expected


def condition_holds(actual: Any, operator: Any, expected: Any) -> bool:
    """ABAC condition: missing/garbage evidence never satisfies.

    ``actual is None`` (absent attribute) fails every operator,
    including eq against None and ne against anything.  Ordering
    compares finite non-bool numbers with numbers and strings with
    strings; anything else (list repr, bool-as-1) fails closed.
    """
    if actual is None or type(operator) is not str:
        return False
    actual = attr_value_or_none(actual, allow_list=False)
    expected = attr_value_or_none(expected)
    if actual is None or expected is None:
        return False
    if operator == "eq":
        return _strict_equal(actual, expected)
    if operator == "ne":
        return not _strict_equal(actual, expected)
    if operator in ("gt", "lt"):
        if type(actual) is bool or type(expected) is bool:
            return False
        if type(actual) in (int, float) \
                and type(expected) in (int, float):
            left, right = float(actual), float(expected)
        elif type(actual) is str and type(expected) is str:
            left, right = actual, expected
        else:
            return False
        return left > right if operator == "gt" else left < right
    if operator in ("in_set", "not_in_set"):
        if type(expected) is list:
            found = any(_strict_equal(actual, item)
                        for item in expected)
        else:
            found = _strict_equal(actual, expected)
        return found if operator == "in_set" else not found
    return False


def roles_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Role vocabulary: bounded tuple/list of single-line names."""
    if type(value) is str:
        value = (value,)
    if type(value) not in (list, tuple) \
            or not value or len(value) > 64:
        return None
    judged: List[str] = []
    for item in value:
        role = grant_id_or_none(item)
        if role is None:
            return None
        if role not in judged:
            judged.append(role)
    return tuple(judged)


def required_roles_or_none(
        value: Any, roles: Any) -> Optional[Tuple[str, ...]]:
    """Required roles against the vocabulary.

    ``None``/empty means "any member" (``()``).  A bare string is
    ONE role.  Anything specified but not in the vocabulary --
    including a list naming only unknown roles -- is refused
    (``None``), never widened to any-member.
    """
    vocab = roles_or_none(roles)
    if vocab is None:
        return None
    if value is None:
        return ()
    if type(value) is str:
        value = (value,)
    if type(value) in (set, frozenset):
        value = tuple(value)
    if type(value) not in (list, tuple) \
            or len(value) > MAX_RBAC_ITEMS:
        return None
    if not value:
        return ()
    judged: List[str] = []
    for item in value:
        role = grant_id_or_none(item)
        if role is None or role not in vocab:
            return None
        if role not in judged:
            judged.append(role)
    return tuple(judged)


def precedence_or_none(value: Any) -> Optional[int]:
    """Rule precedence: strict bounded int, never bool/str/float."""
    return int_in_range_or_default(value, -100000, 100000, None)


def _strict_value_equal(actual: Any, expected: Any) -> bool:
    """Strict equality incl. bounded lists, element by element."""
    if type(actual) in (list, tuple) \
            or type(expected) in (list, tuple):
        if type(actual) not in (list, tuple) \
                or type(expected) not in (list, tuple) \
                or len(actual) > 256 or len(expected) > 256 \
                or len(actual) != len(expected):
            return False
        return all(
            attr_value_or_none(a, allow_list=False) is not None
            and attr_value_or_none(b, allow_list=False) is not None
            and _strict_equal(a, b)
            for a, b in zip(actual, expected))
    if attr_value_or_none(actual, allow_list=False) is None \
            or attr_value_or_none(expected, allow_list=False) is None:
        return False
    return _strict_equal(actual, expected)


def _collection_or_none(value: Any) -> Optional[list]:
    if type(value) not in (list, tuple, set, frozenset) \
            or len(value) > 256:
        return None
    items = list(value)
    if any(attr_value_or_none(item, allow_list=False) is None
           for item in items):
        return None
    return items


def abac_compare(actual: Any, operator: Any, expected: Any) -> bool:
    """Policy-kernel ABAC comparison (abac check 2026-12-26).

    Missing/garbage evidence never satisfies: bool is not 1,
    non-finite numbers never compare, ``not_in`` against a garbage
    collection is False (not True), ``contains`` is strict list
    membership only (never substring or dict-key), and ``regex``
    only matches bounded strings with a bounded valid pattern
    (never repr, never raises).
    """
    if type(operator) is not str or operator not in POLICY_OPERATORS:
        return False
    if operator in ("exists", "not_exists"):
        present = actual is not None
        return present if operator == "exists" else not present
    if actual is None or expected is None:
        return False
    if operator == "eq":
        return _strict_value_equal(actual, expected)
    if operator == "neq":
        if attr_value_or_none(actual, allow_list=False) is None \
                or attr_value_or_none(expected, allow_list=False) is None:
            return False
        return not _strict_equal(actual, expected)
    if operator in ("gt", "gte", "lt", "lte"):
        if type(actual) is bool or type(expected) is bool:
            return False
        if type(actual) in (int, float) \
                and type(expected) in (int, float):
            left = finite_number_or_none(actual)
            right = finite_number_or_none(expected)
            if left is None or right is None:
                return False
        elif type(actual) is str and type(expected) is str \
                and len(actual) <= MAX_ATTR_CHARS \
                and len(expected) <= MAX_ATTR_CHARS:
            left, right = actual, expected
        else:
            return False
        return {"gt": left > right, "gte": left >= right,
                "lt": left < right, "lte": left <= right}[operator]
    if operator in ("in", "not_in"):
        items = _collection_or_none(expected)
        if items is None \
                or attr_value_or_none(actual, allow_list=False) is None:
            return False
        found = any(_strict_equal(actual, item) for item in items)
        return found if operator == "in" else not found
    if operator == "contains":
        items = _collection_or_none(actual)
        if items is None \
                or attr_value_or_none(expected, allow_list=False) is None:
            return False
        return any(_strict_equal(expected, item) for item in items)
    # regex
    if type(actual) is not str or type(expected) is not str \
            or len(actual) > MAX_ATTR_CHARS or len(expected) > 512 \
            or catastrophic_pattern(expected):
        return False
    try:
        return re.match(expected, actual) is not None
    except re.error:
        return False
