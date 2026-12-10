#!/usr/bin/env python3
"""E5s2 attachment debug: reproduce 440/441/442 chip behaviour in isolation.
Fresh gateway 8961 + fresh data dir. Dumps last user-msg HTML at several delays."""
import json, os, shutil, signal, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLONE = HERE.parent
REBUILD = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PORT = 8961
BASE = f'http://127.0.0.1:{PORT}/'
DATA = REBUILD / 'w4-smoke-data-e5s2dbg'
LOG = REBUILD / 'w4-e5s2dbg-walk.log'
GWLOG = REBUILD / 'w4-frontend-gateway-e5s2dbg.log'
VENV = Path('/home/hatch/workspace/recovery/venv-v6/bin/python')
PWVENV = Path('/home/hatch/workspace/recovery/venv-step2-early/bin/python')
ACCT, PWD = 'w4e5dbg', 'W4e5dbg!x9'

DATA.mkdir(parents=True, exist_ok=True)

env = dict(os.environ)
env['JARVIS_DATA_DIR'] = str(DATA)
env['JARVIS_ADMIN_PASSWORD'] = 'w4-admin-x9'
env['JARVIS_GATEWAY_PORT'] = str(PORT)
gw = subprocess.Popen([str(VENV), '-m', 'src.gateway'], cwd=str(CLONE),
                      stdout=open(GWLOG, 'w'), stderr=subprocess.STDOUT, env=env)

def wait_ready(timeout=1800):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(BASE + 'v1/ready', timeout=15) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(5)
    return False

ok = wait_ready()
print('gateway ready:', ok, flush=True)
if not ok:
    gw.terminate()
    sys.exit(1)

from playwright.sync_api import sync_playwright

avatar = HERE / 'w4-frontend-shots' / 'e5s1-profile.png'
if not avatar.exists():
    avatar = CLONE / 'console' / 'favicon.svg'
txt = Path('/tmp/e5dbg-note.txt')
txt.write_text('E5测试文件内容 hello debug', encoding='utf-8')

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, args=['--no-sandbox'])
    pg = br.new_page(viewport={'width': 1440, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE)
    pg.wait_for_timeout(2500)
    # first-run bootstrap: create account
    try:
        pg.locator('input[type="password"]').first.fill(PWD)
        pg.locator('button:has-text("创建")').first.click()
        pg.wait_for_timeout(2000)
    except Exception as e:
        print('bootstrap?', e, flush=True)
    pg.goto(BASE + '#/p/workbench')
    pg.wait_for_selector('.wb-composer textarea', timeout=120000)
    # create bot A
    pg.locator('.wb-new-bot-btn').click()
    pg.wait_for_selector('.wb-new-bot-name', timeout=30000)
    pg.locator('.wb-new-bot-name').fill('A-调试')
    pg.locator('button:has-text("创建")').last.click()
    pg.wait_for_selector('.wb-bot-row:has-text("A-调试")', timeout=60000)
    pg.locator('.wb-bot-row:has-text("A-调试")').first.click()
    pg.wait_for_selector('.wb-composer textarea', timeout=60000)
    pg.wait_for_timeout(1500)

    def dump(tag):
        try:
            n = pg.locator('.wb-msg-user').count()
            chips = pg.locator('.wb-msg-user .wb-attach-chip').count()
            last = pg.locator('.wb-msg-user').last.inner_html() if n else '(none)'
            print(f'[{tag}] user_msgs={n} attach_chips_in_user={chips}', flush=True)
            print(f'[{tag}] last_user_html={last[:600]}', flush=True)
        except Exception as e:
            print(f'[{tag}] dump err {e}', flush=True)

    # --- image upload ---
    with pg.expect_file_chooser() as fc:
        pg.locator('.wb-plus-btn').click()
    fc.value.set_files(str(avatar))
    att_ok = False
    for _ in range(15):
        if '待发送附件' in pg.locator('.wb-composer').inner_text():
            att_ok = True
            break
        pg.wait_for_timeout(2000)
    print('img pending chip:', att_ok, flush=True)
    if att_ok:
        n0 = pg.locator('.wb-msg-user').count()
        pg.locator('.wb-composer textarea').fill('E5图片附件测试')
        pg.locator('.wb-send-btn').click()
        for _ in range(30):
            if pg.locator('.wb-msg-user').count() > n0:
                break
            pg.wait_for_timeout(1000)
        for d in (0.5, 1.5, 3.0, 5.0):
            pg.wait_for_timeout(int(d * 1000) if d != 0.5 else 500)
            dump(f'img+{d}s')
    # --- text upload ---
    with pg.expect_file_chooser() as fc2:
        pg.locator('.wb-plus-btn').click()
    fc2.value.set_files(str(txt))
    att_ok2 = False
    for _ in range(15):
        if '待发送附件' in pg.locator('.wb-composer').inner_text():
            att_ok2 = True
            break
        pg.wait_for_timeout(2000)
    print('txt pending chip:', att_ok2, flush=True)
    if att_ok2:
        n0 = pg.locator('.wb-msg-user').count()
        pg.locator('.wb-composer textarea').fill('E5文件附件测试')
        pg.locator('.wb-send-btn').click()
        for _ in range(30):
            if pg.locator('.wb-msg-user').count() > n0:
                break
            pg.wait_for_timeout(1000)
        for d in (0.5, 1.5, 3.0, 5.0):
            pg.wait_for_timeout(int(d * 1000) if d != 0.5 else 500)
            dump(f'txt+{d}s')
    print('pageerrors:', errs, flush=True)
    br.close()
gw.terminate()
print('done', flush=True)
