"""button-opt 双端全按键基线 (复用 fe30/fe25 口径): 三视角全按键巡检 桌面1440/手机390.
每视图: 枚举可见交互元素(标签/尺寸/禁用/裁切/无名/重复/横溢),
逐键点击(破坏性标签只登记不点, 弹窗 Esc 关闭, 视图漂移拉回),
记录无响应疑似死钮. 空态+创建后+旧状态重载+损坏旧状态.
原型 file:// 态, 不冒充真后端."""
import json, os, pathlib
from playwright.sync_api import sync_playwright

# 可复跑: JARVIS_ROOT=<worktree> OUT_DIR=<evidence> CHROME_EXE=<chrome-headless-shell> python verify_button_opt.py
ROOT = pathlib.Path(os.environ.get("JARVIS_ROOT", pathlib.Path.home() / "workspace/recovery/YHD-button-c"))
OUT = pathlib.Path(os.environ.get("OUT_DIR", pathlib.Path(__file__).resolve().parent))
OUT.mkdir(parents=True, exist_ok=True)
URL = os.environ.get("JARVIS_URL") or (ROOT / "ui2-clean/index.html").as_uri()
_cands = [os.environ.get("CHROME_EXE",""),
  str(pathlib.Path.home()/"workspace/jarvis-2.0-programme/.pw-browsers-fe31/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"),
  "/tmp/pw-browsers/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"]
EXE = next((c for c in _cands if c and pathlib.Path(c).exists()), "")
print("ROOT", ROOT, "OUT", OUT, "EXE", EXE or "(playwright default)")

AUDIT_JS = r"""() => {
  const els=[...document.querySelectorAll('button,[role=button],a[href],input,select,textarea,[tabindex]')];
  const vis=els.filter(e=>{const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
    return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'
      &&r.bottom>0&&r.right>0&&r.top<innerHeight&&r.left<innerWidth;});
  const label=e=>(e.getAttribute('aria-label')||e.title||e.innerText||e.value
    ||e.placeholder||'').trim().replace(/\s+/g,' ').slice(0,60);
  const items=vis.map(e=>{const r=e.getBoundingClientRect();
    return {tag:e.tagName.toLowerCase(),label:label(e),
      id:e.id||'',cls:(e.className&&e.className.baseVal!==undefined?'':String(e.className)).slice(0,60),
      x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),
      disabled:!!e.disabled||e.getAttribute('aria-disabled')==='true',
      clipped:e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflowX==='hidden',
      offX:r.left<-2||r.right>innerWidth+2,
      href:e.getAttribute&&e.getAttribute('href')||''};});
  const counts={}; items.forEach(i=>{if(i.label)counts[i.label]=(counts[i.label]||0)+1;});
  return {items,
    unnamed:items.filter(i=>!i.label&&i.tag!=='input'),
    tiny:items.filter(i=>i.w<24||i.h<24),
    clipped:items.filter(i=>i.clipped),
    offX:items.filter(i=>i.offX),
    dupLabels:Object.entries(counts).filter(([,n])=>n>2),
    hOverflow:document.documentElement.scrollWidth>innerWidth+1,
    bodyTextLen:document.body.innerText.length};
}"""

SIG_JS = r"""() => {
  const on=[...document.querySelectorAll('.view.on,[id^=ph-].on')].map(e=>e.id).join(',');
  const modal=document.querySelector('#scrim.on,#modal.on,.jc-menu,.jc-space-menu,#menuPop.on')?'M':'';
  const toast=[...document.querySelectorAll('[class*=toast]')].map(e=>e.innerText).join('|');
  return on+modal+'|'+document.body.innerText.length+'|'+toast+'|'+location.hash;
}"""

SKIP = ("删除","清空","彻底","归档","开放全部","重置电脑","退出登录","断开","移除","注销","purge")
report = {"desktop": {}, "mobile": {}}

def shot(page, name, label):
    page.wait_for_timeout(550)
    page.screenshot(path=str(OUT / f"{name}-{label}-visual.png"))
    print("shot", name, label)

