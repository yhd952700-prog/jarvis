"""trade-social entrypoint: draft.

Chain: given one product -> per-platform publish copy for the five
platforms + inquiry reply points.

Copy only: this script only produces text. It never publishes and
never sends a message; publishing / replying is a separate,
human-approved step through the connected accounts.

Copy rules (MEMORY.md:19/27/64, Hughes 2026-11-17):
- Captions / voiceover are ENGLISH ONLY (global B2B buyers; Chinese
  subtitles would signal "not for you"). Traditional Chinese appears
  only as the brand signature, never in copy. The script rejects any
  input containing CJK characters in the copy fields so a Chinese
  hook can never slip into an English caption.
- Unified contact points, always — injected from the environment
  (JARVIS_TRADE_WHATSAPP / JARVIS_TRADE_EMAIL / JARVIS_TRADE_SITE);
  real values never live in the repo, placeholders when unset.
- Small-order policy: orders <$500 choose $50 handling or free weekly
  consolidation; <$100 sample only (fee deductible from first bulk
  order); small buyers pay in full before shipment, no credit.
- Negotiation floor: ~25% full-cost net margin, never below. Breaking
  the floor, contracts, credit terms, or payment-method changes must
  be escalated to Hughes.

The hook line and benefit come from the caller (e.g. the ledger /
brief) — the script assembles and formats, it never invents product
claims.

Pure stdlib. No network, no file writes.
"""

from __future__ import annotations

import json
import os
import re
import sys

SKILL = "trade-social"
VERSION = "1.0.0"

PLATFORMS = ("LinkedIn", "Instagram", "Facebook", "TikTok", "YouTube")
# Contact points come from the environment; placeholders when unset
# so public copy never ships a real number/address from the repo.
WHATSAPP_ENV = "JARVIS_TRADE_WHATSAPP"
EMAIL_ENV = "JARVIS_TRADE_EMAIL"
SITE_ENV = "JARVIS_TRADE_SITE"
WHATSAPP_PLACEHOLDER = "<your-whatsapp-number>"
EMAIL_PLACEHOLDER = "you@example.com"
SITE_PLACEHOLDER = "example.com"


def _contact() -> tuple:
    """(whatsapp, email, site) from env, placeholder when unset."""
    return (
        os.environ.get(WHATSAPP_ENV, "").strip() or WHATSAPP_PLACEHOLDER,
        os.environ.get(EMAIL_ENV, "").strip() or EMAIL_PLACEHOLDER,
        os.environ.get(SITE_ENV, "").strip() or SITE_PLACEHOLDER,
    )

_CJK_RE = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff]")

REPLY_POINTS = [
    "Price: EXW ${price}/pc (small-quantity price; bulk quotes step down).",
    "MOQ: {moq} pc.",
    "Samples: orders under $100 are sample-only; the sample fee is deductible from the first bulk order.",
    "Small orders under $500: $50 handling, or free weekly consolidation.",
    "Payment: small buyers pay in full before shipment; no credit.",
    "Negotiation floor: never below ~25% full-cost net margin.",
    "Contact (unified): WhatsApp {whatsapp} / {email} / {site}.",
]

ESCALATION_TRIGGERS = [
    "Quote below the ~25% full-cost net margin floor.",
    "Any contract terms.",
    "Credit terms / payment-method changes.",
    "Anything outside the sample / small-order policy.",
]


def _has_cjk(text: str) -> bool:
    return bool(_CJK_RE.search(text or ""))


def _hashtags(name: str) -> list:
    words = re.findall(r"[A-Za-z0-9]+", name or "")
    tags = []
    for word in words:
        tag = "#" + word.lower()
        if tag not in tags and len(tag) > 2:
            tags.append(tag)
    for tag in ("#wholesale", "#sourcing", "#liuhaoglobal"):
        if tag not in tags:
            tags.append(tag)
    return tags[:5]


