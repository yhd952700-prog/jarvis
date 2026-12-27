#!/usr/bin/env python3
"""连接应用目录审计：106 应用 / 8 Skills / 6 Tools 数据真实性 + Playwright 逐个点击。

用法: ~/workspace/tools-venv/bin/python scripts/acceptance/connect_apps_catalog_audit.py [--no-browser] [--json OUT]
真值来源（不抄前端自述）:
  - 连接引擎 PROVIDERS + 账号面 connect 端点 (src/integrations/connection_center.py + src/gateway/connect_apps.py)
  - legacy 状态平台 (src/integrations/connections.py 的 platform 字面量)
  - 适配器注册表 ADAPTER_CLASS_NAMES (src/integrations/registry.py)
前端须以 APP_WIRING 明示每应用接线层级，未接入如实标「未接入」。
"""
import argparse, collections, json, re, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")

def extract(name, opener="[", closer="]"):
    m = re.search(r"const " + name + r"=(" + re.escape(opener) + r".*?" + re.escape(closer) + r");\n", HTML, re.S)
    return json.loads(m.group(1)) if m else None

def backend_truth():
    sys.path.insert(0, str(ROOT))
    from src.integrations.connection_center import PROVIDERS
    from src.integrations.registry import ADAPTER_CLASS_NAMES
    gw = (ROOT / "src/gateway/connect_apps.py").read_text(encoding="utf-8")
    # 账号面多字段/单 Key 连接端点 -> 服务（旧单条目 connect 已删）
    token_connect = {svc for ep, svc in (
        ("connect-wordpress", "wordpress"),
        ("connect-slack", "slack"),
        ("connect-api-key", "notion"),
    ) if f"/accounts/{{account_id}}/{ep}" in gw}
    oauth_complete = {k for k, v in PROVIDERS.items()
                      if v.get("auth_method") == "oauth_authorization_code"
                      and v.get("authorize_url") and v.get("client_id_env")}
    # dual223 起状态条目为 _ENTRY_CONSTANTS 元组（数据），直接读真值
    from src.integrations.connections import _ENTRY_CONSTANTS
    legacy = {entry[0] for entry in _ENTRY_CONSTANTS}
    return PROVIDERS, set(ADAPTER_CLASS_NAMES), token_connect, oauth_complete, legacy

# 前端 id -> 后端 id 别名（目录 id 历史名，后端 service_id 为准）
ALIAS = {"drive": "google-drive", "sheets": "google_sheets", "metaads": "meta_social"}

def expected_tier(app_id, providers, adapters, token_connect, oauth_complete, legacy):
    bid = ALIAS.get(app_id, app_id)
    if bid in oauth_complete or bid in token_connect:
        return "center"      # 连接中心有完整连接流程
    if bid in providers or bid in legacy:
        return "status"      # 有条目/状态面，无连接流程
    if bid in adapters:
        return "adapter"     # 仅适配器类已注册
    return "none"            # 未接入任何后端

def static_audit():
    apps, icons = extract("APPS"), extract("APP_ICONS", "{", "}")
    skills = extract("BUILTIN_SKILLS")
    wiring = extract("APP_WIRING", "{", "}") or {}
    providers, adapters, token_connect, oauth_complete, legacy = backend_truth()
    errors, tiers = [], {}
    ids = [a[0] for a in apps]
    if len(ids) != len(set(ids)): errors.append("APPS id 重复")
    if len([a[1] for a in apps]) != len(set(a[1] for a in apps)): errors.append("APPS 名称重复")
    for a in apps:
        if len(a) != 6 or not re.fullmatch(r"#[0-9a-fA-F]{6}", a[4]) or a[5] not in (0, 1) or not a[1] or not a[3]:
            errors.append(f"字段异常 {a}")
        if a[0] not in icons: errors.append(f"缺图标 {a[0]}")
        exp = expected_tier(a[0], providers, adapters, token_connect, oauth_complete, legacy)
        tiers[a[0]] = exp
        if wiring.get(a[0], "none") != exp:
            errors.append(f"接线标注不符 {a[0]}: 前端={wiring.get(a[0])} 后端真值={exp}")
    extra = set(wiring) - set(ids)
    if extra: errors.append(f"APP_WIRING 多余条目 {sorted(extra)}")
    if "const APP_CATS=[" in HTML: errors.append("APP_CATS 仍写死，分类未动态生成")
    if len(skills) != 8: errors.append(f"BUILTIN_SKILLS={len(skills)} != 8")
    tools = re.search(r"const TOOLS=\[(.*?)\];\n", HTML, re.S).group(1)
    n_tools = tools.count('["')
    if n_tools != 6: errors.append(f"TOOLS={n_tools} != 6")
    stats = {
        "apps": len(apps), "categories": dict(collections.Counter(a[2] for a in apps)),
        "recommended": [a[0] for a in apps if a[5]], "icons": len(icons),
        "tiers": dict(collections.Counter(tiers.values())),
        "tier_members": {t: [i for i in ids if tiers[i] == t] for t in ("center", "status", "adapter", "none")},
        "providers": sorted(providers), "oauth_complete": sorted(oauth_complete),
        "token_connect": sorted(token_connect), "legacy": sorted(legacy),
        "adapter_classes": len(adapters), "skills": len(skills), "tools": n_tools,
    }
    return apps, skills, tiers, stats, errors

