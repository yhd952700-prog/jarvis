"""trade-website entrypoint: audit.

Chain: read product-page snapshots (title / price / featured image)
-> check against the 24-product table -> change list.

Read-only: this script only compares data it is given and outputs a
change list. It never touches the live site; applying the list is a
separate, human-approved step (WordPress admin or REST with approval).

Table facts (MEMORY.md:26-28, Hughes 2026-11-17):
- 24 priced sellable SKUs in LIUHAO-封顶24款总产品表.xlsx, 24/24 ready.
- Site: 30 front showcase posts + 24 priced SKUs + longtail pages;
  published product posts 86 (30 front + 56 longtail).
- Featured images 1920x1280 horizontal (3:2).
- Acceptance: page by page, link by link, price by price against the
  24-table. 24/24 prices match the table (last check 2026-11-22).

Pure stdlib. No network, no file writes.
"""

from __future__ import annotations

import json
import os
import sys
from decimal import Decimal, InvalidOperation

SKILL = "trade-website"
VERSION = "1.0.0"

IMAGE_W = 1920
IMAGE_H = 1280


def _price(value) -> Decimal | None:
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if price < 0:
        return None
    return price.quantize(Decimal("0.01"))


def audit_pages(table, pages) -> dict:
    by_sku = {}
    unknown_pages = []
    for page in pages:
        sku = str(page.get("sku") or "").strip()
        if not sku:
            unknown_pages.append(
                {"url": str(page.get("url") or ""),
                 "note": "页面无 SKU，无法对应 24 表；人工确认是否为长尾页。"})
            continue
        by_sku.setdefault(sku, page)
    mismatches = []
    missing_pages = []
    matched = 0
    for row in table:
        sku = str(row.get("sku") or "").strip()
        name = str(row.get("name") or "").strip()
        table_price = _price(row.get("price_usd"))
        page = by_sku.get(sku)
        if page is None:
            missing_pages.append(
                {"sku": sku, "name": name,
                 "action": "补上产品页（标题/价格/主图按 24 表建）。"})
            continue
        issues = 0
        page_price = _price(page.get("price_usd"))
        if table_price is None:
            mismatches.append(
                {"sku": sku, "field": "price",
                 "page_value": str(page.get("price_usd")),
                 "table_value": str(row.get("price_usd")),
                 "action": "24 表价格无效，先修正总表再核对。"})
            issues += 1
        elif page_price is None:
            mismatches.append(
                {"sku": sku, "field": "price",
                 "page_value": str(page.get("price_usd")),
                 "table_value": str(table_price),
                 "action": f"页面价格不是数字，改为 ${table_price}。"})
            issues += 1
        elif page_price != table_price:
            mismatches.append(
                {"sku": sku, "field": "price",
                 "page_value": str(page_price),
                 "table_value": str(table_price),
                 "action": f"把页面价格改为 ${table_price}。"})
            issues += 1
        title = str(page.get("title") or "")
        if name and name.lower() not in title.lower():
            mismatches.append(
                {"sku": sku, "field": "title",
                 "page_value": title,
                 "table_value": name,
                 "action": "修正标题，须包含产品名。"})
            issues += 1
        image_w = page.get("image_w")
        image_h = page.get("image_h")
        if image_w is not None or image_h is not None:
            try:
                w, h = int(image_w), int(image_h)
            except (TypeError, ValueError):
                w, h = -1, -1
            if (w, h) != (IMAGE_W, IMAGE_H):
                mismatches.append(
                    {"sku": sku, "field": "featured_image",
                     "page_value": f"{image_w}x{image_h}",
                     "table_value": f"{IMAGE_W}x{IMAGE_H}",
                     "action": f"主图改 {IMAGE_W}x{IMAGE_H} 横图（3:2）。"})
                issues += 1
        if issues == 0:
            matched += 1
    for page in pages:
        sku = str(page.get("sku") or "").strip()
        if sku and sku not in {str(r.get("sku") or "").strip() for r in table}:
            unknown_pages.append(
                {"sku": sku, "url": str(page.get("url") or ""),
                 "note": "不在 24 表内；如为长尾页则不在本次核对范围。"})
    return {
        "skill": SKILL,
        "version": VERSION,
        "checked": len(table),
        "matched": matched,
        "mismatches": mismatches,
        "missing_pages": missing_pages,
        "unknown_pages": unknown_pages,
        "summary": (
            f"24 表 {len(table)} 款：{matched} 款一致，"
            f"{len(mismatches)} 项待改，{len(missing_pages)} 款缺页，"
            f"{len(unknown_pages)} 页不在表内。"
        ),
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "failed", "error": f"参数不是合法 JSON：{exc}"},
                         ensure_ascii=False))
        return 1
    table = params.get("table")
    pages = params.get("pages")
    if not isinstance(table, list) or not table:
        print(json.dumps({"status": "failed", "error": "table 须为非空列表。"},
                         ensure_ascii=False))
        return 1
    if not isinstance(pages, list):
        print(json.dumps({"status": "failed", "error": "pages 须为列表。"},
                         ensure_ascii=False))
        return 1
    result = audit_pages(table, pages)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
