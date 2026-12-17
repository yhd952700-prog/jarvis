#!/usr/bin/env python3
"""425 探针：收藏键在乐观消息与服务端历史之间是否一致；刷新后星标是否还在。"""
import json, os, shutil, socket, subprocess, time
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4probe425'
PASSWORD = 'W4probe425-test-20261210'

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
    data_dir = str(EVID / 'w4-probe-data-425')
    gw_log = str(EVID / 'w4-probe-gateway-425.log')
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
            created = False
            for _ in range(3):
                r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": "P-探针", "job": "探针"})
                if r.get('ok'):
                    created = True
                    break
                pg.wait_for_timeout(10000)
            assert created, 'bot 创建失败'
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_selector('.wb-bot-row:has-text("P-探针")', timeout=120000)
            pg.locator('.wb-bot-row:has-text("P-探针")').first.click()
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)
            pg.locator('.wb-composer textarea').fill('探针消息一')
            pg.locator('.wb-send-btn').click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(1000)
            title_opt = pg.locator('.wb-msg-user .wb-msg-time').first.get_attribute('title') or ''
            print('OPTIMISTIC time title:', title_opt, flush=True)
            # 等回复完成（thinking 消失 + bot 消息出现）
            for _ in range(40):
                if pg.locator('.wb-thinking').count() == 0 and pg.locator('.wb-msg-bot').count() > 0:
                    break
                pg.wait_for_timeout(5000)
            print('THINKING GONE, bot msgs:', pg.locator('.wb-msg-bot').count(), flush=True)
            # 服务端历史里的 user turn created_at
            sess = pg.evaluate("() => { const m = document.querySelector('.wb-chat-list'); return null; }")
            bl = api_call(pg, 'GET', '/v1/workbench/bots')
            bj = bl.get('json') or {}
            brows = bj.get('bots', []) if isinstance(bj, dict) else []
            bid = brows[0].get('id', '') if brows else ''
            hist = api_call(pg, 'GET', f'/v1/chat/history?session_id=workbench-{bid}&limit=10&offset=0')
            hj = hist.get('json') or {}
            turns = hj.get('history', []) or hj.get('messages', []) or []
            print('HISTORY turns:', [(t.get('role'), t.get('created_at'), (t.get('content') or t.get('text') or '')[:12]) for t in turns], flush=True)
            # 点收藏
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("收藏")').first.click()
            pg.wait_for_timeout(1000)
            print('FAV BTN AFTER CLICK:', pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text().replace('\n', ' | '), flush=True)
            print('LOCALSTORAGE fav:', pg.evaluate("() => Object.keys(localStorage).filter(k => k.includes('fav')).map(k => k + '=' + localStorage.getItem(k))"), flush=True)
            # 刷新再看
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_selector('.wb-bot-row:has-text("P-探针")', timeout=120000)
            pg.locator('.wb-bot-row:has-text("P-探针")').first.click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            print('AFTER RELOAD user time title:', pg.locator('.wb-msg-user .wb-msg-time').first.get_attribute('title') if pg.locator('.wb-msg-user .wb-msg-time').count() else 'NO MSG', flush=True)
            print('AFTER RELOAD actions:', pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text().replace('\n', ' | ') if pg.locator('.wb-msg-user .wb-msg-actions').count() else 'NO ACTIONS', flush=True)
    finally:
        try:
            proc.terminate(); proc.wait(timeout=15)
        except Exception:
            try: proc.kill()
            except Exception: pass

if __name__ == '__main__':
    main()
