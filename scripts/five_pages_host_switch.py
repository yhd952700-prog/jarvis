#!/usr/bin/env python3
"""Five-pages host-switch readiness check (Hughes 2026-12-30 batch10).

Comparison prep only: the 定版 workbench is untouched and the host
page switch waits for Hughes's nod. This reports, from real source,
which of the five island mounts the host (ui2-clean/index.html)
actually calls today versus exported-but-uncalled in entry.ts.
Batch11: exported in source is not shipped -- a mount also has to
be present in the host bundle and the secondary-islands chunk, or
the host has nothing to call. Today only apps is in both bundles;
the other four exist only in entry.ts source, so the nod switch
must rebuild the islands bundle before wiring host calls.
Batch12: the full source chain (island definition -> secondary
chunk re-export -> loader proxy -> entry export) is already
complete for all five, so the bundle is merely stale, not missing
source. Rebuild is npm --prefix frontend run build:secondary
(secondary chunk) plus build:islands (host boot injection);
--require-all also demands the source chain, so a bundle built
from broken source cannot fake green.
Batch13: frontend chain alone still clicks 404 if the island's
backend route is missing, so each page also checks its gateway
route exists in source (memory composes prefix + /entries).
Route in source is not a switched backend; Hughes still cannot
click real data until cutover, labelled owed.
Batch14: a defined router that gateway main.py never
include_router-registers still serves 404, so each page also
checks its import + include_router registration in main.py.
Registered in source is still not a switched backend.
Batch15: a mounted router still 404/405s if the island calls the
wrong path or method, so each page also pairs its actual frontend
call sites (apps via the host bridge request(), the other four via
island api()) with real backend method+path endpoint decorators.
Call contract in source is still not a switched backend.
Batch16: a right path/method still 401s without auth -- the
gateway only accepts a Bearer header (policy
require_bearer_payload, X-Jarvis-Token/Authorization, no
cookie). Apps rides the host bridge, which attaches
Authorization from its closure token; the other four islands'
api() sends only same-origin credentials and cannot reach that
closure, so today auth_header is honestly False for the four
and the nod switch must wire the host token (or bridge
request) into the islands before they can click real data.
Batch17: an authenticated 200 still renders empty if the
island parses field names the backend does not return, so each
page also pairs the frontend data.<field> reads (apps
needs_attention via the host) with the exact backend return
keys. Shape in source is still not a switched backend.
Batch18: a readable response is not an accepted request -- a
mounted, authenticated route still 422s if the island's
POST/PATCH body field names miss the backend request model, so
each page also pairs its actual body fields (skills
entrypoint/params/mode, tools text/options, channels
sender_id, memory text/source, apps api_key/redirect_uri/
disabled via the host) with the backend model fields. Request
shape in source is still not a switched backend.
Batch19: right fields still miss the route if a dynamic path
segment needs escaping and is spliced raw -- apps/skills/tools
encodeURIComponent their ids, but channels splices ch.name and
memory splices en.id unencoded, so a name/id carrying a slash,
space or # 404s (or hits the wrong route) after the nod switch;
path_encoding is honestly False for those two until the nod
wiring encodes them. Encoding in source is still not a switched
backend.
Batch20: an encoded, authenticated call can still fail, and a
failure Hughes cannot read is a dead end -- backend errors carry
detail (a string, or {code, message} via HTTPException/deny), the
apps host parseError and the skills/tools/channels api() surface
body.detail, but memory api() throws only "HTTP <status>" and
never reads the body, so memory failures would show a bare code
with no reason after the nod switch; error_detail is honestly
False for memory until the nod wiring parses detail there too.
Detail parsing in source is still not a switched backend.
--check always reports honestly; --require-all exits non-zero until
every mount is host-called, so nobody can claim the switch landed
before it did. No counts are pinned; call sites are read live.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PAGES = (
    ("apps", "连接应用", "mountAppsIsland", "apps-island.tsx",
     "src/gateway/connect_apps.py", ('"/v1/connect-apps"',),
     ("from .connect_apps import router as connect_apps_router",
      "app.include_router(connect_apps_router")),
    ("skills", "技能", "mountSkillRunIsland", "skill-run-island.tsx",
     "src/gateway/skills.py", ('"/v1/skills"',),
     ("from .skills import router as skills_router",
      "app.include_router(skills_router")),
    ("tools", "工具", "mountToolsRunIsland", "tools-run-island.tsx",
     "src/gateway/text_tools_api.py", ('"/v1/text-tools"',),
     ("from .text_tools_api import router as text_tools_router",
      "app.include_router(text_tools_router")),
    ("channels", "聊天渠道", "mountChannelsIsland",
     "channels-island.tsx", "src/gateway/channels.py",
     ('"/v1/channels"',),
     ("from .channels import build_router as _build_channels_router",
      "app.include_router(_build_channels_router(")),
    ("memory", "记忆·知识", "mountMemoryIsland", "memory-island.tsx",
     "src/gateway/account_memory.py",
     ('prefix="/v1/memory"', '@router.get("/entries")'),
     ("from .account_memory import router as memory_router",
      "app.include_router(memory_router)")),
)


# page -> (frontend file, frontend call needles, backend needles);
# backend file is the page's route_file from PAGES.
CALLS = {
    "apps": ("ui2-clean/index.html",
             ('request("/v1/connect-apps/summary"',
              'request("/v1/connect-apps/activepieces/status"'),
             ('@router.get("/summary")',
              '@router.get("/activepieces/status")')),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('api("/v1/skills")', '"/run"',
                '+ "/approve"', '+ "/reject"'),
               ('@router.post("/{skill_id}/run")',
                '@router.post("/approvals/{approval_id}/approve")',
                '@router.post("/approvals/{approval_id}/reject")')),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('api("/v1/text-tools/catalog")', '"/v1/text-tools/run/"'),
              ('@router.get("/catalog")',
               '@router.post("/run/{tool_id}")')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('api("/v1/channels")', '"/whitelist/remove"',
                  '"/disable"'),
                 ('@router.post("/{name}/whitelist/remove")',
                  '@router.post("/{name}/disable")')),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('api("/v1/memory/entries?limit=100&q="',
                'method: "PATCH"', 'method: "DELETE"'),
               ('@router.get("/entries")',
                '@router.patch("/entries/{entry_id}")',
                '@router.delete("/entries/{entry_id}")')),
}


# page -> (frontend file, frontend data-field needles, backend
# return-key needles); backend file is the page route_file.
SHAPES = {
    "apps": ("ui2-clean/index.html", ("needs_attention",),
             ('"needs_attention":',)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("data.skills", "data.total", "data.state",
                "data.approval"),
               ('"skills":', '"total":', '"state":',
                '"approval": {')),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("data.tools", "data.api_connected", "data.result"),
              ('"tools":', '"api_connected":', '"result":')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("data.channels",), ('"channels":',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("data.entries",), ('"entries":',)),
}


# page -> (frontend file, frontend body-field needles, backend
# request-model field needles); backend file is the route_file.
REQUESTS = {
    "apps": ("ui2-clean/index.html",
             ("body: { api_key: apiKey }",
              "body: { redirect_uri: redirectUri }",
              "body: { disabled: !!disabled }"),
             ("api_key: str", "redirect_uri: str",
              "disabled: bool")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("{ entrypoint: ep.id, params: {} }",
                '{ mode: action === "approve-always"'),
               ("entrypoint: str", "params: Dict[str, Any]",
                "mode: str")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("{ text, options: opts }",),
              ("text: str = Field", "options: Dict[str, Any]")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("{ sender_id: (member[ch.name] || \"\").trim() }",
                  "{ sender_id: m }"),
                 ('.get("sender_id")',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("{ text: editText }",
                '{ text: draft.trim(), source: "记忆页" }'),
               ("class MemoryWriteRequest",
                "class MemoryPatchRequest", "source: str = Field")),
}


# page -> (frontend file, encoded needles, raw-splice needles that
# must be absent); a page is encoded only if every dynamic segment
# it splices goes through encodeURIComponent.
ENCODING = {
    "apps": ("ui2-clean/index.html",
             ('connect-apps/accounts/" + encodeURIComponent(id',),
             ('connect-apps/accounts/" + id',)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("encodeURIComponent(skill.id)",
                "encodeURIComponent(approvalId)"),
               ('"/v1/skills/" + skill.id', "+ approvalId +")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("encodeURIComponent(picked.id)",),
              ('"/v1/text-tools/run/" + picked.id',)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("encodeURIComponent(ch.name)",),
                 ('"/v1/channels/" + ch.name',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("encodeURIComponent(query)",
                "encodeURIComponent(en.id)"),
               ('"/v1/memory/entries/" + en.id',)),
}


# page -> (frontend file, frontend detail-parse needles, backend
# detail-emit needles); backend file is the page route_file. A page
# surfaces the failure reason only if its api()/bridge reads
# body.detail instead of throwing a bare HTTP status.
ERRORS = {
    "apps": ("ui2-clean/index.html",
             ("function parseError", "body.detail"),
             ("detail={",)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("body?.detail?.message",), ("detail=",)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("body?.detail?.message",), ("detail=",)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("body?.detail?.message",), ("detail={",)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("body?.detail?.message",), ("raise deny(",)),
}


def _error_match(root, page, route_file):
    front_file, front_needles, back_needles = ERRORS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _encoding_match(root, page):
    front_file, encoded, raw = ENCODING[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return (all(n in front for n in encoded)
            and not any(n in front for n in raw))


def _request_match(root, page, route_file):
    front_file, front_needles, back_needles = REQUESTS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _shape_match(root, page, route_file):
    front_file, front_needles, back_needles = SHAPES[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _calls_match(root, page, route_file):
    front_file, front_needles, back_needles = CALLS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def scan(root):
    root = Path(root)
    host = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    entry = (root / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    secondary_path = root / "ui2-clean/assets/secondary-islands.js"
    secondary = (secondary_path.read_text(encoding="utf-8")
                 if secondary_path.exists() else "")
    wb = root / "frontend/src/workbench"
    loader = (wb / "secondary-loader.ts").read_text(encoding="utf-8")
    chunk = (wb / "secondary-chunk.tsx").read_text(encoding="utf-8")
    gateway_main = (root / "src/gateway/main.py").read_text(
        encoding="utf-8")
    rows = []
    for page, title, mount, island, route_file, needles, reg in PAGES:
        island_src = (wb / island).read_text(encoding="utf-8")
        defined = (f"export function {mount}" in island_src
                   or f"export const {mount}" in island_src)
        proxy = f'proxyMount("{mount}")' in loader
        word = re.compile(r"\b" + re.escape(mount) + r"\b")
        chunk_export = bool(word.search(chunk))
        exported = bool(word.search(entry))
        rows.append({
            "page": page,
            "title": title,
            "mount": mount,
            "exported": exported,
            "island_defined": defined,
            "chunk_export": chunk_export,
            "loader_proxy": proxy,
            "source_chain_ready": bool(
                defined and chunk_export and proxy and exported),
            "in_host_bundle": bool(word.search(host)),
            "in_secondary_bundle": bool(word.search(secondary)),
            "host_called": ("." + mount + "(") in host,
            "backend_route": all(
                n in (root / route_file).read_text(encoding="utf-8")
                for n in needles),
            "backend_registered": all(n in gateway_main for n in reg),
            "frontend_calls_backend": _calls_match(root, page,
                                                   route_file),
            "response_shape": _shape_match(root, page, route_file),
            "request_shape": _request_match(root, page, route_file),
            "path_encoding": _encoding_match(root, page),
            "error_detail": _error_match(root, page, route_file),
            "auth_header": (
                'headers["Authorization"] = "Bearer " + token' in host
                if page == "apps" else
                ("Authorization" in island_src
                 or "X-Jarvis-Token" in island_src)),
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="report host call sites (honest, exit 0)")
    ap.add_argument("--require-all", action="store_true",
                    help="exit non-zero unless all five are host-called")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=str(
        Path(__file__).resolve().parents[1]))
    args = ap.parse_args(argv)
    rows = scan(args.root)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for r in rows:
            state = "宿主已调" if r["host_called"] else "等点头未调"
            bundle = ("在宿主 bundle" if r["in_host_bundle"]
                      and r["in_secondary_bundle"]
                      else "不在宿主 bundle")
            chain = "源码链齐" if r["source_chain_ready"] else "源码链缺"
            route = "后端路由齐" if r["backend_route"] else "后端路由缺"
            reg = "后端已注册" if r["backend_registered"] else "后端未注册"
            calls = ("调用契约齐" if r["frontend_calls_backend"]
                     else "调用契约缺")
            auth = "鉴权头齐" if r["auth_header"] else "鉴权头缺"
            shape = ("响应形状齐" if r["response_shape"]
                     else "响应形状缺")
            req = ("请求形状齐" if r["request_shape"]
                   else "请求形状缺")
            enc = ("路径编码齐" if r["path_encoding"]
                   else "路径编码缺")
            err = ("错误原因齐" if r["error_detail"]
                   else "错误原因缺")
            print(f"{r['title']} {r['mount']} exported="
                  f"{r['exported']} {chain} {route} {reg} {calls} {auth} "
                  f"{shape} {req} {enc} {err} "
                  f"{bundle} {state}")
    if args.require_all:
        missing = [r["mount"] for r in rows
                   if not r["source_chain_ready"]
                   or not r["backend_route"]
                   or not r["backend_registered"]
                   or not r["frontend_calls_backend"]
                   or not r["auth_header"]
                   or not r["response_shape"]
                   or not r["request_shape"]
                   or not r["path_encoding"]
                   or not r["error_detail"]
                   or not r["host_called"]
                   or not r["in_host_bundle"]
                   or not r["in_secondary_bundle"]]
        if missing:
            print("host switch not landed, uncalled: "
                  + ", ".join(missing), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