def audit_view(page, bucket, view, click=True, back=None):
    page.wait_for_timeout(500)
    a = page.evaluate(AUDIT_JS)
    entry = {"buttons": len(a["items"]), "unnamed": a["unnamed"],
             "tiny": a["tiny"], "clipped": a["clipped"], "offX": a["offX"],
             "dupLabels": a["dupLabels"], "hOverflow": a["hOverflow"],
             "labels": [i["label"] for i in a["items"]],
             "clicked": 0, "skippedDestructive": [], "noResponse": [],
             "errors": []}
    bucket[view] = entry
    print(f"[{view}] interactive={len(a['items'])} unnamed={len(a['unnamed'])} "
          f"tiny={len(a['tiny'])} clipped={len(a['clipped'])} offX={len(a['offX'])} "
          f"hOverflow={a['hOverflow']} dup={a['dupLabels'][:5]}")
    if not click:
        return entry
    # 逐键: 按索引重查可见元素点击(状态会变, 每键前重枚举取同序)
    n = len(a["items"])
    for idx in range(n):
        lab = a["items"][idx]["label"]
        if any(s in lab for s in SKIP) or a["items"][idx]["disabled"]:
            if any(s in lab for s in SKIP):
                entry["skippedDestructive"].append(lab)
            continue
        if a["items"][idx]["tag"] in ("input", "select", "textarea"):
            continue
        if a["items"][idx]["href"].startswith("http"):
            entry["skippedDestructive"].append("ext:"+lab)
            continue
        before = page.evaluate(SIG_JS)
        clicked = page.evaluate(r"""(idx) => {
          const els=[...document.querySelectorAll('button,[role=button],a[href],[tabindex]')];
          const vis=els.filter(e=>{const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
            return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'
              &&r.bottom>0&&r.right>0&&r.top<innerHeight&&r.left<innerWidth;});
          const e=vis[idx]; if(!e) return false;
          window.__clsBefore=e.className+'|'+e.getAttribute('aria-pressed')+'|'+e.getAttribute('aria-checked');
          e.click(); return true; }""", idx)
        if not clicked:
            continue
        entry["clicked"] += 1
        page.wait_for_timeout(320)
        after = page.evaluate(SIG_JS)
        cls_after = page.evaluate(r"""(idx) => {
          const els=[...document.querySelectorAll('button,[role=button],a[href],[tabindex]')];
          const vis=els.filter(e=>{const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
            return r.width>0&&r.height>0&&cs.visibility!=='hidden'&&cs.display!=='none'
              &&r.bottom>0&&r.right>0&&r.top<innerHeight&&r.left<innerWidth;});
          const e=vis[idx];
          return e ? e.className+'|'+e.getAttribute('aria-pressed')+'|'+e.getAttribute('aria-checked') : 'gone';
        }""", idx)
        cls_before = page.evaluate("() => window.__clsBefore||''")
        if before == after and cls_before == cls_after:
            entry["noResponse"].append(lab or f"(unnamed#{idx})")
        # 关闭弹窗/菜单, 拉回视图
        page.keyboard.press("Escape"); page.wait_for_timeout(180)
        if back:
            page.evaluate(back); page.wait_for_timeout(300)
    print(f"[{view}] clicked={entry['clicked']} skipped={entry['skippedDestructive']} "
          f"noResponse={entry['noResponse']}")
    return entry