def browser_audit(apps, tiers):
    from playwright.sync_api import sync_playwright
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT / "ui2-workbench"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/index.html?live=0"
    results, errors = [], []
    tier_label = {"center": "未连接", "status": "未连接", "adapter": "未接入", "none": "未接入"}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vp_name, vp in (("desktop", {"width": 1440, "height": 900}),
                            ("mobile", {"width": 390, "height": 844})):
            page = browser.new_page(viewport=vp)
            page.on("pageerror", lambda e: errors.append(f"{vp_name} pageerror {e}"))
            page.goto(base, wait_until="load"); page.wait_for_timeout(800)
            page.evaluate("document.body.classList.contains('mobile')?phShow('apps'):show('apps')")
            page.wait_for_timeout(300)
            # 分类按钮动态计数
            cats = page.evaluate("""[...document.querySelectorAll('#view-apps .app-cat,#ph-apps .app-cat')]
                .filter(e=>e.offsetParent).map(e=>e.textContent.trim())""")
            exp_cats = ["全部%d" % len(apps)] + [f"{c}{n}" for c, n in
                        collections.Counter(a[2] for a in apps).items()]
            if cats != exp_cats: errors.append(f"{vp_name} 分类计数不符 {cats} != {exp_cats}")
            for a in apps:  # 逐个：搜索定位 -> 点击按钮 -> toast 内容须与该应用匹配
                page.evaluate(f"""(()=>{{appQ={json.dumps(a[1].lower())};appPage=null;renderApps()}})()""")
                page.wait_for_timeout(30)
                # 搜索是子串匹配(X/Shop/YouTube 会带出同名片段应用)，按 data-app-id 精确选卡
                card = page.evaluate(f"""(()=>{{const c=document.querySelector(
                    '.app-card[data-app-id="{a[0]}"]');return c&&c.offsetParent?c.innerText:null}})()""")
                ok = bool(card) and a[1] in card and a[3] in card and tier_label[tiers[a[0]]] in card
                if not ok: errors.append(f"{vp_name} 卡片不符 {a[0]}: {card}")
                page.evaluate(f"""(()=>{{const c=document.querySelector(
                    '.app-card[data-app-id="{a[0]}"]'); if(c)c.click()}})()""")
                page.wait_for_timeout(60)
                detail = page.evaluate("""(()=>{const d=document.querySelector('.detail-head');
                    const tabs=[...document.querySelectorAll('[data-detail-tab]')].map(e=>e.textContent.trim());
                    const body=document.querySelector('.detail-body');
                    return {head:d?d.innerText:null,tabs,body:body?body.innerText:null}})()""")
                if not detail["head"] or a[1] not in detail["head"] or a[3] not in detail["head"] \
                        or tier_label[tiers[a[0]]] not in detail["head"]:
                    errors.append(f"{vp_name} 详情不符 {a[0]}: {detail['head']}")
                if detail["tabs"] != ["概览", "功能工具", "权限账号", "调用活动"]:
                    errors.append(f"{vp_name} 详情四标签不符 {a[0]}: {detail['tabs']}")
                for tab in ("tools", "perm", "activity", "overview"):
                    page.evaluate(f"setAppDetailTab('{tab}')"); page.wait_for_timeout(20)
                    body = page.evaluate("document.querySelector('.detail-body')?.innerText||''")
                    if not body.strip():
                        errors.append(f"{vp_name} 详情标签空 {a[0]} {tab}")
                page.evaluate("closeAppDetail()"); page.wait_for_timeout(20)
                toast = detail["head"] or ""
                results.append({"vp": vp_name, "id": a[0], "tier": tiers[a[0]], "card_ok": ok, "toast": toast})
            # Skills 8 / Tools 6 逐个点击
            for view, expect in (("skills", 8), ("tools", 6)):
                page.evaluate(f"document.body.classList.contains('mobile')?phShow('{view}'):show('{view}')")
                page.wait_for_timeout(300)
                names = page.evaluate("""[...document.querySelectorAll('.app-card')]
                    .filter(e=>e.offsetParent).map(e=>e.querySelector('b')?.textContent)""")
                if len(names) < expect: errors.append(f"{vp_name} {view} 卡片 {len(names)} < {expect}: {names}")
                for i in range(min(expect, len(names))):
                    page.evaluate(f"""(()=>{{const cs=[...document.querySelectorAll('.app-card')]
                        .filter(e=>e.offsetParent); cs[{i}].click()}})()""")
                    page.wait_for_timeout(30)
                    toast = page.evaluate("""(()=>{const d=document.querySelector('.detail-head');
                        return d?d.innerText:''})()""")
                    if names[i] not in toast:
                        errors.append(f"{vp_name} {view} 详情未匹配 {names[i]}: {toast!r}")
                    page.evaluate(f"{'closeSkillDetail()' if view=='skills' else 'closeToolDetail()'}")
                    page.wait_for_timeout(30)
                    results.append({"vp": vp_name, "id": f"{view}:{names[i]}", "toast": toast})
            page.close()
        browser.close()
    srv.shutdown()
    return results, errors