def _caption(platform: str, name: str, spec: str, price: str,
             hook_line: str, benefit: str) -> str:
    core = f"{hook_line} {benefit}"
    price_line = f"{name} {spec} — ${price}/pc EXW."
    whatsapp, _email, site = _contact()
    cta = f"Wholesale inquiries: WhatsApp {whatsapp} | {site}"
    if platform == "LinkedIn":
        return (f"{core}\n\n{price_line}\n"
                f"MOQ from 1 pc. Samples available.\n\n{cta}")
    if platform == "YouTube":
        return (f"{name} {spec} | ${price}/pc EXW\n\n{core}\n\n{cta}")
    return f"{core}\n{price_line}\n{cta}"


def draft_copy(product: dict, hook_type: str) -> dict:
    name = str(product.get("name") or "").strip()
    spec = str(product.get("spec") or "").strip()
    hook_line = str(product.get("hook_line") or "").strip()
    benefit = str(product.get("benefit") or "").strip()
    price = str(product.get("price_usd") or "").strip()
    try:
        moq = int(product.get("moq") or 1)
    except (TypeError, ValueError):
        moq = 1
    if moq < 1:
        moq = 1
    platforms = {}
    for platform in PLATFORMS:
        caption = _caption(platform, name, spec, price, hook_line, benefit)
        platforms[platform] = {
            "caption": caption,
            "hashtags": _hashtags(name),
            "cta": "WhatsApp {} | {} | {}".format(*_contact()),
            "hook_type": hook_type,
        }
    reply_points = [
        point.format(price=price, moq=moq, whatsapp=_contact()[0],
                     email=_contact()[1], site=_contact()[2])
        for point in REPLY_POINTS
    ]
    return {
        "skill": SKILL,
        "version": VERSION,
        "product": {"name": name, "spec": spec,
                    "price_usd": price, "moq": moq},
        "hook_type": hook_type,
        "platforms": platforms,
        "inquiry_reply_points": reply_points,
        "escalation_triggers": list(ESCALATION_TRIGGERS),
        "summary": (
            f"{name} {spec}：五平台文案已出（{hook_type} 型钩子），"
            f"询盘回复要点 {len(reply_points)} 条，上报触发 {len(ESCALATION_TRIGGERS)} 项。"
        ),
    }


def main() -> int:
    try:
        params = json.loads(os.environ.get("JARVIS_SKILL_PARAMS") or "{}")
    except json.JSONDecodeError as exc:
        print(json.dumps({"status": "failed", "error": f"参数不是合法 JSON：{exc}"},
                         ensure_ascii=False))
        return 1
    product = params.get("product")
    hook_type = str(params.get("hook_type") or "A").strip().upper()
    if not isinstance(product, dict):
        print(json.dumps({"status": "failed", "error": "product 须为对象。"},
                         ensure_ascii=False))
        return 1
    if hook_type not in ("A", "B", "C"):
        print(json.dumps({"status": "failed", "error": "hook_type 须为 A/B/C。"},
                         ensure_ascii=False))
        return 1
    for field in ("name", "spec", "price_usd", "hook_line", "benefit"):
        value = str(product.get(field) or "").strip()
        if not value:
            print(json.dumps(
                {"status": "failed", "error": f"product.{field} 为空。"},
                ensure_ascii=False))
            return 1
        if field in ("hook_line", "benefit") and _has_cjk(value):
            print(json.dumps(
                {"status": "failed",
                 "error": f"product.{field} 含中文：文案只用英文，中文钩子不得进入英文文案。"},
                ensure_ascii=False))
            return 1
    try:
        price = float(str(product.get("price_usd")))
    except (TypeError, ValueError):
        price = -1
    if price <= 0:
        print(json.dumps({"status": "failed", "error": "price_usd 须为正数。"},
                         ensure_ascii=False))
        return 1
    result = draft_copy(product, hook_type)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
