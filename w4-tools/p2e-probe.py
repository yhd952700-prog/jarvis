#!/usr/bin/env python3
"""P2(e) EN 浮钮与未来舞台吉祥物重叠：实测探针。
新网关（venv-v6）+ 新数据目录，端口 8961。未来主题为默认。
在 1440x900 与 1280x800 两档视口量 #ji18n-switch 与 #jf-stage /
.jf-mascot-wrap / .jf-hud / .jf-mood 的 bounding rect 并算交叠，
截图存 w4-frontend-shots/p2e-stage-<w>.png。只量不改。"""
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
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4p2e'
PASSWORD = 'W4p2eProbe1'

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

MEASURE_JS = """() => {
  const r = (sel) => { const el = document.querySelector(sel); if (!el) return null;
    const b = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
            display: cs.display, position: cs.position, cls: el.className && el.className.baseVal !== undefined ? '' : String(el.className)}; };
  const out = {viewport: {w: innerWidth, h: innerHeight},
    modeKey: localStorage.getItem('jarvis.theme.mode.v1'),
    bodyClass: document.body.className,
    scripts: Array.from(document.scripts).map(x => x.src.split('/').pop()),
    jfOn: document.body.classList.contains('jf-on'),
    sw: r('#ji18n-switch'), stage: r('#jf-stage'), hud: r('.jf-hud'),
    mascot: r('.jf-mascot-wrap'), mood: r('.jf-mood'), topbar: r('.os-topbar')};
  const inter = (a, b) => { if (!a || !b) return null;
    const x0 = Math.max(a.x, b.x), y0 = Math.max(a.y, b.y);
    const x1 = Math.min(a.x + a.w, b.x + b.w), y1 = Math.min(a.y + a.h, b.y + b.h);
    return {overlap: x1 > x0 && y1 > y0, area: Math.max(0, x1 - x0) * Math.max(0, y1 - y0)}; };
  out.overlap = {sw_stage: inter(out.sw, out.stage), sw_hud: inter(out.sw, out.hud),
    sw_mascot: inter(out.sw, out.mascot), sw_mood: inter(out.sw, out.mood)};
  return out;
}"""

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-smoke-data-p2e')
    gw_log = str(EVID / 'w4-frontend-gateway-p2e.log')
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
            for w, h in ((1440, 900), (1280, 800)):
                pg.set_viewport_size({'width': w, 'height': h})
                pg.wait_for_timeout(1500)
                m = pg.evaluate(MEASURE_JS)
                print(f'MEASURE {w}x{h}: ' + json.dumps(m, ensure_ascii=False), flush=True)
                pg.screenshot(path=str(OUT / f'p2e-stage-{w}.png'))
            print('PROBE_RESULT', {'pageerrors': errors}, flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except Exception:
            proc.kill()

if __name__ == '__main__':
    main()
