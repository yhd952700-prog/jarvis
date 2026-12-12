#!/usr/bin/env python3
"""P2(d) 离席锁解锁回工作台：端到端探针。
新网关（venv-v6）+ 新数据目录，端口 8961。先到提醒页（非工作台），
API 直接锁屏，等锁屏出现后输密码解锁，断言：
1. 锁前在 #/p/Reminders；
2. 解锁后 location.hash == '#/p/workbench'；
3. 工作台已渲染（.wb-new-bot-btn 在位），锁屏已消失。
旧行为只去遮罩、留在锁前页面，本探针会 FAIL 在第 2 项。"""
import json
import os
import shutil
import socket
import subprocess
import time
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4p2d'
PASSWORD = 'W4p2dProbe1'
PASSES = []
FAILS = []

def check(name, ok, info=''):
    (PASSES if ok else FAILS).append(name)
    print(f'{"PASS" if ok else "FAIL"} {name} {info}', flush=True)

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

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-smoke-data-p2d')
    gw_log = str(EVID / 'w4-frontend-gateway-p2d.log')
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
    errors = []
    try:
        assert wait_ready(PORT), 'gateway not ready'
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            bootstrap(pg)
            pg.evaluate("location.hash = '#/p/Reminders'")
            pg.wait_for_selector('section[data-page="Reminders"]', timeout=60000)
            h0 = pg.evaluate("location.hash")
            check('P2d 锁前在提醒页', h0 == '#/p/Reminders', f'hash={h0}')
            r = api_call(pg, 'POST', '/v1/auth/lock', {})
            check('P2d API 锁屏成功', r.get('ok'), f"status={r.get('status')}")
            locked = False
            for _ in range(18):
                try:
                    if pg.locator('.os-lock').count() > 0 and pg.locator('.os-lock').first.is_visible():
                        locked = True
                        break
                except Exception:
                    pass
                pg.wait_for_timeout(5000)
            check('P2d 锁屏出现', locked)
            if locked:
                pg.locator('#lock-password').fill(PASSWORD)
                pg.get_by_role('button', name='解锁继续').click()
                ok = False
                for _ in range(12):
                    try:
                        if pg.locator('.os-lock').count() == 0:
                            ok = True
                            break
                    except Exception:
                        pass
                    pg.wait_for_timeout(5000)
                check('P2d 锁屏消失', ok)
                h1 = pg.evaluate("location.hash")
                check('P2d 解锁后回工作台', h1 == '#/p/workbench', f'hash={h1}')
                wb = False
                for _ in range(6):
                    try:
                        if pg.locator('.wb-new-bot-btn').count() > 0:
                            wb = True
                            break
                    except Exception:
                        pass
                    pg.wait_for_timeout(5000)
                check('P2d 工作台已渲染', wb)
            print('PROBE_RESULT', {'passes': len(PASSES), 'fails': len(FAILS), 'pageerrors': errors}, flush=True)
            print('RESULT:', 'PASS' if not FAILS else 'FAIL', flush=True)
            raise SystemExit(0 if not FAILS else 1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except Exception:
            proc.kill()

if __name__ == '__main__':
    main()
