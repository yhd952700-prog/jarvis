#!/usr/bin/env python3
"""Debug repro for E5 s1 walk7 fails: 401 search, 406 unread, 422 copy, 425 fav.
Fresh gateway + fresh data dir, port 8961. Prints DOM/localStorage facts."""
import os, shutil, socket, subprocess, time
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4dbg1'
PASSWORD = 'W4dbg1-test-20261210'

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

def main():
    from playwright.sync_api import sync_playwright
    import sys
    sys.path.insert(0, str(ROOT / 'w4-tools'))
    # reuse bootstrap/api helpers by exec of walk file up to main() def
    src = (ROOT / 'w4-tools' / 'w4-e5s1-playwright.py').read_text()
    ns = {}
    exec(src.split('def main():')[0], ns)
    bootstrap = ns['bootstrap']; api_call = ns['api_call']; check = ns['check']
    data_dir = str(EVID / 'w4-debug-data-e5s1')
    gw_log = str(EVID / 'w4-debug-gateway.log')
    wait_port_free(PORT)
    shutil.rmtree(data_dir, ignore_errors=True)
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
    try:
        assert wait_ready(PORT), 'gateway not ready'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            pg = browser.new_page(viewport={'width': 1440, 'height': 900})
            pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:200], flush=True))
            bootstrap(pg)
            def create_bot(name, job):
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": name, "job": job})
                    if r.get('ok'):
                        return True
                    pg.wait_for_timeout(10000)
                return False
            print('create A', create_bot('A-管账', '管账'), flush=True)
            print('create C', create_bot('C-欢迎', '欢迎'), flush=True)
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)

            # --- 401 repro: search C ---
            pg.locator('.wb-bot-search').fill('C-欢迎')
            pg.wait_for_timeout(1500)
            rt = pg.locator('.wb-rail').inner_text()
            print('401 rail has A:', 'A-管账' in rt, '| has C:', 'C-欢迎' in rt, flush=True)
            print('401 rail text:', repr(rt[:600]), flush=True)
            print('401 recentIds:', pg.evaluate("localStorage.getItem('jarvis.e4.v1:recentBots') || JSON.stringify(localStorage.getItem('jarvis.e4.v1:recent')||'')"), flush=True)
            print('401 all e5/e4 keys:', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('e4')||k.includes('e5')||k.includes('recent'))"), flush=True)
            pg.locator('.wb-bot-search').fill('')
            pg.wait_for_timeout(1000)

            # --- 406 repro: send to C, check last_message, set lastSeen 0, reload ---
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.click()
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)
            pg.locator('.wb-composer textarea').fill('DBG消息：C 的一条')
            pg.locator('.wb-send-btn').click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(2000)
            cid = ''
            lm = None
            for _ in range(12):
                bl = api_call(pg, 'GET', '/v1/workbench/bots')
                bj = bl.get('json') or {}
                brows = bj.get('bots', []) if isinstance(bj, dict) else []
                crow = next((x for x in brows if x.get('name') == 'C-欢迎'), {})
                if crow.get('last_message'):
                    cid = crow.get('id', ''); lm = crow.get('last_message'); break
                pg.wait_for_timeout(5000)
            print('406 cid:', cid, 'last_message:', lm, flush=True)
            print('406 lastSeen before:', pg.evaluate(f"localStorage.getItem('jarvis.e5.v1:bot.lastSeen.{cid}')"), flush=True)
            pg.evaluate(f"localStorage.setItem('jarvis.e5.v1:bot.lastSeen.{cid}', '0')")
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(3000)
            print('406 after reload lastSeen:', pg.evaluate(f"localStorage.getItem('jarvis.e5.v1:bot.lastSeen.{cid}')"), flush=True)
            bl = api_call(pg, 'GET', '/v1/workbench/bots')
            bj = bl.get('json') or {}
            brows = bj.get('bots', []) if isinstance(bj, dict) else []
            crow = next((x for x in brows if x.get('name') == 'C-欢迎'), {})
            print('406 after reload bots API C last_message:', crow.get('last_message'), flush=True)
            print('406 badge count:', pg.locator('.wb-bot-row:has-text("C-欢迎") .wb-unread-badge').count(), flush=True)
            print('406 rail snippet:', repr(pg.locator('.wb-rail').inner_text()[:800]), flush=True)

            # --- 425/422 repro on A ---
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)
            pg.locator('.wb-composer textarea').fill('DBG消息：A 的一条')
            pg.locator('.wb-send-btn').click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(2000)
            print('425 msg-user count:', pg.locator('.wb-msg-user').count(), flush=True)
            for i in range(pg.locator('.wb-msg-user').count()):
                el = pg.locator('.wb-msg-user').nth(i)
                print(f'425 user[{i}] text:', repr(el.locator('.wb-msg-text').inner_text()[:80]),
                      '| actions:', repr(el.locator('.wb-msg-actions').inner_text()), flush=True)
            print('425 fav keys before:', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('fav'))"), flush=True)
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("收藏")').first.click()
            pg.wait_for_timeout(800)
            print('425 after fav click actions[0]:', repr(pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text()), flush=True)
            print('425 fav keys after:', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('fav'))"), flush=True)
            print('425 fav values:', pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('fav')).map(k=>k+'='+localStorage.getItem(k))"), flush=True)
            # copy sampling
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("复制")').first.click()
            for k in range(6):
                print(f'422 t={k*300}ms actions[0]:', repr(pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text()), flush=True)
                pg.wait_for_timeout(300)
            # reselect C then A, check fav persists
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.click()
            pg.wait_for_timeout(1500)
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(1000)
            print('425 after reselect user count:', pg.locator('.wb-msg-user').count(), flush=True)
            for i in range(pg.locator('.wb-msg-user').count()):
                el = pg.locator('.wb-msg-user').nth(i)
                print(f'425 reselect user[{i}] actions:', repr(el.locator('.wb-msg-actions').inner_text()), flush=True)
            print('DBG DONE', flush=True)
    finally:
        try:
            proc.terminate(); proc.wait(timeout=15)
        except Exception:
            try: proc.kill()
            except Exception: pass

if __name__ == '__main__':
    main()
