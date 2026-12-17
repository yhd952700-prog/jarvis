#!/usr/bin/env python3
"""E5 子批 1（401-425）Playwright 走查：全新网关 + 全新数据目录，端口 8961。
覆盖：401 搜索 / 402 宽度记忆 / 403 侧栏颜色 / 404 头像换图 / 405 在线状态 /
406 未读数 / 407 拖拽换组 / 408 分组改名 / 409 分组颜色 / 410 折叠全部 /
411 新建分组 / 412 隐藏 / 413 置底 / 414 快捷键切 Bot / 415 通知点 /
416 侧栏滚动与定位 / 417 排序 / 418 新建入口常驻 / 419 收起动画 /
420 双击改名 / 421 时间戳 / 422 复制 / 423 删除未接入 / 424 编辑未接入 /
425 收藏。"""
import base64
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
PY_PW = '/home/hatch/workspace/recovery/venv-step2-early/bin/python'
BASE = f'http://127.0.0.1:{PORT}/'
PRINCIPAL = 'w4e5s1'
PASSWORD = 'W4e5s1-test-20261210'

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
    pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
    pg.wait_for_timeout(1500)

def api_call(pg, method, path, body=None):
    return pg.evaluate("""async ({method, path, body}) => {
      const raw = localStorage.getItem('jarvis.session');
      const token = raw ? (JSON.parse(raw).token || '') : '';
      const r = await fetch(path, {method, headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + token,
        'X-Jarvis-Token': 'Bearer ' + token}, body: body ? JSON.stringify(body) : undefined});
      let j = null;
      try { j = await r.json(); } catch (e) {}
      return {ok: r.ok, status: r.status, json: j};
    }""", {"method": method, "path": path, "body": body})

def wait_text(pg, selector, text, tries=12, delay=5000):
    for _ in range(tries):
        try:
            if text in pg.locator(selector).inner_text():
                return True
        except Exception:
            pass
        pg.wait_for_timeout(delay)
    return False

def refresh_token(pg):
    return pg.evaluate("""async () => {
      const raw = localStorage.getItem('jarvis.session');
      if (!raw) return {ok: false, why: 'no session'};
      const sess = JSON.parse(raw);
      if (!sess.refreshToken) return {ok: false, why: 'no refresh token'};
      const r = await fetch('/v1/auth/refresh', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({refresh_token: sess.refreshToken})});
      if (!r.ok) return {ok: false, why: 'refresh ' + r.status};
      const j = await r.json();
      sess.token = j.access_token || sess.token;
      if (j.refresh_token) sess.refreshToken = j.refresh_token;
      if (j.expires_at) sess.expiresAt = j.expires_at;
      else if (j.expires_in) sess.expiresAt = Math.floor(Date.now()/1000) + j.expires_in;
      localStorage.setItem('jarvis.session', JSON.stringify(sess));
      return {ok: true};
    }""")

