"""安全20平台面薄切片（2026-12-23）：安全沙箱/限流/反爬/入侵检测。

口径（140cov-C S11/S15/S19/S20）：沙箱能力清单默认拒绝（与插件沙箱
同一权威，本层补工具/代码执行面判定）；限流复用存量rate_limit令牌桶
权威、按Space/Bot/工具分级；反爬双向——自身抓取守robots/不绕登录墙，
公开面默认noindex；入侵检测规则层只产告警不外发。零新依赖。
"""
from __future__ import annotations

import ipaddress
import posixpath
from typing import Any
from urllib.parse import urlparse

from src.common import semaphore_value as _sv
from src.security.rate_limit import MemoryRateLimitBackend, TokenBucketLimiter
from src.common.policy_value import HTTP_SCHEMES


# ---------------------------------------------------------------- 安全沙箱
def sandbox_policy_check(manifest: Any, request: Any) -> dict[str, Any]:
    """S15：能力清单判定，网络/文件/资源默认拒绝，路径穿越拒绝。"""
    reasons: list[str] = []
    if type(manifest) is not dict or not manifest \
            or type(request) is not dict:
        return {"allowed": False, "reasons": ["bad_manifest_or_request"]}
    if manifest.get("network") not in ("deny", "allowlist"):
        reasons.append("network_policy_required")
    if request.get("network") and manifest.get("network") == "deny":
        reasons.append("network_denied")
    write = request.get("fs_write")
    if type(write) is str and write:
        raw_roots = manifest.get("fs_write")
        allowed_roots = raw_roots if type(raw_roots) in (list, tuple) else []
        normalized = posixpath.normpath(write.replace("\\", "/"))
        if normalized.startswith("/") or normalized.startswith("..") \
                or not any(normalized == root
                           or normalized.startswith(root.rstrip("/") + "/")
                           for root in allowed_roots if type(root) is str):
            reasons.append("fs_write_outside_allowlist")
    timeout = request.get("timeout_seconds")
    cap = manifest.get("timeout_seconds")
    if type(cap) not in (int, float) or cap <= 0 or cap > 3600:
        reasons.append("timeout_cap_required")
    elif timeout is not None and (type(timeout) not in (int, float)
                                  or timeout <= 0 or timeout > cap):
        reasons.append("timeout_exceeds_cap")
    memory = manifest.get("memory_mb")
    if type(memory) not in (int, float) or memory <= 0:
        reasons.append("memory_cap_required")
    return {"allowed": not reasons, "reasons": reasons}


# ---------------------------------------------------------------- 限流
class TieredRateLimiter:
    """S19：存量TokenBucketLimiter之上的分级键面（Space/Bot/工具隔离）。"""

    def __init__(self, tiers: dict[str, dict[str, int]]) -> None:
        # Judged snapshot: external mutation must not widen a live tier.
        self._tiers = _sv.tiers_snapshot(tiers)
        self._limiter = TokenBucketLimiter(MemoryRateLimitBackend())

    def check(self, space_id: str, bot_id: str, tier: str,
              tool: str) -> dict[str, Any]:
        space_id = _sv.scope_id_or_none(space_id)
        bot_id = _sv.scope_id_or_none(bot_id)
        tier = _sv.scope_id_or_none(tier)
        tool = _sv.scope_id_or_none(tool)
        tiers = _sv.tiers_snapshot(self._tiers)
        if space_id is None or bot_id is None or tool is None \
                or tier not in tiers:
            return {"allowed": False, "reason": "unknown_tier_or_scope"}
        cfg = tiers[tier]
        limit, window = cfg["limit"], cfg["window"]
        # Length-prefixed bucket key (semaphore-check-d): bare
        # colon joins collided (space="a:b", bot="c") with
        # (space="a", bot="b:c") into one shared bucket.
        key = _sv.bucket_key(space_id, bot_id, tier, tool)
        if key is None:
            return {"allowed": False,
                    "reason": "unknown_tier_or_scope"}
        try:
            result = self._limiter.check(key, limit, window)
        except Exception:
            return {"allowed": False, "tier": tier,
                    "reason": "backend_unavailable"}
        allowed = getattr(result, "allowed", False) is True
        return {"allowed": allowed, "tier": tier,
                "reason": "ok" if allowed else "rate_limited"}


