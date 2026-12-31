"""钓鱼 URL / 文本确定性识别（判定 TS 唯一权威）。

定位：邮件/消息进入证据链前的本地规则层（140cov B36/C 口径）。
成熟开源 Rspamd / SpamAssassin（均 Apache-2.0）是邮件网关形态，
单机本地无邮件服务器时不整包引入；确定性启发式判定（品牌仿冒
域名、IP 主机、userinfo 混淆、punycode、短链、凭据查询参数、
紧急话术 + 索取凭据、发件域与链接域不一致的评分、已知域弱
信号封顶、分数封顶与 verdict 阈值）唯一权威在 TS 核心
``sidecar/src/phishing-judgement.ts``（IPC ``security.phishing``，
global_legacy 信封，Paperclip MIT validator 判定形只借形不
复制，enterprise/ee 不碰）；此前 Python 判定已删，本模块只做
旧序分阶段探针薄适配：urlparse/parse_qsl、ipaddress 解析、
URL 正则抽取、话术子串匹配、registrable 域推导、编辑距离
数值与等值/真值比较留 Python 数据面，typed facts 进 IPC
（结果布尔/scheme 类别/标签数/逐品牌 official·contains 布尔·
品牌长度·最小编辑距离/发件等值布尔），URL/文本/host/品牌
原文与凭据值不进 IPC、本地回填，核心不可用 fail-closed，
绝不本地猜 verdict。

铁律：
- 纯本地、零网络、零新依赖；不查信誉库、不跟随链接；
- fail-closed：解析不了 / 非 http(s) / 无主机一律 block；
- 报告绝不回显凭据参数值，只给类别与分数；
- allow 只表示"未命中规则"，不是安全保证（verdict 语义写死）。
"""
from __future__ import annotations

import ipaddress
import re
from collections.abc import Iterable
from typing import Any
from urllib.parse import parse_qsl, urlparse
from src.common.policy_value import HTTP_SCHEMES

#: 品牌 -> 官方 registrable domain。仿冒判定只针对这份小名单，
#: 扩名单须逐件核官方域名，不凭记忆添加。
BRAND_DOMAINS: dict[str, str] = {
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

_BRAND_NAMES = list(BRAND_DOMAINS)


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


def _judge(method: str, facts: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.phishing_judgement import GLOBAL_SPACE, judge

    return judge(method, GLOBAL_SPACE, facts)


def _url_facts(url: Any, known_domains: Iterable[str]):
    """旧序探针：首个潜在拒绝处停探。返回 (facts, host,
    registrable)；host/registrable 只本地回填不进 IPC。"""
    facts: dict[str, Any] = {"is_str": type(url) is str,
                             "strip_empty": False}
    if not facts["is_str"]:
        return facts, None, None
    if not url.strip():
        facts["strip_empty"] = True
        return facts, None, None
    raw = url.strip()
    try:
        parsed = urlparse(raw)
    except ValueError:
        facts["parse_error"] = True
        return facts, None, None
    facts["parse_error"] = False
    scheme = parsed.scheme.lower()
    facts["scheme_kind"] = scheme if scheme in HTTP_SCHEMES \
        else "other"
    if facts["scheme_kind"] == "other":
        return facts, None, None
    host = (parsed.hostname or "").lower()
    facts["host_present"] = bool(host)
    facts["host_has_dot"] = "." in host
    facts["host_is_localhost"] = host == "localhost"
    if not host or "." not in host and host != "localhost":
        return facts, host, None
    registrable = _registrable(host)
    known = {_registrable(d.lower()) for d in known_domains
             if type(d) is str and d}
    facts["is_known"] = registrable in known
    facts["userinfo"] = bool(parsed.username or parsed.password)
    try:
        ipaddress.ip_address(host)
        facts["ip_host"] = True
    except ValueError:
        facts["ip_host"] = False
    facts["punycode"] = any(label.startswith("xn--")
                            for label in host.split("."))
    facts["shortener"] = registrable in _SHORTENERS
    facts["plain_http"] = scheme == "http" and host != "localhost"
    labels = host.split(".")
    facts["label_count"] = len(labels)
    squashed = host.replace("-", "").replace(".", "")
    brands = []
    for brand, official in BRAND_DOMAINS.items():
        distances = [_edit_distance(label.replace("-", ""), brand)
                     for label in labels if label != brand]
        brands.append({
            "official": registrable == official,
            "contains": brand in squashed,
            "brand_len": len(brand),
            "min_dist": min(distances) if distances else None,
        })
    facts["brands"] = brands
    try:
        params = {k.lower() for k, _ in parse_qsl(parsed.query)}
    except ValueError:
        params = set()
    facts["credential_param"] = bool(params & _CREDENTIAL_PARAMS)
    return facts, host, registrable


def _render_url(verdict: dict[str, Any], host: str | None,
                registrable: str | None) -> dict[str, Any]:
    reasons: list[str] = []
    for item in verdict["reasons"]:
        code = item["code"]
        if code in ("brand_lookalike", "brand_typosquat"):
            code = f"{code}:{_BRAND_NAMES[item['brand_index']]}"
        reasons.append(code)
    if verdict["host_kind"] == "none":
        shown_host = None
    elif verdict["host_kind"] == "host_or_none":
        shown_host = host or None
    else:
        shown_host = host
    out: dict[str, Any] = {"verdict": verdict["verdict"],
                           "score": verdict["score"],
                           "host": shown_host}
    if verdict["with_registrable"]:
        out["registrable_domain"] = registrable
    out["reasons"] = reasons
    return out


def assess_url(url: Any,
               known_domains: Iterable[str] = ()) -> dict[str, Any]:
    """评估单个 URL。返回 verdict/score/reasons/host（无凭据回显）。"""
    facts, host, registrable = _url_facts(url, known_domains)
    return _render_url(_judge("assess_url", facts), host, registrable)


def assess_text(text: Any, *, known_domains: Iterable[str] = (),
                sender_domain: str | None = None) -> dict[str, Any]:
    """评估一段文本（邮件/消息）：链接 + 话术 + 发件域一致性。"""
    facts: dict[str, Any] = {"is_str": type(text) is str,
                             "strip_empty": False}
    if not facts["is_str"]:
        return _render_text(_judge("assess_text", facts), [])
    if not text.strip():
        facts["strip_empty"] = True
        return _render_text(_judge("assess_text", facts), [])
    probed = [_url_facts(u, known_domains)
              for u in _URL_RE.findall(text)]
    facts["urls"] = [item[0] for item in probed]
    lowered = text.lower()
    facts["urgency"] = any(p in lowered for p in _URGENCY)
    facts["credential"] = any(p in lowered for p in _CREDENTIAL_ASK)
    facts["sender_present"] = type(sender_domain) is str \
        and bool(sender_domain)
    facts["sender_eq"] = []
    if facts["sender_present"] and probed:
        sender_reg = _registrable(sender_domain.lower())
        facts["sender_eq"] = [item[2] == sender_reg for item in probed]
    return _render_text(_judge("assess_text", facts), probed)


def _render_text(verdict: dict[str, Any], probed) -> dict[str, Any]:
    return {
        "verdict": verdict["verdict"],
        "score": verdict["score"],
        "reasons": list(verdict["reasons"]),
        "urls": [_render_url(item, probed[i][1], probed[i][2])
                 for i, item in enumerate(verdict["urls"])],
    }