def settings_groups(page, bucket, prefix):
    for g in ("通用","Bot","权限","保险库","用量"):
        ok = page.evaluate(r"""(g) => { const bs=[...document.querySelectorAll('button')]
          .filter(b=>b.offsetParent && b.innerText.trim()===g);
          if(bs.length){bs[0].click(); return bs.length;} return 0; }""", g)
        page.wait_for_timeout(650)
        print(prefix, "settings-group", g, "tabs-found", ok)
        shot(page, prefix, f"05b-settings-{g}")
        audit_view(page, bucket, f"settings-{g}", click=False)
        teach = page.evaluate(r"""() => [...document.querySelectorAll('button')]
          .filter(b=>b.offsetParent && /示教|Teach/.test(b.innerText))
          .map(b=>b.innerText.trim().slice(0,50))""")
        if teach: print(prefix, "teach buttons:", teach)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=str(EXE) if EXE else None,
        args=["--no-sandbox","--no-crashpad","--disable-gpu","--disable-dev-shm-usage"])
    # ---------- desktop ----------
    ctx = browser.new_context(viewport={"width":1440,"height":900})
    page = ctx.new_page(); errs=[]
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("dialog", lambda d: d.dismiss())
    page.goto(URL); page.wait_for_timeout(2400)
    shot(page,"desktop1440","01-empty")
    audit_view(page, report["desktop"], "empty", click=False)
    # create form
    page.click("#createPlusBtn"); page.wait_for_timeout(700)
    shot(page,"desktop1440","02-create")
    audit_view(page, report["desktop"], "create-form", click=False)
    page.fill("#fName","小衡"); page.fill("#fDesc","负责市场调研")
    page.click("#modal .modal-foot .btn-p"); page.wait_for_timeout(1100)
    shot(page,"desktop1440","03-chat")
    audit_view(page, report["desktop"], "chat", back="() => show('chat')")
    # menu + each destination
    page.click("#menuBtn"); page.wait_for_timeout(500)
    shot(page,"desktop1440","04-menu")
    audit_view(page, report["desktop"], "menu", click=False)
    page.keyboard.press("Escape"); page.wait_for_timeout(300)
    for view in ("work","org","models","settings","apps","skills","tools","vault","space"):
        page.evaluate(f"() => show('{view}')"); page.wait_for_timeout(800)
        shot(page,"desktop1440",f"05-{view}")
        audit_view(page, report["desktop"], view, back=f"() => show('{view}')")
    # settings groups
    page.evaluate("() => show('settings')"); page.wait_for_timeout(700)
    groups = page.evaluate(r"""() => [...document.querySelectorAll('#view-settings button')]
      .filter(b=>b.offsetParent).map(b=>b.innerText.trim()).slice(0,40)""")
    print("settings buttons:", groups)
    settings_groups(page, report["desktop"], "desktop1440")
    # search modal if present
    page.evaluate("() => show('chat')"); page.wait_for_timeout(600)
    page.keyboard.press("Control+k"); page.wait_for_timeout(600)
    shot(page,"desktop1440","06-search")
    audit_view(page, report["desktop"], "search", click=False)
    page.keyboard.press("Escape"); page.wait_for_timeout(300)
    # context menu
    try:
        page.click("[data-bot-id]", button="right"); page.wait_for_timeout(600)
        shot(page,"desktop1440","07-context-menu")
        audit_view(page, report["desktop"], "context-menu", click=False)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
    except Exception as e:
        print("context menu skip", e)
    # dispatch modal
    page.evaluate("() => show('chat')"); page.wait_for_timeout(600)
    try:
        page.click("#jcDispatchDesk", timeout=5000); page.wait_for_timeout(700)
    except Exception as e:
        print("dispatch skip", e)
    shot(page,"desktop1440","08-dispatch")
    audit_view(page, report["desktop"], "dispatch", click=False)
    page.keyboard.press("Escape"); page.wait_for_timeout(300)

    # trash + queue steer probes
    page.evaluate("() => show('chat')"); page.wait_for_timeout(600)
    trash = page.evaluate(r"""() => { const b=[...document.querySelectorAll('button')]
      .find(x=>x.offsetParent && x.innerText.includes('回收站'));
      if(b){b.click(); return b.innerText.trim().slice(0,40);} return ''; }""")
    print("trash toggle:", trash or "(not visible in chat view)")
    page.wait_for_timeout(700)
    shot(page,"desktop1440","08b-trash")
    audit_view(page, report["desktop"], "trash", click=False)
    # queue steer: send one, immediately send second while replying
    try:
        ta = page.locator("textarea:visible").first
        ta.fill("第一条消息"); page.keyboard.press("Enter"); page.wait_for_timeout(250)
        ta.fill("排队第二条"); page.keyboard.press("Enter"); page.wait_for_timeout(700)
        q = page.evaluate(r"""() => { const b=[...document.querySelectorAll('button')]
          .find(x=>x.offsetParent && x.innerText.includes('排队'));
          if(b){b.click(); return b.innerText.trim();} return ''; }""")
        print("queue chip:", q or "(none)")
        page.wait_for_timeout(600)
        shot(page,"desktop1440","08c-queue-steer")
        audit_view(page, report["desktop"], "queue-steer", click=False)
        page.keyboard.press("Escape"); page.wait_for_timeout(300)
    except Exception as e:
        print("queue probe skip", e)
    # retry-last probe (fe13 new): button presence + click honest state
    page.evaluate("() => show('chat')"); page.wait_for_timeout(600)
    retry = page.evaluate(r"""() => { const b=[...document.querySelectorAll('button')]
      .find(x=>x.offsetParent && x.innerText.includes('重发上一条'));
      if(b){const t=b.innerText.trim(); b.click(); return t;} return ''; }""")
    print("retry-last button:", retry or "(none)")
    page.wait_for_timeout(800)
    shot(page,"desktop1440","08d-retry")
    audit_view(page, report["desktop"], "retry", click=False)
    # old state reload
    page.reload(); page.wait_for_timeout(2400)
    shot(page,"desktop1440","09-reload-oldstate")
    audit_view(page, report["desktop"], "reload-oldstate", click=False)
    report["desktop"]["_pageerrors"] = errs
    print("desktop pageerrors:", errs)
    ctx.close()
    # ---------- corrupted old state ----------
    ctx = browser.new_context(viewport={"width":1440,"height":900})
    page = ctx.new_page(); errs2=[]
    page.on("pageerror", lambda e: errs2.append(str(e)))
    page.goto(URL); page.wait_for_timeout(1500)
    page.evaluate(r"""() => { for (const k of Object.keys(localStorage))
      localStorage.setItem(k, '{broken-json'); }""")
    page.reload(); page.wait_for_timeout(2400)
    shot(page,"desktop1440","10-corrupt-oldstate")
    audit_view(page, report["desktop"], "corrupt-oldstate", click=False)
    report["desktop"]["_corrupt_pageerrors"] = errs2
    print("corrupt pageerrors:", errs2)
    ctx.close()
    # ---------- mobile ----------
    ctx = browser.new_context(viewport={"width":390,"height":844})
    page = ctx.new_page(); merrs=[]
    page.on("pageerror", lambda e: merrs.append(str(e)))
    page.on("dialog", lambda d: d.dismiss())
    page.goto(URL); page.wait_for_timeout(2400)
    shot(page,"mobile390","01-empty")
    audit_view(page, report["mobile"], "empty", click=False)
    page.evaluate("() => openCreate()"); page.wait_for_timeout(700)
    shot(page,"mobile390","02-create")
    audit_view(page, report["mobile"], "create-form", click=False)
    page.fill("#fName","小衡"); page.fill("#fDesc","负责市场调研")
    page.click("#modal .modal-foot .btn-p"); page.wait_for_timeout(1100)
    shot(page,"mobile390","03-after-create")
    audit_view(page, report["mobile"], "after-create", click=False)
    for view in ("chat","work","org","models","settings","apps","skills","tools","vault","space"):
        page.evaluate(f"() => phShow('{view}')"); page.wait_for_timeout(800)
        shot(page,"mobile390",f"04-{view}")
        audit_view(page, report["mobile"], view, back=f"() => phShow('{view}')")
    page.evaluate("() => phShow('settings')"); page.wait_for_timeout(700)
    settings_groups(page, report["mobile"], "mobile390")
    page.reload(); page.wait_for_timeout(2400)
    shot(page,"mobile390","05-reload-oldstate")
    audit_view(page, report["mobile"], "reload-oldstate", click=False)
    report["mobile"]["_pageerrors"] = merrs
    print("mobile pageerrors:", merrs)
    ctx.close(); browser.close()

(OUT/"audit-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
tot = lambda b,k: sum(v.get(k,0) if isinstance(v,dict) else 0 for v in b.values())
for name,b in report.items():
    print(name, "views", len([k for k in b if not k.startswith('_')]),
          "interactive", tot(b,"buttons"), "clicked", tot(b,"clicked"),
          "noResponse", sum(len(v.get("noResponse",[])) for v in b.values() if isinstance(v,dict)),
          "unnamed", sum(len(v.get("unnamed",[])) for v in b.values() if isinstance(v,dict)),
          "clipped", sum(len(v.get("clipped",[])) for v in b.values() if isinstance(v,dict)),
          "offX", sum(len(v.get("offX",[])) for v in b.values() if isinstance(v,dict)),
          "tiny", sum(len(v.get("tiny",[])) for v in b.values() if isinstance(v,dict)),
          "pageerrors", sum(len(v) for k,v in b.items() if k.startswith("_")),
          "hOverflowViews", [k for k,v in b.items() if isinstance(v,dict) and v.get("hOverflow")])
print("DONE")
