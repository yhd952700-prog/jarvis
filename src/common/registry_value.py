"""注册表形状判定唯一权威（registry-check-b 20261226）。

版本注册表（plugins/version_registry）与迁移注册表
（upgrade/migration_registry）共用本判定：名称/id/摘要只认有界单行
文本，版本只认 packaging 可解析文本（语义相等即重复），分数/时刻
只认有限数，旗标只认真 bool（``"false"``/容器绝不真值读），
容器绝不 repr 骑行、绝不 unhashable 崩。通用文本/旗标判定委托
upgrade_value，分数有限判定委托 money_amount，不另立副本。
坏形状读 None 由调用方按各自错误口径拒绝（ValueError /
MigrationGateError），读面垃圾行跳过 fail-closed。
"""
from __future__ import annotations

import math
import ipaddress as _ipaddress
import re as _re
from typing import Any, Optional

from packaging.version import InvalidVersion, Version

from src.common.money_amount import finite_nonnegative
from src.common.upgrade_value import judged_flag, judged_required_text

_NAME_CAP = 200
_TEXT_CAP = 2000


def registry_name_or_none(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > _NAME_CAP or "\n" in text or "\r" in text:
        return None
    return text


def registry_text_or_none(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None or len(text) > _TEXT_CAP:
        return None
    return text


def registry_optional_text_or_none(value: Any) -> Optional[str]:
    """空串合法（无 forward_fix）；容器/超长读 None。"""
    if isinstance(value, str) and value == "":
        return ""
    return registry_text_or_none(value)


def version_or_none(value: Any) -> Optional[Version]:
    # version-check d: delegate shape judging to version_value
    # sole authority (secret/Cf/huge-segment rejection); this
    # module only wraps the judged text as a Version.
    from src.common.version_value import judged_version_text
    text = judged_version_text(value)
    if text is None:
        return None
    try:
        return Version(text)
    except InvalidVersion:
        return None


def version_text_or_none(value: Any) -> Optional[str]:
    from src.common.version_value import judged_version_text
    return judged_version_text(value)


def score_or_none(value: Any) -> Optional[float]:
    """None 原样合法由调用方区分；此处只判有限非负数。"""
    return finite_nonnegative(value)


def timestamp_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else None


def flag_or_none(value: Any) -> Optional[bool]:
    """只认真 bool；"false"/1/容器读 None（调用方拒绝，不静默读假）。"""
    if value is True or value is False:
        return value
    return None


__all__ = [
    "error_code_or_none", "flag_or_none", "http_status_or_none",
    "judged_registry_method", "judged_registry_params",
    "judged_registry_space", "registry_error_parts",
    "judged_flag", "registry_name_or_none",
    "registry_optional_text_or_none", "registry_text_or_none",
    "score_or_none", "timestamp_or_none", "version_or_none",
    "version_text_or_none",
    "egress_disclosed_in_or_none", "egress_host_or_none",
    "egress_is_loopback", "egress_personal_data_or_none",
    "egress_text_or_none",
    "capability_verdict_or_none", "judged_model_registry_params",
    "merge_verdict_or_none", "selected_verdict_or_none",
]


def error_code_or_none(value: Any) -> Optional[str]:
    """错误码只认有界单 token 文本（无空白/控制字符）。"""
    text = registry_name_or_none(value)
    if text is None or any(c.isspace() for c in text):
        return None
    return text


def http_status_or_none(value: Any) -> Optional[int]:
    """HTTP 状态只认真 int 100..599，bool/串/容器读 None。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100 <= value <= 599 else None


def judged_registry_space(value: Any) -> Optional[str]:
    """registry-check-e: bounded single-token envelope Space."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_registry_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_registry_params(value: Any,
                           max_items: int = 1000) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    if type(max_items) is not int or not 1 <= max_items <= 1000000:
        return None
    return failure_params_or_none(value, max_items=max_items)


def registry_error_parts(error: Any) -> dict:
    """Judged error parts; neutral registry label, no echo."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "registry field core refused"
    return parts


# --- egress registry (registry-check-f) ---------------------------------
# Host judgement for the outbound-host registry. Loopback itself is
# judged by the sole authority common.loopback; this only adds the
# egress-scan extras (unspecified address, *.localhost) after the host
# shape itself is judged, so lookalikes such as 127.evil.com can never
# read as loopback and slip past the unregistered-egress scan gate.


_HOST_LABEL = _re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_EGRESS_UNSPECIFIED = frozenset({"0.0.0.0", "::"})


def egress_host_or_none(value: Any) -> Optional[str]:
    """Exact bounded hostname/IP, normalised lower-case, else None.

    A single trailing dot and a single ``:port`` suffix are stripped;
    paths, userinfo, whitespace/control, containers and evil str
    subclasses (hooks never run) read None.
    """
    if type(value) is not str:
        return None
    text = value.strip().lower()
    if not text or len(text) > 259:
        return None
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    elif text.count(":") == 1:
        host, _, port = text.partition(":")
        if not port.isdigit() or not (0 < int(port) <= 65535):
            return None
        text = host
    if text.endswith("."):
        text = text[:-1]
    if not text or len(text) > 253:
        return None
    try:
        return str(_ipaddress.ip_address(text))
    except ValueError:
        pass
    labels = text.split(".")
    if any(not _HOST_LABEL.match(label) for label in labels):
        return None
    return text


def egress_is_loopback(value: Any) -> bool:
    """Judged loopback for egress scanning; garbage is not loopback."""
    host = egress_host_or_none(value)
    if host is None:
        return False
    if host in _EGRESS_UNSPECIFIED or host.endswith(".localhost"):
        return True
    from src.common.loopback import is_loopback_host
    return is_loopback_host(host)


def egress_text_or_none(value: Any) -> Optional[str]:
    """Bounded single-line exact text for egress entry fields."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > _TEXT_CAP or "\n" in text or "\r" in text:
        return None
    return text


def egress_personal_data_or_none(value: Any) -> Optional[str]:
    text = egress_text_or_none(value)
    if text is None or not text.startswith(("否", "是", "视配置")):
        return None
    return text


def egress_disclosed_in_or_none(value: Any) -> Optional[tuple]:
    """Tuple/list of bounded repo-relative paths; bare str reads None."""
    if type(value) not in (tuple, list) or len(value) > 32:
        return None
    out = []
    for item in value:
        text = egress_text_or_none(item)
        if text is None or text.startswith(("/", "\\")) \
                or ".." in text.replace("\\", "/").split("/"):
            return None
        out.append(text)
    return tuple(out)


# --- gateway model registry verdict refill (registry-check-g) -----------
# TS core is the judgement authority; Python only accepts the exact
# verdict shapes it emits, with indices/tokens reconciled against the
# staged facts. Garbage (negative/wrapping/duplicate/out-of-range
# indices, extra secret keys) reads None and the caller fails closed.

def _indices_or_none(value: Any, count: Any) -> Optional[list]:
    if type(count) is not int or count < 0 or count > 1000000:
        return None
    if type(value) is not list or len(value) > count:
        return None
    out = []
    for item in value:
        if type(item) is not int or not 0 <= item < count:
            return None
        if out and item <= out[-1]:
            return None
        out.append(item)
    return out


def selected_verdict_or_none(verdict: Any, present: Any) -> Optional[list]:
    """select_index verdict: exact keys, selected only present rows."""
    if type(present) is not list or len(present) > 1000000:
        return None
    if any(type(p) is not bool for p in present):
        return None
    if type(verdict) is not dict or set(verdict) != {"selected"}:
        return None
    selected = _indices_or_none(verdict["selected"], len(present))
    if selected is None:
        return None
    if any(not present[i] for i in selected):
        return None
    return selected


def capability_verdict_or_none(verdict: Any, count: Any) -> Optional[dict]:
    """find_capability verdict: exact keys, bounded error index."""
    if type(verdict) is not dict or set(verdict) != {
            "compare_error_index", "selected"}:
        return None
    selected = _indices_or_none(verdict["selected"], count)
    error = verdict["compare_error_index"]
    if selected is None or type(error) is not int:
        return None
    if error == -1:
        return {"compare_error_index": -1, "selected": selected}
    if type(count) is int and 0 <= error < count and not selected:
        return {"compare_error_index": error, "selected": []}
    return None


def merge_verdict_or_none(verdict: Any, *, id_tokens: Any,
                          label_tokens: Any,
                          item_count: Any) -> Optional[dict]:
    """merge verdict: exact keys, tokens reconciled with staged facts."""
    if type(verdict) is not dict or set(verdict) != {
            "merged", "by_provider", "by_status", "group_error_item"}:
        return None
    if type(id_tokens) not in (set, frozenset) \
            or type(label_tokens) not in (set, frozenset) \
            or type(item_count) is not int or item_count < 0:
        return None
    merged_raw = verdict["merged"]
    if type(merged_raw) is not list or len(merged_raw) > len(id_tokens):
        return None
    merged, seen = [], set()
    for entry in merged_raw:
        if type(entry) is not dict or set(entry) != {
                "id_token", "item_index"}:
            return None
        token, index = entry["id_token"], entry["item_index"]
        if type(token) is not int or token not in id_tokens \
                or token in seen or type(index) is not int \
                or not 0 <= index < item_count:
            return None
        seen.add(token)
        merged.append({"id_token": token, "item_index": index})
    groups = {}
    for key in ("by_provider", "by_status"):
        raw = verdict[key]
        if type(raw) is not list or len(raw) > len(label_tokens):
            return None
        out, group_seen = [], set()
        for group in raw:
            if type(group) is not dict or set(group) != {"token", "ids"}:
                return None
            token = group["token"]
            if type(token) is not int or token not in label_tokens \
                    or token in group_seen:
                return None
            ids = group["ids"]
            if type(ids) is not list or len(ids) > len(seen) \
                    or any(type(i) is not int or i not in seen
                           for i in ids) \
                    or len(set(ids)) != len(ids):
                return None
            group_seen.add(token)
            out.append({"token": token, "ids": list(ids)})
        groups[key] = out
    error = verdict["group_error_item"]
    if type(error) is not int or not (
            error == -1 or 0 <= error < item_count):
        return None
    if error != -1 and (groups["by_provider"] or groups["by_status"]):
        return None
    return {"merged": merged, "by_provider": groups["by_provider"],
            "by_status": groups["by_status"],
            "group_error_item": error}


def _token_or_none(value: Any) -> Optional[int]:
    return value if type(value) is int and 0 <= value <= 1000000000 \
        else None


def _bool_list_or_none(value: Any, cap: int = 100000) -> Optional[list]:
    if type(value) is not list or len(value) > cap:
        return None
    if any(type(item) is not bool for item in value):
        return None
    return list(value)


def _num_fact_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    kind = value.get("kind")
    if kind == "finite" and set(value) == {"kind", "value"}:
        number = value["value"]
        if type(number) in (int, float) and math.isfinite(number):
            return {"kind": "finite", "value": number}
        return None
    if kind in ("nan", "other") and set(value) == {"kind"}:
        return {"kind": kind}
    if kind == "inf" and set(value) == {"kind", "sign"} \
            and value["sign"] in (1, -1) \
            and type(value["sign"]) is int:
        return {"kind": "inf", "sign": value["sign"]}
    return None


def judged_model_registry_params(method: Any,
                                 params: Any) -> Optional[dict]:
    """Exact typed-fact params for the model-registry TS core.

    No free text crosses IPC, so secret-named generic cleaning must
    not drop the opaque ``*_token`` fact keys; instead every field
    is judged to its exact typed shape and anything else reads None.
    """
    if type(params) is not dict:
        return None
    if method == "select_index":
        if set(params) != {"present"}:
            return None
        present = _bool_list_or_none(params["present"])
        return {"present": present} if present is not None else None
    if method == "find_capability":
        if set(params) != {"matches", "entries", "min", "max"}:
            return None
        matches = _bool_list_or_none(params["matches"], 5)
        if matches is None or len(matches) != 5:
            return None
        raw_entries = params["entries"]
        if type(raw_entries) is not list or len(raw_entries) > 100000:
            return None
        entries = []
        for raw in raw_entries:
            if type(raw) is not dict or set(raw) != {
                    "supports", "context", "min_cmp", "max_cmp"}:
                return None
            supports = _bool_list_or_none(raw["supports"], 5)
            context = _num_fact_or_none(raw["context"])
            if supports is None or len(supports) != 5 \
                    or context is None:
                return None
            entry = {"supports": supports, "context": context}
            for key, flag in (("min_cmp", "lt"), ("max_cmp", "gt")):
                cmp_raw = raw[key]
                if cmp_raw is None:
                    entry[key] = None
                elif type(cmp_raw) is dict and set(cmp_raw) == {
                        flag, "error"} and type(
                        cmp_raw[flag]) is bool and type(
                        cmp_raw["error"]) is bool:
                    entry[key] = {flag: cmp_raw[flag],
                                  "error": cmp_raw["error"]}
                else:
                    return None
            entries.append(entry)
        bounds = {}
        for key in ("min", "max"):
            if params[key] is None:
                bounds[key] = None
            else:
                bounds[key] = _num_fact_or_none(params[key])
                if bounds[key] is None:
                    return None
        return {"matches": matches, "entries": entries, **bounds}
    if method == "merge":
        if set(params) != {"disk_mode", "disk", "deleted",
                           "memory", "items"}:
            return None
        if params["disk_mode"] not in ("none", "dict", "list"):
            return None

        def entries(raw):
            if type(raw) is not list or len(raw) > 100000:
                return None
            out = []
            for item in raw:
                if type(item) is not dict or set(item) != {
                        "id_token", "item_index", "included"}:
                    return None
                id_token = _token_or_none(item["id_token"])
                item_index = _token_or_none(item["item_index"])
                if id_token is None or item_index is None \
                        or type(item["included"]) is not bool:
                    return None
                out.append({"id_token": id_token,
                            "item_index": item_index,
                            "included": item["included"]})
            return out

        disk = entries(params["disk"])
        memory = entries(params["memory"])
        deleted_raw = params["deleted"]
        if disk is None or memory is None \
                or type(deleted_raw) is not list \
                or len(deleted_raw) > 100000:
            return None
        deleted = [_token_or_none(v) for v in deleted_raw]
        if any(v is None for v in deleted):
            return None
        raw_items = params["items"]
        if type(raw_items) is not list or len(raw_items) > 100000:
            return None
        items = []
        for raw in raw_items:
            if type(raw) is not dict or set(raw) != {
                    "provider_token", "provider_truthy",
                    "status_token", "status_truthy", "item_error"}:
                return None
            item = {}
            for key in ("provider_token", "status_token"):
                if raw[key] is None:
                    item[key] = None
                else:
                    item[key] = _token_or_none(raw[key])
                    if item[key] is None:
                        return None
            for key in ("provider_truthy", "status_truthy",
                        "item_error"):
                if type(raw[key]) is not bool:
                    return None
                item[key] = raw[key]
            items.append(item)
        return {"disk_mode": params["disk_mode"], "disk": disk,
                "deleted": deleted, "memory": memory, "items": items}
    return None
