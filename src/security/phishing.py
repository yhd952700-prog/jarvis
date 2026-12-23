"""钓鱼 URL / 文本确定性识别（安全组候选，2026-12-23）。

定位：邮件/消息进入证据链前的本地规则层（140cov B36/C 口径）。
成熟开源 Rspamd / SpamAssassin（均 Apache-2.0）是邮件网关形态，
单机本地无邮件服务器时不整包引入；本模块只做确定性启发式：
品牌仿冒域名、IP 主机、userinfo 混淆、punycode、短链、凭据查询
参数、紧急话术 + 索取凭据、发件域与链接域不一致。

铁律：
- 纯本地、零网络、零新依赖；不查信誉库、不跟随链接；
- fail-closed：解析不了 / 非 http(s) / 无主机一律 block；
- 报告绝不回显凭据参数值，只给类别与分数；
- allow 只表示"未命中规则"，不是安全保证（verdict 语义写死）。
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import parse_qsl, urlparse

#: 品牌 -> 官方 registrable domain。仿冒判定只针对这份小名单，
#: 扩名单须逐件核官方域名，不凭记忆添加。
BRAND_DOMAINS: Dict[str, str] = {
    "paypal": "paypal.com",
    "apple": "apple.com",
    "microsoft": "microsoft.com",
    "google": "google.com",
    "amazon": "amazon.com",
    "netflix": "netflix.com",
    "facebook": "facebook.com",
    "instagram": "instagram.com",
    "whatsapp": "whatsapp.com",
    "binance": "binance.com",
    "liuhaoglobal": "liuhaoglobal.com",
}

_SHORTENERS = {
    "bit.ly", "t.co", "tinyurl.com", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "rebrand.ly", "cutt.ly", "shorturl.at",
}

_CREDENTIAL_PARAMS = {
    "token", "password", "passwd", "pwd", "api_key", "apikey",
    "access_token", "refresh_token", "secret", "credential",
}

_URL_RE = re.compile(r"https?://[^\s<>\"'\)\]]+", re.I)

_URGENCY = (
    "urgent", "immediately", "account will be suspended",
    "account suspended", "verify now", "action required",
    "within 24 hours", "final notice",
    "紧急", "立即验证", "账户将被冻结", "账号异常", "马上处理",
)
_CREDENTIAL_ASK = (
    "password", "verification code", "one-time code", "otp",
    "bank card", "card number", "cvv",
    "密码", "验证码", "银行卡号", "身份证号",
)

# 常见二段公共后缀（够用即可；完整 PSL 引入时再评估 publicsuffix2）。
_TWO_LEVEL_SUFFIXES = {
    "com.cn", "net.cn", "org.cn", "gov.cn", "com.hk", "com.tw",
    "co.uk", "org.uk", "com.au", "co.jp", "com.sg", "com.my",
}


def _registrable(host: str) -> str:
    parts = [p for p in host.lower().strip(".").split(".") if p]
    if len(parts) <= 2:
        return ".".join(parts)
    if ".".join(parts[-2:]) in _TWO_LEVEL_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _edit_distance(a: str, b: str, cap: int = 2) -> int:
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
        if min(prev) > cap:
            return cap + 1
    return prev[-1]


def _verdict(score: int) -> str:
    if score >= 50:
        return "block"
    if score >= 20:
        return "warn"
    return "allow"


def assess_url(url: Any,
               known_domains: Iterable[str] = ()) -> Dict[str, Any]:
    """评估单个 URL。返回 verdict/score/reasons/host（无凭据回显）。"""
    if not isinstance(url, str) or not url.strip():
        return {"verdict": "block", "score": 100, "host": None,
                "reasons": ["empty_or_non_string_url"]}
    raw = url.strip()
    try:
        parsed = urlparse(raw)
    except ValueError:
        return {"verdict": "block", "score": 100, "host": None,
                "reasons": ["unparseable_url"]}
    if parsed.scheme.lower() not in ("http", "https"):
        return {"verdict": "block", "score": 100, "host": None,
                "reasons": ["non_http_scheme"]}
    host = (parsed.hostname or "").lower()
    if not host or "." not in host and host != "localhost":
        return {"verdict": "block", "score": 100, "host": host or None,
                "reasons": ["missing_or_invalid_host"]}

    reasons: List[str] = []
    score = 0
    registrable = _registrable(host)
    known = {_registrable(str(d).lower()) for d in known_domains if d}
    is_known = registrable in known

    if parsed.username or parsed.password:
        score += 60
        reasons.append("userinfo_in_url")
    try:
        ipaddress.ip_address(host)
        score += 40
        reasons.append("ip_host")
    except ValueError:
        pass
    if any(label.startswith("xn--") for label in host.split(".")):
        score += 30
        reasons.append("punycode_host")
    if registrable in _SHORTENERS:
        score += 25
        reasons.append("url_shortener")
    if parsed.scheme.lower() == "http" and host != "localhost":
        score += 10
        reasons.append("plain_http")
    labels = host.split(".")
    if len(labels) >= 5:
        score += 15
        reasons.append("deep_subdomains")

    # 品牌仿冒：官方域本身放行；品牌词出现在非官方 registrable
    # domain / 子域里、或主标签与品牌编辑距离 1-2，一律高分。
    for brand, official in BRAND_DOMAINS.items():
        if registrable == official:
            continue
        squashed = host.replace("-", "").replace(".", "")
        if brand in squashed:
            score += 60
            reasons.append(f"brand_lookalike:{brand}")
            break
        # 逐标签查 typosquat：paypa1.example.net 的仿冒标签在子域。
        if len(brand) >= 5 and any(
                label != brand
                and _edit_distance(label.replace("-", ""), brand) <= 2
                for label in labels):
            score += 55
            reasons.append(f"brand_typosquat:{brand}")
            break

    try:
        params = {k.lower() for k, _ in parse_qsl(parsed.query)}
    except ValueError:
        params = set()
    if params & _CREDENTIAL_PARAMS:
        score += 30
        reasons.append("credential_in_query")

    if is_known and score < 50:
        # 已知域只抵消弱信号；userinfo/仿冒等硬信号不抵消。
        score = min(score, 10)
        reasons.append("known_domain")
    score = min(score, 100)
    return {"verdict": _verdict(score), "score": score, "host": host,
            "registrable_domain": registrable, "reasons": reasons}


def assess_text(text: Any, *, known_domains: Iterable[str] = (),
                sender_domain: Optional[str] = None) -> Dict[str, Any]:
    """评估一段文本（邮件/消息）：链接 + 话术 + 发件域一致性。"""
    if not isinstance(text, str) or not text.strip():
        return {"verdict": "allow", "score": 0, "reasons": [], "urls": []}
    urls = [assess_url(u, known_domains) for u in _URL_RE.findall(text)]
    reasons: List[str] = []
    score = max([u["score"] for u in urls], default=0)
    lowered = text.lower()
    urgency = any(p in lowered for p in _URGENCY)
    credential = any(p in lowered for p in _CREDENTIAL_ASK)
    if urgency:
        reasons.append("urgency_language")
        score += 15
    if credential:
        reasons.append("credential_request")
        score += 20
    if urgency and credential and urls:
        reasons.append("urgency_plus_credential_plus_link")
        score += 20
    if sender_domain and urls:
        sender_reg = _registrable(str(sender_domain).lower())
        if all(u.get("registrable_domain") != sender_reg for u in urls):
            reasons.append("sender_link_domain_mismatch")
            score += 15
    score = min(score, 100)
    return {"verdict": _verdict(score), "score": score,
            "reasons": reasons, "urls": urls}
