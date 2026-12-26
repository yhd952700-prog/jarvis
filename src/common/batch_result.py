"""批量操作部分成功结果面后端规格（产品升级剩余项）。

界面规格：批量操作绝不只报「成功/失败」二值——部分成功必须明示
成功 N / 失败 M / 跳过 K，失败逐项带原因可重试，汇总文案与计数一致。
后端契约：任何批量结果必须带 total/succeeded/failed/skipped/items，
每项带 id/status(ok|error|skipped)/error(失败必填)/retryable；
status 汇总判定：全成 success、全败 failure、混合 partial、空 empty。
本模块只定形状与判定，不建第二套存储。
"""
from __future__ import annotations

ITEM_STATUSES = ("ok", "error", "skipped")


def make_item(item_id, status, error=None, retryable=False):
    if status not in ITEM_STATUSES:
        raise ValueError(f"unknown batch item status: {status!r}")
    if item_id is None or str(item_id) == "":
        raise ValueError("batch item id required")
    err = str(error).strip() if error else None
    if status == "error" and not err:
        raise ValueError("failed batch item must carry error reason")
    return {"id": item_id, "status": status, "error": err if status == "error" else None,
            "retryable": bool(retryable) if status == "error" else False}


def summarize(items):
    items = list(items)
    counts = {s: sum(1 for i in items if i["status"] == s) for s in ITEM_STATUSES}
    total = len(items)
    if total == 0:
        status = "empty"
    elif counts["error"] == 0 and counts["skipped"] == 0:
        status = "success"
    elif counts["ok"] == 0 and counts["skipped"] == 0:
        status = "failure"
    else:
        status = "partial"
    return {"status": status, "total": total, "succeeded": counts["ok"],
            "failed": counts["error"], "skipped": counts["skipped"], "items": items,
            "retryable_ids": [i["id"] for i in items if i["retryable"]]}


def summary_text(result):
    """汇总文案与计数一致，部分成功绝不写成全成功。"""
    if result["status"] == "empty":
        return "没有可操作的项目"
    parts = [f"成功 {result['succeeded']}"]
    if result["failed"]:
        parts.append(f"失败 {result['failed']}")
    if result["skipped"]:
        parts.append(f"跳过 {result['skipped']}")
    return "，".join(parts) + f"（共 {result['total']}）"
