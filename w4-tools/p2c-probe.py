#!/usr/bin/env python3
"""P2(c) 提醒时间按账号时区换算：端到端探针。
新网关（venv-v6）+ 新数据目录，端口 8961；账号时区 Asia/Shanghai（开导向导选），
浏览器/设备时区为容器 UTC。填本机时钟 now+2h，断言：
1. 账号时区 GET /v1/a2a/settings == Asia/Shanghai；
2. 创建成功（待办已创建）；
3. API 回的 run_at（UTC）与填入的本机瞬时差 <= 6 分钟（未修时差约 +8h）；
4. run_at_local 为该瞬时的上海墙钟；
5. 截止提醒“剩余”约 1-2 小时（未修时约 10 小时）。"""
import json
import os
import re
import shutil
import socket
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
PY_GW = '/home/hatch/workspace/recovery/venv-v6/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4p2c'
PASSWORD = 'W4p2c- Probe-1'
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
    data_dir = str(EVID / 'w4-smoke-data-p2c')
    gw_log = str(EVID / 'w4-frontend-gateway-p2c.log')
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
            st = api_call(pg, 'GET', '/v1/a2a/settings')
            tz = ((st.get('json') or {}).get('timezone'))
            check('P2c 账号时区为 Asia/Shanghai', tz == 'Asia/Shanghai', f'tz={tz}')
            # 填本机时钟（UTC）now+2h
            target = datetime.now(timezone.utc) + timedelta(hours=2)
            wall = target.strftime('%Y-%m-%dT%H:%M')
            pg.evaluate("location.hash = '#/p/Reminders'")
            pg.wait_for_selector('input[aria-label="待办内容"]', timeout=60000)
            # 等账号时区加载进表单提示（acctTz 已取到）
            for _ in range(12):
                if 'Asia/Shanghai' in pg.locator('section[data-page="Reminders"]').inner_text():
                    break
                pg.wait_for_timeout(5000)
            pg.locator('input[aria-label="待办内容"]').fill('P2C时区测试')
            pg.locator('input[aria-label="待办时间"]').fill(wall)
            pg.get_by_role('button', name='创建待办').click()
            ok = False
            for _ in range(12):
                try:
                    if '待办已创建' in pg.locator('p[role="status"]').inner_text():
                        ok = True
                        break
                except Exception:
                    pass
                pg.wait_for_timeout(5000)
            check('P2c 提醒创建成功', ok, f'wall={wall}')
            r = api_call(pg, 'GET', '/v1/reminders')
            items = ((r.get('json') or {}).get('reminders') or [])
            item = next((x for x in items if x.get('title') == 'P2C时区测试'), None)
            check('P2c API 可见新建提醒', item is not None, f'n={len(items)}')
            if item is not None:
                run_at = str(item.get('run_at') or '')
                run_local = str(item.get('run_at_local') or '')
                try:
                    got = datetime.fromisoformat(run_at)
                    if got.tzinfo is None:
                        got = got.replace(tzinfo=timezone.utc)
                    diff_min = abs((got - target).total_seconds()) / 60.0
                except Exception as e:
                    diff_min = 9999
                    print(f'DIAG run_at parse fail: {run_at} {e}', flush=True)
                check('P2c run_at 与填入瞬时差<=6分钟', diff_min <= 6, f'run_at={run_at} wall={wall} diff_min={diff_min:.1f}')
                # 上海墙钟 = UTC+8
                expect_local = (target + timedelta(hours=8)).strftime('%Y-%m-%dT%H:%M')
                check('P2c run_at_local 为上海墙钟', run_local.startswith(expect_local), f'run_at_local={run_local} expect~{expect_local}')
                # 截止提醒“剩余”小时数：只读第二张表（dueSoon 表），
                # 避开“24 小时内到期”的小节标题文案（旧正则误取 24）
                tables = pg.locator('section[data-page="Reminders"] table')
                assert tables.count() >= 2, f'expected >=2 tables, got {tables.count()}'
                due_txt = tables.nth(1).inner_text()
                m = re.search(r'P2C时区测试.*?(\d+)\s*小时', due_txt, re.S)
                hrs = int(m.group(1)) if m else -1
                check('P2c 剩余约1-2小时', hrs in (1, 2), f'hrs={hrs} due_txt={due_txt[:160]!r}')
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
