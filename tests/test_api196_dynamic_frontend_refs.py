"""api196 动态拼接前端调用守卫（2026-12-20 剩余 7 教训）。

首批清单字面扫描漏掉 ``request("/v1/.../" + enc(id) + "/suffix")``
动态拼接真调用，selfmod 6 + material-supplied 1 差点误删。
本守卫把 ui2 宿主所有 request() 字符串拼接重构成路径模板，
逐条与 openapi.yaml 登记路径对账：前端真调用的面必须在登记内，
删面后前端残留拼接调用会直接红。
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean" / "index.html"
OPENAPI = ROOT / "openapi.yaml"

# request("..." + enc(...) + "...") / request("...") 拼接重构：
# 字符串字面段原样保留，enc()/needId()/变量段归一为 {id}。
def _call_exprs(text: str):
    """Yield request(...) first-arg expressions, paren/quote aware."""
    for m in re.finditer(r"request\(", text):
        i = m.end()
        depth, quote, start = 1, None, i
        while i < len(text) and depth:
            c = text[i]
            if quote:
                if c == quote and text[i - 1] != "\\":
                    quote = None
            elif c in "\"'`":
                quote = c
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            elif c == "," and depth == 1:
                break
            i += 1
        yield text[start:i]


def _split_top(expr: str) -> list[str]:
    parts, depth, quote, start = [], 0, None, 0
    for i, c in enumerate(expr):
        if quote:
            if c == quote and expr[i - 1] != "\\":
                quote = None
        elif c in "\"'`":
            quote = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == "+" and depth == 0:
            parts.append(expr[start:i])
            start = i + 1
    parts.append(expr[start:])
    return parts


def _templates() -> set[str]:
    text = HOST.read_text(encoding="utf-8", errors="ignore")
    out: set[str] = set()
    for expr in _call_exprs(text):
        if "/v1/" not in expr:
            continue
        parts: list[str] = []
        for seg in _split_top(expr):
            seg = seg.strip()
            if len(seg) >= 2 and seg[0] in "\"'" and seg[-1] == seg[0]:
                parts.append(seg[1:-1])
            elif seg:
                parts.append("{id}")
        tpl = "".join(parts).split("?")[0].split("&")[0]  # ci-i query concat
        # 查询串拼接段（+ (q ? "?" + q : "") + "space_id=" + enc(x)）
        # 归一残留 {id} 查询尾巴：{id} 不在路径段位（前无 /）且其后
        # 无 / 时整段是 query，截到 {id} 前（ci-am 2026-12-23，
        # connect-apps accounts space_id 拼接实形）。
        tpl = re.sub(r"(?<!/)\{id\}[^/]*$", "", tpl)
        tpl = re.sub(r"(?<!/)\{id\}$", "", tpl)
        tpl = tpl.replace("{id}{id}", "{id}")
        if tpl.startswith("/v1/"):
            out.add(tpl)
    return out


def _openapi_paths() -> set[str]:
    paths = set()
    for line in OPENAPI.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^  (/v1/\S+):\s*$", line)
        if m:
            paths.add(re.sub(r"\{[^}]+\}", "{id}", m.group(1)))
    return paths


def test_dynamic_frontend_templates_all_registered():
    templates = _templates()
    assert templates, "动态拼接扫描为空，守卫失效"
    registered = _openapi_paths()
    assert registered, "openapi 路径为空，守卫失效"
    def _covered(tpl: str) -> bool:
        # 动态 action 后缀（+ "/" + action）使模板成为登记路径前缀；
        # {id} 段通配。等长或前缀覆盖均算真登记。
        tsegs = tpl.split("/")
        for reg in registered:
            rsegs = reg.split("/")
            if len(rsegs) < len(tsegs):
                continue
            if all(t == "{id}" or t == r
                   for t, r in zip(tsegs, rsegs)):
                return True
        return False

    # /v1/ready* 健康探针不进 openapi 契约（schema-excluded）。
    missing = sorted(t for t in templates
                     if not _covered(t)
                     and not t.startswith("/v1/ready"))
    # ci-i: exactly these frontend calls have no registered backend
    # route in openapi (ops lock password set/clear, member-email
    # check) -- UI/backend owner gaps listed in JOURNAL-ci-f I片C.
    # ci8: /v1/federation/status 已登记进 openapi, 从 exact 清单
    # 移除 (登记面扩大, 非放宽); any new unregistered template
    # still fails.
    assert missing == ["/v1/companies/{id}/member-email/check",
                       "/v1/ops/lock/clear-password",
                       "/v1/ops/lock/set-password"], missing


def test_api196_remaining7_disposition():
    templates = _templates()
    # selfmod 6 retain 正式面：前端真消费在位。
    for suffix in ("", "/confirm-test", "/run-on-copy",
                   "/confirm-promote", "/finalize", "/rollback"):
        assert f"/v1/selfmod/proposals/{{id}}{suffix}" in templates, suffix
    # material-supplied 已迁正式任务面，旧 a2b 面零残留。
    assert "/v1/tasks/{id}/material-supplied" in templates
    assert "/v1/a2b/tasks/{id}/material-supplied" not in templates