# ---------------------------------------------------------------- 反爬
def parse_robots(text: Any, user_agent: str) -> dict[str, Any]:
    """S20：robots.txt确定性解析（专属UA组优先于*组）。"""
    groups: dict[str, dict[str, Any]] = {}
    current: list[str] = []
    for raw in (text if type(text) is str else "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        field, value = (part.strip() for part in line.split(":", 1))
        field = field.lower()
        if field == "user-agent":
            current = [value]
            groups.setdefault(value, {"disallow": [], "crawl_delay": None})
        elif current and field == "disallow" and value:
            groups[current[0]]["disallow"].append(value)
        elif current and field == "crawl-delay":
            try:
                groups[current[0]]["crawl_delay"] = float(value)
            except ValueError:
                pass
    group = groups.get(user_agent if type(user_agent) is str else "") \
        or groups.get("*") or \
        {"disallow": [], "crawl_delay": None}
    if group.get("crawl_delay") is None and "*" in groups:
        group = {**group, "crawl_delay": groups["*"].get("crawl_delay")}
    return {"disallow": list(group["disallow"]),
            "crawl_delay": group.get("crawl_delay")}


_LOGIN_PATHS = ("/login", "/signin", "/sign-in", "/auth", "/admin")


def fetch_decision(url: Any, robots_text: Any,
                   user_agent: str = "JarvisBot") -> dict[str, Any]:
    """自身抓取合规判定：守robots、不绕登录墙、不抓私网，fail-closed。"""
    try:
        parsed = urlparse(url if type(url) is str else "")
    except ValueError:
        return {"allowed": False, "reason": "bad_url"}
    if parsed.scheme not in HTTP_SCHEMES or not parsed.hostname:
        return {"allowed": False, "reason": "bad_url"}
    host = parsed.hostname.lower()
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local:
            return {"allowed": False, "reason": "private_host"}
    except ValueError:
        pass
    if host in ("localhost",):
        return {"allowed": False, "reason": "private_host"}
    path = parsed.path or "/"
    if any(path.lower().startswith(p) for p in _LOGIN_PATHS):
        return {"allowed": False, "reason": "login_wall_not_bypassed"}
    rules = parse_robots(robots_text, user_agent)
    if any(path.startswith(prefix) for prefix in rules["disallow"]):
        return {"allowed": False, "reason": "robots_disallow",
                "crawl_delay": rules["crawl_delay"]}
    return {"allowed": True, "reason": "ok",
            "crawl_delay": rules["crawl_delay"]}


def public_surface_headers() -> dict[str, str]:
    """自有公开面默认头（公开立项时才暴露；默认noindex+基础硬化）。"""
    return {
        "X-Robots-Tag": "noindex, nofollow",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
    }


# ---------------------------------------------------------------- 入侵检测
def intrusion_detection(events: Any, *, space_id: str) -> list[dict[str, Any]]:
    """S11：本地规则层（路径扫描/穿越/失败突发），只告警不外发不封禁。"""
    if type(events) is not list or type(space_id) is not str \
            or not space_id:
        return []
    evs = [e for e in events if type(e) is dict
           and e.get("space_id") == space_id]
    alerts: list[dict[str, Any]] = []
    not_found = [e for e in evs if type(e.get("status")) is int
                 and e.get("status") == 404]
    if len(not_found) >= 20:
        alerts.append({"kind": "path_scan", "space_id": space_id,
                       "count": len(not_found), "external_send": False,
                       "action": "alert_only"})
    traversal = [e for e in evs
                 if type(e.get("path")) is str
                 and (".." in e.get("path")
                      or "%2e%2e" in e.get("path").lower())]
    if traversal:
        alerts.append({"kind": "path_traversal", "space_id": space_id,
                       "count": len(traversal), "external_send": False,
                       "action": "alert_only"})
    auth_fail = [e for e in evs if type(e.get("status")) is int
                 and e.get("status") in (401, 403)]
    if len(auth_fail) >= 10:
        alerts.append({"kind": "auth_failure_burst", "space_id": space_id,
                       "count": len(auth_fail), "external_send": False,
                       "action": "alert_only"})
    return alerts
