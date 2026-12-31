"""GitHub adapter shape judgement sole authority (github-check).

Exact types only (evil subclass hooks never run), bounded text, no
secret echo. Write payloads judged before any request; API response
shapes cleaned, garbage reads empty/zero/False, never crash/repr.
"""
from __future__ import annotations
from .enum_value import canonical_enum_or_none
from urllib.parse import urlsplit
from src.common.redaction import redact_secrets
from src.common.policy_value import true_bool
from src.common.policy_value import exact_bool_or_none
from src.common.policy_value import mapping_or_empty as _mapping_or_empty
as_dict = _mapping_or_empty  # sole authority: policy_value.mapping_or_empty (ci-other-cluster-a21)


def text(value, maximum=2000, *, allow_newline=False):
    if type(value) is not str or type(maximum) is not int \
            or maximum < 0 or len(value) > maximum:
        return ""
    if any(ord(c) < 32 and not (allow_newline is True and c in "\n\t\r") for c in value):
        return ""
    return value


def req_text(value, what, maximum=2000, *, allow_newline=False):
    out = text(value, maximum, allow_newline=allow_newline)
    if not out:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return out


def opt_text(value, what, maximum=2000, *, allow_newline=False):
    if value is None:
        return None
    if type(maximum) is not int or maximum < 0:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    if type(value) is not str or len(value) > maximum or any(
            ord(c) < 32 and not (allow_newline is True
                                 and c in "\n\t\r") for c in value):
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return value


def flag(value, what):
    if type(value) is not bool:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return value


parsed_flag = true_bool  # sole authority (ci-other-cluster-a18)


parsed_opt_flag = exact_bool_or_none  # sole authority (ci-other-cluster-a18)


def count(value):
    return value if type(value) is int and 0 <= value <= 10**12 else 0


def req_int(value, what, minimum=1):
    if type(value) is not int or type(minimum) is not int \
            or not minimum <= value <= 10**12:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return value


def str_list(value, what, maximum=100):
    if value is None:
        return None
    if type(value) is not list or type(maximum) is not int \
            or len(value) > maximum:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return [req_text(v, what, 200) for v in value]


def enum_value(value, allowed, what):
    raw = canonical_enum_or_none(value, allowed)
    if raw is None:
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return raw


def choice(value, allowed, what):
    if type(value) is not str \
            or type(allowed) not in (list, tuple, set, frozenset) \
            or not any(type(item) is str and item == value
                       for item in allowed):
        raise ValueError(
            f"invalid {what if type(what) is str and what else 'value'}")
    return value


def https_base(value):
    raw = text(value, 500)
    try:
        p = urlsplit(raw)
        port = p.port
    except ValueError:
        raise ValueError("invalid github base_url") from None
    if (p.scheme != "https" or not p.hostname or p.username or p.password
            or p.query or p.fragment or port not in (None, 443)):
        raise ValueError("invalid github base_url")
    return raw




def as_list(value, maximum=1000):
    return value[:maximum] if type(value) is list else []


def nested_text(data, key, field, maximum=500):
    if type(key) is not str or type(field) is not str:
        return ""
    return text(as_dict(as_dict(data).get(key)).get(field), maximum)


def names(data, key, field):
    if type(key) is not str or type(field) is not str:
        return []
    out = []
    for item in as_list(as_dict(data).get(key), 100):
        name = text(as_dict(item).get(field), 200)
        if name:
            out.append(name)
    return out


def _shape(value, depth=0):
    if depth > 6:
        return None
    if type(value) is dict:
        return {text(k, 200): _shape(v, depth + 1)
                for k, v in list(value.items())[:200] if text(k, 200)}
    if type(value) is list:
        return [_shape(v, depth + 1) for v in value[:200]]
    if type(value) is str:
        return text(value, 2000, allow_newline=True)
    if type(value) in (int, float, bool) or value is None:
        return value if type(value) is not float or value == value and abs(value) != float("inf") else None
    return None


def extra(data):
    if type(data) is not dict:
        return {}
    try:
        cleaned = redact_secrets(_shape(data))
    except Exception:
        return {}
    return cleaned if type(cleaned) is dict else {}


def header_int(value):
    if type(value) is not str or not value.isdecimal() or len(value) > 15:
        return None
    return int(value)


def repo_from_url(value):
    raw = text(value, 500)
    prefix = "https://api.github.com/repos/"
    if not raw.startswith(prefix):
        return ""
    rest = raw[len(prefix):].strip("/")
    parts = rest.split("/")
    return rest if len(parts) == 2 and all(parts) else ""
