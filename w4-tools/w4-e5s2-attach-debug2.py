#!/usr/bin/env python3
"""Browser-only attachment debug against the ALREADY-RUNNING 8080 gateway.
No gateway boot, no data-dir wipe. Bootstrap w4e5dbg, bot A-调试, img+txt."""
import sys, time
from pathlib import Path

BASE = 'http://127.0.0.1:8080/'
ROOT = Path('/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5')
EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')
PWD = 'W4e5dbg!x9'
avatar = EVID / 'w4-avatar-test.png'
txt = Path('/tmp/e5dbg-note.txt')
txt.write_text('E5测试文件内容 hello debug', encoding='utf-8')

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    br = p.chromium.launch(headless=True, args=['--no-sandbox'])
    pg = br.new_page(viewport={'width': 1440, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    ok = False
    for attempt in range(3):
        try:
            pg.goto(BASE, wait_until='domcontentloaded', timeout=180000)
            ok = True
            break
        except Exception as e:
            print('goto attempt', attempt + 1, 'failed', str(e)[:100], flush=True)
            pg.wait_for_timeout(20000)
    assert ok, 'goto failed'
    # bootstrap (first run) or login (account already exists from a prior run)
    pg.wait_for_timeout(3000)
    try:
        pg.wait_for_selector('input', timeout=60000)
    except Exception:
        print('no input rendered after goto', flush=True)
    tab_login = pg.get_by_role('tab', name='登录', exact=True)
    boot = pg.get_by_role('button', name='创建本机账号', exact=True)
    if tab_login.count() > 0:
        # 已有账号：走登录分支（登录页也含“创建本机账号”按钮，须先判登录）
        tab_login.click()
        pg.wait_for_timeout(1000)
        ins = pg.query_selector_all('input')
        texts = [i for i in ins if i.get_attribute('type') in ('text', None)]
        pwds = [i for i in ins if i.get_attribute('type') == 'password']
        texts[0].fill('w4e5dbg')
        pwds[0].fill(PWD)
        pg.get_by_role('button', name='登录', exact=True).click(timeout=30000)
        # 登录后全新浏览器无 localStorage，可能弹出时区向导：按 bootstrap 同款流程走完
        try:
            pg.wait_for_selector("button:has-text('保存时区')", timeout=30000)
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
            if done:
                done.click()
        except Exception:
            print('no timezone wizard after login', flush=True)
        print('after login url=', pg.url, flush=True)
    elif boot.count() > 0:
        ins = pg.query_selector_all('input')
        texts = [i for i in ins if i.get_attribute('type') in ('text', None)]
        pwds = [i for i in ins if i.get_attribute('type') == 'password']
        texts[0].fill('w4e5dbg')
        pwds[0].fill(PWD)
        if len(pwds) >= 2:
            pwds[1].fill(PWD)
        boot.click(timeout=30000)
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
                    done = c
                    break
            except Exception:
                pass
            pg.wait_for_timeout(500)
        done.click()
    # 登录/注册点击后可能仍在途：先等 composer 90s（完成后自动进工作台），再 goto 兜底
    try:
        pg.wait_for_selector('.wb-composer textarea', timeout=90000)
    except Exception:
        print('composer not visible after auth, goto workbench', flush=True)
        pg.goto(BASE + '#/p/workbench')
        pg.wait_for_selector('.wb-composer textarea', timeout=180000)
    # 空 Bot 列表时工作台自动弹出新建对话框：已开则直接用，不再点按钮（会被 backdrop 拦截）
    try:
        pg.wait_for_selector('.wb-new-bot-name', timeout=5000)
    except Exception:
        pg.locator('.wb-new-bot-btn').click()
        pg.wait_for_selector('.wb-new-bot-name', timeout=90000)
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
            print(f'[{tag}] last_user_html={last[:700]}', flush=True)
        except Exception as e:
            print(f'[{tag}] dump err {e}', flush=True)

    for label, f in (('img', avatar), ('txt', txt)):
        with pg.expect_file_chooser() as fc:
            pg.locator('.wb-plus-btn').click()
        fc.value.set_files(str(f))
        att_ok = False
        for _ in range(15):
            if '待发送附件' in pg.locator('.wb-composer').inner_text():
                att_ok = True
                break
            pg.wait_for_timeout(2000)
        print(label, 'pending chip:', att_ok, flush=True)
        if att_ok:
            n0 = pg.locator('.wb-msg-user').count()
            pg.locator('.wb-composer textarea').fill('E5图片附件测试' if label == 'img' else 'E5文件附件测试')
            pg.locator('.wb-send-btn').click()
            for _ in range(30):
                if pg.locator('.wb-msg-user').count() > n0:
                    break
                pg.wait_for_timeout(1000)
            for d in (0.5, 1.5, 3.0, 5.0):
                pg.wait_for_timeout(500 if d == 0.5 else int(d * 1000))
                dump(f'{label}+{d}s')
    print('pageerrors:', errs, flush=True)
    br.close()
print('done', flush=True)
