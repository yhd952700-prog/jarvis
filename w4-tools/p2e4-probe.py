#!/usr/bin/env python3
"""P2(e) 两子项实测：① 经典态 EN 浮钮 vs 右栏顶栏页签；② 未来态舞台吉祥物框 vs 聊天卡/胶囊。
新网关（venv-v6）+ 新数据目录，端口 8961，视口 1440x900。
经典态量 #ji18n-switch 与 .wb-right 顶栏行内各按钮/页签的 rect；
再点“切换未来外观”，量 .jf-mascot-wrap/.jf-hud 与 .wb-main/.wb-chat 及
聊天卡/胶囊的 rect 并算交叠。截图存 w4-frontend-shots/p2e2-*.png。只量不改。"""
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
OUT = ROOT / 'w4-frontend-shots'
PORT = 8963
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4p2e4'
PASSWORD = 'W4p2e4Probe1'

def wait_port_free(port, timeout=60.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = socket.socket()
        try:
            s.connect(('127.0.0.1', port)); s.close(); time.sleep(1.0)
        except OSError:
            s.close(); return True
    return False

def wait_ready(port, timeout=420.0):
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/v1/ready', timeout=5) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(3.0)
    return False

def bootstrap(pg):
    ok = False
    for attempt in range(3):
        try:
            pg.goto(BASE, wait_until='domcontentloaded', timeout=180000)
            ok = True
            break
        except Exception as e:
            print(f'goto attempt {attempt + 1} failed: {str(e)[:120]}', flush=True)
            pg.wait_for_timeout(20000)
    assert ok, 'goto failed after 3 attempts (host under load)'
    for sel in ("text=首次使用", "text=First run"):
        try:
            pg.wait_for_selector(sel, timeout=90000)
            break
        except Exception:
            continue
    ins = pg.query_selector_all('input')
    texts = [i for i in ins if i.get_attribute('type') in ('text', None)]
    pwds = [i for i in ins if i.get_attribute('type') == 'password']
    texts[0].fill(PRINCIPAL)
    pwds[0].fill(PASSWORD)
    if len(pwds) >= 2:
        pwds[1].fill(PASSWORD)
    pg.get_by_role('button', name='创建本机账号').click(timeout=30000)
    pg.wait_for_selector("button:has-text('我已保存，进入工作台')", timeout=300000)
    pg.get_by_role('button', name='我已保存，进入工作台').click()
    pg.wait_for_selector("button:has-text('保存时区')", timeout=15000)
    pg.query_selector('select').select_option('Asia/Shanghai')
    pg.get_by_role('button', name='保存时区').click()
    done = None
    for _ in range(40):
        try:
            c = pg.get_by_role('button', name='完成，进入工作台')
            if c and c.is_visible() and not c.is_disabled():
                done = c
                break
        except Exception:
            pass
        pg.wait_for_timeout(500)
    done.click()
    pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
    pg.wait_for_timeout(1500)


def api_call(pg, method, path, body=None):
    import urllib.request, urllib.error
    try:
        raw = pg.evaluate("() => localStorage.getItem('jarvis.session') || '{}'")
        tok = (json.loads(raw) or {}).get('token', '')
    except Exception:
        tok = ''
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path.lstrip('/'), data=data, method=method,
        headers={'Content-Type': 'application/json',
                 'Authorization': 'Bearer ' + tok, 'X-Jarvis-Token': 'Bearer ' + tok})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode('utf-8', 'replace')
            try: j = json.loads(t)
            except Exception: j = None
            return {'ok': r.status < 400, 'status': r.status, 'json': j}
    except urllib.error.HTTPError as e:
        t = e.read().decode('utf-8', 'replace')
        try: j = json.loads(t)
        except Exception: j = None
        return {'ok': False, 'status': e.code, 'json': j}
    except Exception as e:
        return {'ok': False, 'status': 0, 'json': None, 'error': str(e)[:200]}

def click_bot_row(pg, name, tries=24, delay=5000):
    for _ in range(tries):
        if pg.locator(f'.wb-bot-row:has-text("{name}")').count() > 0:
            pg.locator(f'.wb-bot-row:has-text("{name}")').first.click()
            return True
        pg.wait_for_timeout(delay)
    print(f'DIAG bot row missing {name}', flush=True)
    return False

CLASSIC_JS = """() => {
  const rr = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
            text: (el.textContent || '').trim().slice(0, 24)}; };
  const sw = rr(document.querySelector('#ji18n-switch'));
  const right = document.querySelector('.wb-right');
  const rightRect = rr(right);
  // 右栏顶栏行：取 .wb-right 内 y 最小的若干可见按钮/页签
  const els = right ? Array.from(right.querySelectorAll('button, [role=tab], a')).filter(e => {
    const b = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return b.width > 0 && b.height > 0 && cs.visibility !== 'hidden'; }).slice(0, 12).map(rr) : [];
  const inter = (a, b) => { if (!a || !b) return null;
    const x0 = Math.max(a.x, b.x), y0 = Math.max(a.y, b.y);
    const x1 = Math.min(a.x + a.w, b.x + b.w), y1 = Math.min(a.y + a.h, b.y + b.h);
    return {overlap: x1 > x0 && y1 > y0, area: Math.max(0, x1 - x0) * Math.max(0, y1 - y0)}; };
  return {jfOn: document.body.classList.contains('jf-on'), sw, rightRect,
    tabs: els, overlaps: els.map(e => inter(sw, e))};
}"""