def live_status_audit():
    """live 接线: 后端 google-drive 已连接须显示在 drive 卡(别名), invalid=需要处理,
    读取失败不得冒充未连接。本地 mock 仅供审计, 不冒充真实连接。"""
    from playwright.sync_api import sync_playwright
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT / "ui2-workbench"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/index.html?live=1"
    fixture = {"accounts": [
        {"account_id": "a1", "service_id": "google-drive", "status": "connected"},
        {"account_id": "a2", "service_id": "gmail", "status": "invalid"},
        {"account_id": "a3", "service_id": "notion", "status": "not_connected"}]}
    errors, seen = [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for mode in ("ok", "error"):
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
            page = ctx.new_page()
            def route(r, _req=None, mode=mode):  # playwright 传 (route, request)
                u = r.request.url
                if "/v1/auth/local-session" in u:
                    r.fulfill(status=200, content_type="application/json",
                              body=json.dumps({"access_token": "audit-local-only", "principal": "audit"}))
                elif "/v1/connect-apps/accounts" in u:
                    if mode == "error":
                        r.fulfill(status=500, content_type="application/json", headers={"Cache-Control":"no-store"}, body='{"detail":"audit"}')
                    else:
                        r.fulfill(status=200, content_type="application/json", headers={"Cache-Control":"no-store"}, body=json.dumps(fixture))
                elif "/v1/" in u or "/api/" in u:
                    r.fulfill(status=200, content_type="application/json", body="{}")
                else:
                    r.continue_()
            page.route("**/*", route)
            page.goto(base + "&audit=" + mode, wait_until="load"); page.wait_for_timeout(1200)
            page.evaluate("show('apps')")
            try:
                page.wait_for_function("liveApps.loaded", timeout=15000)
            except Exception:
                errors.append(f"live {mode} 连接状态未加载完成")
            page.wait_for_timeout(300)
            for aid in ("drive", "gmail", "notion", "figma"):
                # 已连接/需要处理的应用在各自区，按 appState 切区后精确选卡
                seen[f"{mode}:{aid}"] = page.evaluate(
                    f"""(()=>{{const a=APPS.find(x=>x[0]==='{aid}');appZone=appState(a).zone;
                    appQ='{aid}';appDetail=null;renderApps();const c=document.querySelector(
                    '.app-card[data-app-id="{aid}"]');return c?c.innerText:null}})()""")
            ctx.close()
        browser.close()
    srv.shutdown()
    expect = {"ok:drive": "已连接", "ok:gmail": "凭证失效", "ok:notion": "未连接",
              "ok:figma": "未接入", "error:drive": "状态读取失败", "error:figma": "状态读取失败"}
    for k, v in expect.items():
        if not seen.get(k) or v not in seen[k]:
            errors.append(f"live 状态不符 {k}: 期望含 {v!r} 实得 {seen.get(k)!r}")
    return seen, errors


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--json", default=""); args = ap.parse_args()
    apps, skills, tiers, stats, errors = static_audit()
    clicks = []
    if not args.no_browser:
        clicks, berr = browser_audit(apps, tiers); errors += berr
        live_seen, lerr = live_status_audit(); errors += lerr
        stats["live_status"] = live_seen
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    print(f"clicks={len(clicks)} errors={len(errors)}")
    for e in errors[:40]: print("ERROR", e)
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"stats": stats, "errors": errors, "clicks": clicks}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
