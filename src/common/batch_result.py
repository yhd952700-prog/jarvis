"""批量操作部分成功结果面后端规格（产品升级剩余项）。

界面规格：批量操作绝不只报「成功/失败」二值——部分成功必须明示
成功 N / 失败 M / 跳过 K，失败逐项带原因可重试，汇总文案与计数一致。
后端契约：任何批量结果必须带 total/succeeded/failed/skipped/items，
每项带 id/status(ok|error|skipped)/error(失败必填)/retryable；
status 汇总判定：全成 success、全败 failure、混合 partial、空 empty。
本模块是批处理形状判定唯一权威（batch-check 20261226）：条目/汇总/
文案/批量调用/批量 id 形状都在此判定，调用方不得 bool()/str() 强转。
不建第二套存储。
"""

from __future__ import annotations

import math

ITEM_STATUSES = ("ok", "error", "skipped")
MAX_BATCH_ITEMS = 10000
MAX_BATCH_CALLS = 1000


def _item_id(value):
    # exact type: evil int/str subclass eq/strip hooks never run
    if type(value) is int:
        return value
    if type(value) is str:
        text = value.strip()
        if text and len(text) <= 256 and "\n" not in text and "\r" not in text:
            return text
    raise ValueError("batch item id required")


def make_item(item_id, status, error=None, retryable=False):
    if type(status) is not str or status not in ITEM_STATUSES:
        raise ValueError("unknown batch item status")
    item_id = _item_id(item_id)
    if type(retryable) is not bool:
        raise ValueError("batch item retryable must be bool")
    if error is not None and type(error) is not str:
        raise ValueError("batch item error must be text")
    err = error.strip() if type(error) is str else None
    if err and len(err) > 2000:
        raise ValueError("batch item error too long")
    if status == "error" and not err:
        raise ValueError("failed batch item must carry error reason")
    return {
        "id": item_id,
        "status": status,
        "error": err if status == "error" else None,
        "retryable": retryable if status == "error" else False,
    }


def _status_for(counts, total):
    if total == 0:
        return "empty"
    if counts["ok"] == total:
        return "success"
    if counts["error"] == total:
        return "failure"
    return "partial"


def summarize(items):
    if type(items) not in (list, tuple) or len(items) > MAX_BATCH_ITEMS:
        raise ValueError("batch items must be a bounded list")
    cleaned = []
    seen = set()
    for item in items:
        if type(item) is not dict:
            raise ValueError("batch item must be an object")
        entry = make_item(
            item.get("id"), item.get("status"), item.get("error"), item.get("retryable", False)
        )
        if entry["id"] in seen:
            raise ValueError("duplicate batch item id")
        seen.add(entry["id"])
        cleaned.append(entry)
    counts = {s: sum(1 for i in cleaned if i["status"] == s) for s in ITEM_STATUSES}
    total = len(cleaned)
    return {
        "status": _status_for(counts, total),
        "total": total,
        "succeeded": counts["ok"],
        "failed": counts["error"],
        "skipped": counts["skipped"],
        "items": cleaned,
        "retryable_ids": [i["id"] for i in cleaned if i["retryable"]],
    }


def summary_text(result):
    """汇总文案与计数一致，部分成功绝不写成全成功。"""
    if type(result) is not dict:
        raise ValueError("batch result must be an object")
    counts = {}
    for key, status in (("succeeded", "ok"), ("failed", "error"), ("skipped", "skipped")):
        value = result.get(key)
        if type(value) is not int or value < 0:
            raise ValueError("batch result counts invalid")
        counts[status] = value
    total = result.get("total")
    if type(total) is not int or total != sum(counts.values()):
        raise ValueError("batch result total inconsistent")
    if type(result.get("status")) is not str or result.get("status") != _status_for(counts, total):
        raise ValueError("batch result status inconsistent")
    if total == 0:
        return "没有可操作的项目"
    parts = [f"成功 {counts['ok']}"]
    if counts["error"]:
        parts.append(f"失败 {counts['error']}")
    if counts["skipped"]:
        parts.append(f"跳过 {counts['skipped']}")
    return "，".join(parts) + f"（共 {total}）"


def batch_calls_or_raise(calls, stop_on_error=False, timeout=None):
    """批量工具调用先全判后执行：坏条目不得在副作用中途才崩。"""
    if type(stop_on_error) is not bool:
        raise ValueError("stop_on_error must be bool")
    if timeout is not None:
        if (
            type(timeout) not in (int, float)
            or not math.isfinite(timeout)
            or not 0 < timeout <= 3600
        ):
            raise ValueError("batch timeout invalid")
    if type(calls) not in (list, tuple) or len(calls) > MAX_BATCH_CALLS:
        raise ValueError("batch calls must be a bounded list")
    cleaned = []
    for call in calls:
        if type(call) not in (list, tuple) or len(call) != 2:
            raise ValueError("batch call must be (tool_name, params)")
        name, params = call
        if (
            type(name) is not str
            or not name.strip()
            or len(name.strip()) > 128
            or "\n" in name
            or "\r" in name
        ):
            raise ValueError("batch call tool name invalid")
        if type(params) is not dict or any(type(k) is not str or not k for k in params):
            raise ValueError("batch call params must be an object")
        cleaned.append((name.strip(), dict(params)))
    return cleaned


def batch_ids_or_raise(ids, *, limit=200):
    """批量 id 列表判定（网关批量面）：裸串不逐字拆、坏 id 先拒。"""
    if type(ids) not in (list, tuple) or type(limit) is not int or not 1 <= len(ids) <= limit:
        raise ValueError("batch ids must be a bounded list")
    return [_item_id(value) for value in ids]


# batch-check 2026-12-27: dual-engine image batch adapter
# envelope judgement delegates failure_value, no second copy.
def judged_batch_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_batch_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_batch_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def batch_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