FUTURE_JS = """() => {
  const rr = (sel) => { const el = document.querySelector(sel); if (!el) return null;
    const b = el.getBoundingClientRect();
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
            text: (el.textContent || '').trim().slice(0, 20)}; };
  const rrAll = (sel) => Array.from(document.querySelectorAll(sel)).slice(0, 8).map(rr);
  const mascot = rr('.jf-mascot-wrap');
  const hud = rr('.jf-hud');
  const main = rr('.wb-main');
  const chat = rr('.wb-chat');
  const cards = rrAll('.wb-msg, .wb-msg-bot, .wb-msg-user, .wb-card, .wb-capsule, .wb-quick, .wb-chip');
  const inter = (a, b) => { if (!a || !b) return null;
    const x0 = Math.max(a.x, b.x), y0 = Math.max(a.y, b.y);
    const x1 = Math.min(a.x + a.w, b.x + b.w), y1 = Math.min(a.y + a.h, b.y + b.h);
    return {overlap: x1 > x0 && y1 > y0, area: Math.max(0, x1 - x0) * Math.max(0, y1 - y0)}; };
  return {jfOn: document.body.classList.contains('jf-on'), mascot, hud, main, chat,
    cards, ov_mascot_main: inter(mascot, main), ov_mascot_chat: inter(mascot, chat),
    ov_mascot_cards: cards.map(c => inter(mascot, c))};
}"""

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-smoke-data-p2e4')
    gw_log = str(EVID / 'w4-frontend-gateway-p2e4.log')
    wait_port_free(PORT)
    shutil.rmtree(data_dir, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, HOST='127.0.0.1', PORT=str(PORT),
               JARVIS_DATA_DIR=data_dir, LIUHAO_DATA_DIR=data_dir,
               JARVIS_LOG_DIR=str(Path(data_dir) / 'logs'),
               AUDIT_DB_PATH=str(Path(data_dir) / 'audit_store.db'),
               JARVIS_PORT_AUTO_SWITCH='0', LIUHAO_PORT_AUTO_SWITCH='0',
               LIUHAO_CONSOLE_DIST=str(ROOT / 'console'),
               TMPDIR=data_dir)
    Path(data_dir, 'logs').mkdir(parents=True, exist_ok=True)
    lf = open(gw_log, 'ab')
    proc = subprocess.Popen([PY_GW, '-m', 'src.gateway'], cwd=ROOT, env=env,
                            stdout=lf, stderr=subprocess.STDOUT)
    errors = []
    try:
        assert wait_ready(PORT), 'gateway not ready'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            bootstrap(pg)
            r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": "B-助手", "job": "帮我写邮件"})
            print('CREATE_BOT: ' + json.dumps(r, ensure_ascii=False), flush=True)
            assert r.get('ok'), 'bot create failed'
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)
            assert click_bot_row(pg, 'B-助手'), 'bot row not clickable'
            pg.wait_for_timeout(3000)
            m1 = pg.evaluate("""() => {
              const rr = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
                return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
                        text: (el.textContent || '').trim().slice(0, 24)}; };
              const sw = rr(document.querySelector('#ji18n-switch'));
              const right = document.querySelector('.wb-right');
              const tabs = document.querySelector('#jf-tabs');
              const tabBtns = tabs ? Array.from(tabs.querySelectorAll('button, a, span')).map(rr) : [];
              const inter = (a, b) => { if (!a || !b) return null;
                const x0 = Math.max(a.x, b.x), y0 = Math.max(a.y, b.y);
                const x1 = Math.min(a.x + a.w, b.x + b.w), y1 = Math.min(a.y + a.h, b.y + b.h);
                return {overlap: x1 > x0 && y1 > y0, area: Math.max(0, x1 - x0) * Math.max(0, y1 - y0)}; };
              return {jfOn: document.body.classList.contains('jf-on'), sw,
                rightRect: rr(right), tabsRect: rr(tabs), tabBtns,
                ov_tabs: tabBtns.map(e => inter(sw, e))}; }""")
            print('CLASSIC_BOT: ' + json.dumps(m1, ensure_ascii=False), flush=True)
            pg.screenshot(path=str(OUT / 'p2e4-classic-bot.png'))
            # 切未来外观（侧栏底部按钮）
            try:
                pg.get_by_role('button', name='切换未来外观').click(timeout=10000)
                pg.wait_for_timeout(2000)
            except Exception as e:
                print('DIAG future switch click failed:', str(e)[:200], flush=True)
            m2 = pg.evaluate(FUTURE_JS)
            print('FUTURE: ' + json.dumps(m2, ensure_ascii=False), flush=True)
            pg.screenshot(path=str(OUT / 'p2e4-future-bot.png'))
            print('PROBE_RESULT', {'pageerrors': errors}, flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except Exception:
            proc.kill()

if __name__ == '__main__':
    main()
