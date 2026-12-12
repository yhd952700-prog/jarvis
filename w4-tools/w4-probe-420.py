#!/usr/bin/env python3
"""420 探针：双击 B 行到底落在谁身上。打印坐标点元素、行顺序、改名输入框归属。"""
import os, shutil, socket, subprocess, time
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4probe420'
PASSWORD = 'W4probe420-test-20261210'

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
    pg.goto(BASE, wait_until='domcontentloaded', timeout=180000)
    for sel in ("text=首次使用", "text=First run"):
        try:
            pg.wait_for_selector(sel, timeout=90000); break
        except Exception:
            continue
    ins = pg.query_selector_all('input')
    texts = [i for i in ins if i.get_attribute('type') in ('text', None)]
    pwds = [i for i in ins if i.get_attribute('type') == 'password']
    texts[0].fill(PRINCIPAL); pwds[0].fill(PASSWORD)
    if len(pwds) >= 2:
        pwds[1].fill(PASSWORD)
    pg.get_by_role('button', name='创建本机账号').click(timeout=30000)
    pg.wait_for_selector("button:has-text('我已保存，进入工作台')", timeout=180000)
    pg.get_by_role('button', name='我已保存，进入工作台').click()
    pg.wait_for_selector("button:has-text('保存时区')", timeout=15000)
    pg.query_selector('select').select_option('Asia/Shanghai')
    pg.get_by_role('button', name='保存时区').click()
    done = None
    for _ in range(40):
        try:
            c = pg.get_by_role('button', name='完成，进入工作台')
            if c and c.is_visible() and not c.is_disabled():
                done = c; break
        except Exception:
            pass
        pg.wait_for_timeout(500)
    done.click()
    pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
    pg.wait_for_timeout(1500)

def api_call(pg, method, path, body=None):
    return pg.evaluate("""async ({method, path, body}) => {
      const raw = localStorage.getItem('jarvis.session');
      const token = raw ? (JSON.parse(raw).token || '') : '';
      const r = await fetch(path, {method, headers: {'Content-Type': 'application/json','Authorization': 'Bearer ' + token,'X-Jarvis-Token': 'Bearer ' + token}, body: body ? JSON.stringify(body) : undefined});
      let j = null; try { j = await r.json(); } catch (e) {}
      return {ok: r.ok, status: r.status, json: j};
    }""", {"method": method, "path": path, "body": body})

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-probe-data-420')
    gw_log = str(EVID / 'w4-probe-gateway-420.log')
    wait_port_free(PORT)
    shutil.rmtree(data_dir, ignore_errors=True)
    env = dict(os.environ, HOST='127.0.0.1', PORT=str(PORT),
               JARVIS_DATA_DIR=data_dir, LIUHAO_DATA_DIR=data_dir,
               JARVIS_LOG_DIR=str(Path(data_dir) / 'logs'),
               AUDIT_DB_PATH=str(Path(data_dir) / 'audit_store.db'),
               JARVIS_PORT_AUTO_SWITCH='0', LIUHAO_PORT_AUTO_SWITCH='0',
               LIUHAO_CONSOLE_DIST=str(ROOT / 'console'), TMPDIR=data_dir)
    Path(data_dir, 'logs').mkdir(parents=True, exist_ok=True)
    lf = open(gw_log, 'ab')
    proc = subprocess.Popen([PY_GW, '-m', 'src.gateway'], cwd=ROOT, env=env,
                            stdout=lf, stderr=subprocess.STDOUT)
    try:
        assert wait_ready(PORT), 'gateway not ready'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            pg = browser.new_page(viewport={'width': 1440, 'height': 900})
            bootstrap(pg)
            for name, job in [('A-管账', '管账'), ('B-接手', '接手'), ('C-欢迎', '欢迎')]:
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": name, "job": job})
                    if r.get('ok'):
                        break
                    pg.wait_for_timeout(10000)
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)
            # 依次点选 A、C、B，建立 recent 顺序（模拟走查 414 后的状态）
            for n in ['A-管账', 'C-欢迎', 'B-接手']:
                pg.locator(f'.wb-bot-row:has-text("{n}")').first.click()
                pg.wait_for_timeout(1200)
            pg.locator('.wb-crumbs button:has-text("工作台")').first.click()
            pg.wait_for_timeout(1000)
            order = pg.evaluate("() => [...document.querySelectorAll('.wb-bot-row .wb-bot-row-name')].map(e => e.textContent)")
            print('ROW ORDER:', order, flush=True)
            rb = pg.locator('.wb-bot-row:has-text("B-接手")').first.bounding_box()
            cx, cy = rb['x'] + rb['width'] / 2, rb['y'] + rb['height'] / 2
            print('B BOX:', rb, 'CENTER:', (cx, cy), flush=True)
            print('AT POINT BEFORE:', pg.evaluate(f"() => {{ const el = document.elementFromPoint({cx}, {cy}); return el ? el.className + ' | ' + (el.textContent||'').slice(0,40) : 'null'; }}"), flush=True)
            pg.mouse.move(cx, cy)
            pg.mouse.down(); pg.mouse.up()
            pg.wait_for_timeout(800)
            print('CRUMBS AFTER 1 CLICK:', pg.locator('.wb-crumbs').inner_text().replace('\n', ' '), flush=True)
            print('AT POINT AFTER CLICK:', pg.evaluate(f"() => {{ const el = document.elementFromPoint({cx}, {cy}); return el ? el.className + ' | ' + (el.textContent||'').slice(0,40) : 'null'; }}"), flush=True)
            order2 = pg.evaluate("() => [...document.querySelectorAll('.wb-bot-row .wb-bot-row-name')].map(e => e.textContent)")
            print('ROW ORDER AFTER CLICK:', order2, flush=True)
            pg.mouse.down(); pg.mouse.up()
            pg.wait_for_timeout(800)
            vals = pg.evaluate("() => [...document.querySelectorAll('input[aria-label=\"Bot 新名字\"]')].map(e => e.value)")
            print('RENAME INPUTS:', vals, flush=True)
    finally:
        try:
            proc.terminate(); proc.wait(timeout=15)
        except Exception:
            try: proc.kill()
            except Exception: pass

if __name__ == '__main__':
    main()