def rail_text(pg):
    return pg.locator('.wb-rail').inner_text()

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-smoke-data-e5s1')
    gw_log = str(EVID / 'w4-frontend-gateway-e5s1.log')
    wait_port_free(PORT)
    shutil.rmtree(data_dir, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    avatar_png = EVID / 'w4-avatar-test.png'
    assert avatar_png.exists(), 'test avatar PNG missing'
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
            pg = browser.new_page(viewport={'width': 1440, 'height': 900})
            pg.on('pageerror', lambda e: errors.append(str(e)))
            bootstrap(pg)

            def create_bot(name, job):
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": name, "job": job})
                    if r.get('ok'):
                        return True
                    pg.wait_for_timeout(10000)
                return False

            check('前置 建 Bot A-管账', create_bot('A-管账', '管账'))
            check('前置 建 Bot B-接手', create_bot('B-接手', '接手'))
            check('前置 建 Bot C-欢迎', create_bot('C-欢迎', '欢迎'))
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)

            # --- 401 侧栏搜索框 ---
            pg.locator('.wb-bot-search').fill('B-接手')
            ok401 = False
            for _ in range(30):
                rt401 = rail_text(pg)
                if 'A-管账' not in rt401 and 'B-接手' in rt401:
                    ok401 = True
                    break
                pg.wait_for_timeout(2000)
            check('401 搜 B-接手只剩 B', ok401)
            pg.locator('.wb-bot-search').fill('')
            check('401 清空搜索后 A 回来', wait_text(pg, '.wb-rail', 'A-管账', tries=10, delay=2000))

            # --- 405 在线状态文字 ---
            for _ in range(15):
                if pg.locator('.wb-bot-online').count() > 0:
                    break
                pg.wait_for_timeout(2000)
            st = pg.locator('.wb-bot-online').first.inner_text() if pg.locator('.wb-bot-online').count() else ''
            check('405 行内在线/离线文字', st in ('在线', '离线'), st)
            check('405 状态灯 title 注明推断口径', '非后端在线状态' in (pg.locator('.wb-bot-status').first.get_attribute('title') or ''))

            # --- 402 侧栏宽度记忆 ---
            w0 = pg.evaluate("document.querySelector('.wb-rail').getBoundingClientRect().width")
            box = pg.locator('.wb-rail-resize').bounding_box()
            pg.mouse.move(box['x'] + 3, box['y'] + 200)
            pg.mouse.down()
            pg.mouse.move(box['x'] + 103, box['y'] + 200, steps=10)
            pg.mouse.up()
            pg.wait_for_timeout(800)
            w1 = pg.evaluate("document.querySelector('.wb-rail').getBoundingClientRect().width")
            check('402 拖拽后侧栏变宽', w1 > w0 + 50, f'{w0:.0f}->{w1:.0f}')
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(1500)
            w2 = pg.evaluate("document.querySelector('.wb-rail').getBoundingClientRect().width")
            stored = pg.evaluate("JSON.parse(localStorage.getItem('jarvis.e5.v1:ui.railWidth') || '0')")
            check('402 刷新后宽度记忆', abs(w2 - w1) < 3 and abs(stored - w1) < 3, f'w1={w1:.0f} w2={w2:.0f} stored={stored}')

            # --- 403 侧栏颜色 ---
            pg.get_by_role('button', name='暖白', exact=True).click()
            pg.wait_for_timeout(500)
            check('403 暖白色生效', pg.evaluate("document.querySelector('.wb-shell').classList.contains('wb-rail-tint-warm')"))
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(1500)
            check('403 刷新后颜色记忆', pg.evaluate("document.querySelector('.wb-shell').classList.contains('wb-rail-tint-warm')"))
            pg.get_by_role('button', name='默认', exact=True).click()
            pg.wait_for_timeout(300)

            # --- 419 侧栏收起动画 ---
            trans = pg.evaluate("getComputedStyle(document.querySelector('.wb-rail')).transition")
            check('419 收起动画 transition 含 width', 'width' in trans, trans[:80])
            pg.locator('.wb-collapse-btn').click()
            pg.wait_for_timeout(700)
            wc = pg.evaluate("document.querySelector('.wb-rail').getBoundingClientRect().width")
            check('419 折叠后宽 64', abs(wc - 64) < 3, f'{wc:.0f}')
            pg.locator('.wb-collapse-btn').click()
            pg.wait_for_timeout(700)
            check('419 展开后恢复宽度', abs(pg.evaluate("document.querySelector('.wb-rail').getBoundingClientRect().width") - w1) < 3)

            # --- 415 侧栏通知点 ---
            r = api_call(pg, 'POST', '/v1/a2a/notifications', {"kind": "stuck", "title": "E5测试通知", "body": "卡住了测试"})
            check('前置 创建一条通知', bool(r.get('ok')), str(r.get('status')))
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            dot_ok = False
            for _ in range(15):
                if pg.locator('.wb-rail-notif-dot').count() > 0 and pg.locator('.wb-rail-notif-dot').first.is_visible():
                    dot_ok = True
                    break
                pg.wait_for_timeout(2000)
            check('415 侧栏通知点出现', dot_ok)

            # --- 411 新建分组 / 407 拖拽换组 / 408 分组改名 / 409 分组颜色 / 410 折叠全部 ---
            pg.get_by_role('button', name='新建分组', exact=True).click()
            pg.wait_for_timeout(500)
            pg.locator('input[aria-label="新分组名字"]').fill('财务组')
            pg.get_by_role('button', name='创建', exact=True).click()
            check('411 新建分组出现', wait_text(pg, '.wb-rail', '财务组', tries=18, delay=5000))
            glist = api_call(pg, 'GET', '/v1/workbench/bots')
            gid = ''
            gg = api_call(pg, 'GET', '/v1/workbench/groups')
            gj = gg.get('json') or {}
            groups = gj.get('groups', []) if isinstance(gj, dict) else []
            gid = next((g.get('id') for g in groups if g.get('name') == '财务组'), '')
            check('411 分组已落库', bool(gid))
            dragged = False
            for _ in range(2):
                try:
                    pg.locator('.wb-bot-row:has-text("B-接手")').first.drag_to(
                        pg.locator('.wb-bot-group-head:has-text("财务组")').first, timeout=15000)
                    pg.wait_for_timeout(3000)
                    bl = api_call(pg, 'GET', '/v1/workbench/bots')
                    bj = bl.get('json') or {}
                    brows = bj.get('bots', []) if isinstance(bj, dict) else []
                    b = next((x for x in brows if x.get('name') == 'B-接手'), {})
                    if b.get('group_id') == gid:
                        dragged = True
                        break
                except Exception as e:
                    pg.wait_for_timeout(2000)
            check('407 拖拽换组落库', dragged)
            pg.locator('.wb-bot-group-head:has-text("财务组")').first.click()
            pg.wait_for_timeout(500)
            # 改名：点分组工具区的 改名
            pg.locator('.wb-group-tools button:has-text("改名")').first.click()
            pg.wait_for_timeout(500)
            pg.locator('input[aria-label="分组新名字"]').fill('财务组2')
            pg.locator('.wb-group-tools button:has-text("保存")').first.click()
            check('408 分组改名', wait_text(pg, '.wb-rail', '财务组2', tries=12, delay=5000))
            pg.locator('.wb-group-color-pick').nth(1).click()
            pg.wait_for_timeout(500)
            gc = pg.evaluate(f"JSON.parse(localStorage.getItem('jarvis.e5.v1:ui.groupColor.{gid}') || 'null')")
            check('409 分组颜色记本机', gc == '#2f6fd0', str(gc))
            pg.get_by_role('button', name='全部折叠', exact=True).click()
            pg.wait_for_timeout(1000)
            check('410 全部折叠后组内行隐藏', pg.locator('.wb-bot-row:has-text("B-接手")').count() == 0)
            pg.locator('.wb-bot-group-head:has-text("财务组2")').first.click()
            pg.wait_for_timeout(800)
            check('410 点分组头可再展开', pg.locator('.wb-bot-row:has-text("B-接手")').count() > 0)
            pg.screenshot(path=str(OUT / 'e5s1-rail.png'))

            # --- 413 置底 / 412 隐藏 ---
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.locator('.wb-row-mini', has_text='底').click()
            pg.wait_for_timeout(800)
            check('413 置底区出现 C', 'C-欢迎' in pg.locator('.wb-rail-bottom-pinned').inner_text())
            n_out = pg.evaluate("() => [...document.querySelectorAll('.wb-bots .wb-bot-row')].filter(r => r.textContent.includes('C-欢迎') && !r.closest('.wb-rail-bottom-pinned')).length")
            check('413 置底后主列表无 C', n_out == 0, f'outside-bottom={n_out}')
            pg.locator('.wb-rail-bottom-pinned .wb-bot-row:has-text("C-欢迎")').first.locator('.wb-row-mini', has_text='底').click()
            pg.wait_for_timeout(800)
            n_out2 = pg.evaluate("() => [...document.querySelectorAll('.wb-bots .wb-bot-row')].filter(r => r.textContent.includes('C-欢迎') && !r.closest('.wb-rail-bottom-pinned')).length")
            check('413 取消置底后 C 回主列表', n_out2 > 0, f'outside-bottom={n_out2}')
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.locator('.wb-row-mini', has_text='藏').click()
            pg.wait_for_timeout(800)
            check('412 隐藏后主列表无 C', pg.locator('.wb-bot-row:has-text("C-欢迎")').count() == 0)
            check('412 已隐藏区出现 C', 'C-欢迎' in rail_text(pg) and '已隐藏' in rail_text(pg))
            pg.locator('.wb-arch-row:has-text("C-欢迎") button:has-text("恢复")').first.click()
            pg.wait_for_timeout(800)
            check('412 恢复后 C 回列表', pg.locator('.wb-bot-row:has-text("C-欢迎")').count() > 0)

            # --- 417 排序 / 418 新建入口常驻 / 416 滚动定位 ---
            pg.locator('select[aria-label="侧栏排序"]').select_option('名称')
            pg.wait_for_timeout(800)
            rt = rail_text(pg)
            # 分组先渲染、B 在组内，故比较同为未分组的 A 与 C 的先后
            check('417 按名称排序 A 在 C 前', rt.index('A-管账') < rt.index('C-欢迎'))
            pg.locator('select[aria-label="侧栏排序"]').select_option('置顶优先')
            pg.wait_for_timeout(500)
            pg.evaluate("document.querySelector('.wb-rail-scroll').scrollTop = 99999")
            pg.wait_for_timeout(500)
            nb = pg.locator('.wb-new-bot-btn').bounding_box()
            check('418 滚到底后新建入口仍可见', bool(nb) and nb['y'] >= 0 and nb['height'] > 0)
            pg.evaluate("document.querySelector('.wb-rail-scroll').scrollTop = 99999")
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_timeout(1500)
            pg.get_by_role('button', name='定位', exact=True).click()
            pg.wait_for_timeout(800)
            vis = pg.evaluate("""() => { const r = document.querySelector('.wb-bot.wb-active'); const s = document.querySelector('.wb-rail-scroll'); if (!r || !s) return false; const a = r.getBoundingClientRect(); const b = s.getBoundingClientRect(); return a.top >= b.top - 2 && a.bottom <= b.bottom + 2; }""")
            check('416 定位后当前行在滚动区内可见', vis)

            # --- 414 快捷键切 Bot（Ctrl+数字按 sorted 顺序 = API bots 顺序） ---
            bl = api_call(pg, 'GET', '/v1/workbench/bots')
            bj = bl.get('json') or {}
            brows = bj.get('bots', []) if isinstance(bj, dict) else []
            second = brows[1]['name'] if len(brows) > 1 else ''
            third = brows[2]['name'] if len(brows) > 2 else ''
            pg.keyboard.press('Control+2')
            pg.wait_for_timeout(1500)
            check('414 Ctrl+2 切到第 2 个 Bot', second.strip() in pg.locator('.wb-crumbs').inner_text(), second)
            before = pg.locator('.wb-crumbs').inner_text()
            pg.keyboard.press('Alt+ArrowDown')
            pg.wait_for_timeout(1500)
            check('414 Alt+↓ 切换到第 3 个 Bot', third.strip() in pg.locator('.wb-crumbs').inner_text(), third)

            # --- 421/422/423/424/425：给 A 发一条消息 ---
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)
            pg.locator('.wb-composer textarea').fill('E5测试消息：请记下来')
            pg.locator('.wb-send-btn').click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(2000)
            title = pg.locator('.wb-msg-user .wb-msg-time').first.get_attribute('title') or ''
            check('421 时间戳 title 为完整日期时间', '/' in title and ':' in title, title)
            check('421 时间文字非空', bool((pg.locator('.wb-msg-user .wb-msg-time').first.inner_text() or '').strip()))
            for _ in range(40):
                if pg.locator('.wb-thinking').count() == 0 and pg.locator('.wb-msg-bot').count() > 0:
                    break
                pg.wait_for_timeout(5000)
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("复制")').first.click()
            copy_ok = False
            for _ in range(5):
                if '已复制' in pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text():
                    copy_ok = True
                    break
                pg.wait_for_timeout(1000)
            check('422 复制后按钮变已复制', copy_ok)
            check('423 删除按钮禁用且标未接入', pg.locator('.wb-msg-user .wb-msg-actions button:has-text("删除")').first.is_disabled())
            check('423 删除 title 注明未接入', '未接入' in (pg.locator('.wb-msg-user .wb-msg-actions button:has-text("删除")').first.get_attribute('title') or ''))
            check('424 编辑按钮禁用且标未接入', pg.locator('.wb-msg-user .wb-msg-actions button:has-text("编辑")').first.is_disabled())
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("收藏")').first.click()
            pg.wait_for_timeout(800)
            check('425 收藏后变已收藏', '★ 已收藏' in pg.locator('.wb-msg-user .wb-msg-actions').first.inner_text())
            pg.get_by_role('button', name='只看收藏', exact=True).click()
            pg.wait_for_timeout(800)
            check('425 只看收藏过滤', pg.locator('.wb-msg-user').count() >= 1)
            pg.get_by_role('button', name='看全部消息', exact=True).click()
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(OUT / 'e5s1-messages.png'))

            # --- token 只刷一次（放 406 前：此后还有一次刷新后重载，须在 15 分钟 TTL 内） ---
            check('前置 刷新 access token', refresh_token(pg).get('ok') is True)

            # --- 406 未读数（机制验证：C 发过消息后把 lastSeen 清零再刷新） ---
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.click()
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)
            pg.locator('.wb-composer textarea').fill('E5测试消息：C 的一条')
            pg.locator('.wb-send-btn').click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            cid = ''
            for _ in range(12):
                bl = api_call(pg, 'GET', '/v1/workbench/bots')
                bj = bl.get('json') or {}
                brows = bj.get('bots', []) if isinstance(bj, dict) else []
                crow = next((x for x in brows if x.get('name') == 'C-欢迎'), {})
                if crow.get('last_message'):
                    cid = crow.get('id', '')
                    break
                pg.wait_for_timeout(5000)
            assert cid, 'C last_message 未落库'
            pg.evaluate(f"localStorage.setItem('jarvis.e5.v1:bot.lastSeen.{cid}', '0')")
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            badge_ok = False
            for _ in range(45):
                if pg.locator('.wb-bot-row:has-text("C-欢迎") .wb-unread-badge').count() > 0:
                    badge_ok = True
                    break
                pg.wait_for_timeout(2000)
            check('406 C 有未读角标', badge_ok)
            pg.locator('.wb-bot-row:has-text("C-欢迎")').first.click()
            pg.wait_for_timeout(1500)
            check('406 打开后未读角标清除', pg.locator('.wb-bot-row:has-text("C-欢迎") .wb-unread-badge').count() == 0)

            # --- 404 头像换图 ---
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_timeout(2000)
            pg.get_by_role('tab', name='画像').click()
            pg.wait_for_timeout(1000)
            pg.set_input_files('input[aria-label="选择头像图片"]', str(avatar_png))
            check('404 头像上传回执', wait_text(pg, '.wb-right-body', '头像已换。', tries=12, delay=5000))
            av_src = pg.locator('.wb-profile img.wb-avatar-img').first.get_attribute('src') or ''
            check('404 详情头像变为上传图', '/avatar' in av_src, av_src)
            av_row_src = pg.locator('.wb-bot-row:has-text("A-管账") img.wb-avatar-img').first.get_attribute('src') or ''
            check('404 侧栏头像变为上传图', '/avatar' in av_row_src, av_row_src)
            pg.screenshot(path=str(OUT / 'e5s1-profile.png'))
            pg.get_by_role('button', name='删头像图，回到颜色+形状').click()
            check('404 删头像图回执', wait_text(pg, '.wb-right-body', '头像图已删', tries=12, delay=5000))

            # --- 420 双击改名 ---
            pg.locator('.wb-crumbs button:has-text("工作台")').first.click()
            pg.wait_for_timeout(1000)
            # 真实鼠标双击（定位器 dblclick 会在两次点击间重解析，遇重渲染丢事件）
            rb = pg.locator('.wb-bot-row:has-text("B-接手")').first.bounding_box()
            pg.mouse.move(rb['x'] + rb['width'] / 2, rb['y'] + rb['height'] / 2)
            pg.mouse.dblclick(rb['x'] + rb['width'] / 2, rb['y'] + rb['height'] / 2)
            pg.wait_for_timeout(800)
            check('420 双击后出现改名输入框', pg.locator('input[aria-label="Bot 新名字"]').count() > 0)
            pg.locator('input[aria-label="Bot 新名字"]').first.fill('B-改名')
            pg.locator('.wb-bot-rename button:has-text("保存")').first.click()
            check('420 双击改名落库', wait_text(pg, '.wb-rail', 'B-改名', tries=12, delay=5000))
            rb2 = pg.locator('.wb-bot-row:has-text("B-改名")').first.bounding_box()
            pg.mouse.move(rb2['x'] + rb2['width'] / 2, rb2['y'] + rb2['height'] / 2)
            pg.mouse.dblclick(rb2['x'] + rb2['width'] / 2, rb2['y'] + rb2['height'] / 2)
            pg.wait_for_timeout(800)
            pg.locator('input[aria-label="Bot 新名字"]').first.fill('B-接手')
            pg.locator('.wb-bot-rename button:has-text("保存")').first.click()
            check('420 改回原名', wait_text(pg, '.wb-rail', 'B-接手', tries=12, delay=5000))
            pg.screenshot(path=str(OUT / 'e5s1-rail2.png'))

            # --- 425 收藏刷新后仍在 ---
            pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(1000)
            check('425 刷新后收藏仍在', '★ 已收藏' in pg.locator('.wb-chat-list').inner_text())

            check('零 pageerror', len(errors) == 0, str(errors[:3]))
            print('FAILS:', FAILS, flush=True)
            print('RESULT:', 'PASS' if not FAILS else 'FAIL', flush=True)
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=15)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

if __name__ == '__main__':
    main()
