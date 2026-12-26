#!/usr/bin/env python3
"""E5 子批 2（426-450）Playwright 走查：全新网关 + 全新数据目录，端口 8961。
覆盖：426 对话置顶消息 / 427 对话备注 / 428 对话归档 / 429 对话分享 /
430 对话打印 / 431 输入框放大 / 432 输入框字数 / 433 换行发消息 /
434 输入框提示 / 435 表情回应 / 436 消息翻译未接入 / 437 消息朗读 /
438 代码块复制 / 439 表格导出 / 440 图片放大 / 441 图片下载 /
442 文件预览 / 443 链接预览 / 444 语音消息未接入 / 445 视频消息未接入 /
446 画像编辑 / 447 Bot 简介 / 448 Bot 创建时间 / 449 Bot 任务数 /
450 Bot 成功率 / 451 平均花费 / 452 最近活跃 / 453 详情页标签 /
454 技能列表 / 455 例行程序列表 / 456 电脑状态 / 457 电脑打开 /
458 声音设置 / 459 语言设置 / 460 Bot 问候语 / 461 回复长度 /
462 记忆开关 / 463 记忆清理 / 464 Bot 停用 / 465 Bot 删除。"""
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
PRINCIPAL = 'w4e5s2'
PASSWORD = 'W4e5s2-test-20261210'

PASSES = []
FAILS = []

BACKUP_LOG = '/tmp/w4-e5s2-walk-backup.log'

def check(name, ok, info=''):
    (PASSES if ok else FAILS).append(name)
    line = f'{"PASS" if ok else "FAIL"} {name} {info}'
    try:
        print(line, flush=True)
    except Exception:
        pass
    try:
        with open(BACKUP_LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass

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
    # walk2 fix: fetch in-page evaluate can wedge forever when the gateway stalls
    # (audit-lock contention); use Python urllib with a real socket timeout instead.
    # Token is read fresh from localStorage each call (sync JS, no network) so a
    # refreshed access token never goes stale.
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
        with urllib.request.urlopen(req, timeout=20) as r:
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

def wait_text(pg, selector, text, tries=12, delay=5000):
    for _ in range(tries):
        try:
            if text in pg.locator(selector).inner_text():
                return True
        except Exception:
            pass
        pg.wait_for_timeout(delay)
    return False

def send_msg(pg, text):
    n0 = pg.locator('.wb-msg-user').count()
    pg.locator('.wb-composer textarea').fill(text)
    pg.locator('.wb-send-btn').click()
    for _ in range(24):
        if pg.locator('.wb-msg-user').count() > n0:
            return True
        pg.wait_for_timeout(5000)
    return False

def click_bot_row(pg, name, tries=24, delay=5000):
    # walk7 行 230 教训：重载后 Bot 列表慢出，直接 click 30s 超时崩溃；轮询等行出现再点
    for _ in range(tries):
        if pg.locator(f'.wb-bot-row:has-text("{name}")').count() > 0:
            pg.locator(f'.wb-bot-row:has-text("{name}")').first.click()
            return True
        pg.wait_for_timeout(delay)
    print(f'DIAG bot row missing {name}', flush=True)
    return False

def wait_bot_reply(pg, tries=40, delay=5000):
    for _ in range(tries):
        if pg.locator('.wb-thinking').count() == 0 and pg.locator('.wb-msg-bot').count() > 0:
            return True
        pg.wait_for_timeout(delay)
    return False

def main():
    from playwright.sync_api import sync_playwright
    data_dir = str(EVID / 'w4-smoke-data-e5s2')
    gw_log = str(EVID / 'w4-frontend-gateway-e5s2.log')
    wait_port_free(PORT)
    shutil.rmtree(data_dir, ignore_errors=True)
    OUT.mkdir(parents=True, exist_ok=True)
    avatar_png = EVID / 'w4-avatar-test.png'
    assert avatar_png.exists(), 'test avatar PNG missing'
    txt_file = EVID / 'w4-test-file.txt'
    txt_file.write_text('E5测试文件内容：管账用红色文件夹\n第二行', encoding='utf-8')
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
            ctx = browser.new_context(viewport={'width': 1440, 'height': 900},
                                      permissions=['clipboard-read', 'clipboard-write'])
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            bootstrap(pg)

            def create_bot(name, job):
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/workbench/bots', {"name": name, "job": job})
                    if r.get('ok'):
                        return True
                    pg.wait_for_timeout(10000)
                return False

            def bot_id(name):
                # walk3: 单次 GET 在高负载下可超时/空表，重试 3 次再认空
                for _ in range(3):
                    bl = api_call(pg, 'GET', '/v1/workbench/bots')
                    bj = bl.get('json') or {}
                    brows = bj.get('bots', []) if isinstance(bj, dict) else []
                    row = next((x for x in brows if x.get('name') == name), {})
                    if row.get('id'):
                        return row.get('id', '')
                    print('DIAG bot_id retry', name, 'status', bl.get('status'), flush=True)
                    pg.wait_for_timeout(5000)
                return ''

            check('前置 建 Bot A-管账', create_bot('A-管账', '管账'))
            check('前置 建 Bot B-接手', create_bot('B-接手', '接手'))
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)
            check('前置 选 Bot A 行在位', click_bot_row(pg, 'A-管账'))
            pg.wait_for_selector('.wb-composer textarea', timeout=60000)

            # --- 434 输入框提示 / 432 字数 / 431 放大 ---
            ph = pg.locator('.wb-composer textarea').get_attribute('placeholder') or ''
            check('434 输入框提示含 Bot 名', 'A-管账' in ph, ph)
            pg.locator('.wb-composer textarea').fill('E5字数测试abc')
            check('432 输入框旁显示字数', '字' in pg.locator('.wb-composer-foot').inner_text())
            pg.locator('.wb-composer textarea').fill('')
            pg.get_by_role('button', name='放大输入框', exact=True).click()
            pg.wait_for_timeout(400)
            check('431 放大输入框加 class', 'wb-composer-large' in (pg.locator('.wb-composer textarea').get_attribute('class') or ''))
            pg.get_by_role('button', name='恢复输入框', exact=True).click()
            pg.wait_for_timeout(400)
            check('431 恢复输入框去 class', 'wb-composer-large' not in (pg.locator('.wb-composer textarea').get_attribute('class') or ''))

            # --- 433 换行发消息 ---
            pg.locator('select[aria-label="发送方式"]').select_option('Ctrl+回车发送')
            pg.wait_for_timeout(300)
            n0 = pg.locator('.wb-msg-user').count()
            pg.locator('.wb-composer textarea').fill('E5换行测试')
            pg.locator('.wb-composer textarea').press('Enter')
            pg.wait_for_timeout(800)
            check('433 Ctrl+回车模式下单按回车不发送', pg.locator('.wb-msg-user').count() == n0)
            pg.locator('.wb-composer textarea').press('Control+Enter')
            sent433 = False
            for _ in range(12):
                if pg.locator('.wb-msg-user').count() > n0:
                    sent433 = True
                    break
                pg.wait_for_timeout(5000)
            check('433 Ctrl+回车发送成功', sent433)
            pg.locator('select[aria-label="发送方式"]').select_option('回车发送')
            pg.wait_for_timeout(300)

            # --- 首条消息 + 等模型回复（供 437 / 用量 / 记忆） ---
            check('前置 发首条消息', send_msg(pg, 'E5测试消息：请记下来'))
            reply_ok = wait_bot_reply(pg)
            check('前置 等模型回复', reply_ok)
            if not reply_ok:
                try:
                    print('DIAG no-bot-reply chat:', pg.locator('.wb-chat').inner_text()[-500:], flush=True)
                except Exception:
                    pass

            # --- 426 置顶 / 435 表情 / 436 翻译 ---
            pg.locator('.wb-msg-user:has-text("E5测试消息") .wb-msg-actions button:has-text("置顶")').first.click()
            pg.wait_for_timeout(800)
            check('426 置顶后置顶区出现', pg.locator('.wb-pinned-msgs').count() > 0 and 'E5测试消息' in pg.locator('.wb-pinned-msgs').inner_text())
            pg.locator('.wb-pinned-msgs button:has-text("取消置顶")').first.click()
            pg.wait_for_timeout(800)
            check('426 取消置顶后置顶区消失', pg.locator('.wb-pinned-msgs').count() == 0)
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("👍")').first.click()
            pg.wait_for_timeout(500)
            check('435 点 👍 后 aria-pressed', pg.locator('.wb-msg-user .wb-msg-actions button:has-text("👍")').first.get_attribute('aria-pressed') == 'true')
            pg.locator('.wb-msg-user .wb-msg-actions button:has-text("👍")').first.click()
            pg.wait_for_timeout(500)
            check('435 再点 👍 取消回应', pg.locator('.wb-msg-user .wb-msg-actions button:has-text("👍")').first.get_attribute('aria-pressed') == 'false')
            tr = pg.locator('.wb-msg-user .wb-msg-actions button:has-text("翻译")').first
            check('436 翻译按钮禁用且标未接入', tr.is_disabled() and '未接入' in (tr.get_attribute('title') or ''))

            # --- 429 分享 / 427 备注 / 428 归档 / 430 打印 ---
            pg.get_by_role('button', name='分享对话', exact=True).click()
            check('429 分享对话回执', wait_text(pg, '.wb-chat', '对话文本已复制', tries=6, delay=2000))
            pg.get_by_role('button', name='对话备注', exact=True).click()
            pg.wait_for_timeout(500)
            pg.locator('textarea[aria-label="对话备注"]').fill('E5测试备注')
            pg.wait_for_timeout(500)
            check('427 备注写进本机存储', pg.locator('textarea[aria-label="对话备注"]').input_value() == 'E5测试备注' and pg.evaluate("Object.keys(localStorage).some(k => k.startsWith('jarvis.e5.v1:chat.note.') && (localStorage.getItem(k) || '').includes('E5测试备注'))"))
            pg.get_by_role('button', name='归档对话', exact=True).click()
            check('428 归档对话回执', wait_text(pg, '.wb-chat', '对话已归档', tries=6, delay=2000))
            check('428 侧栏已归档对话区出现 A', 'A-管账' in pg.locator('.wb-rail').inner_text() and '已归档对话' in pg.locator('.wb-rail').inner_text())
            pg.locator('.wb-arch-row:has-text("A-管账") button:has-text("恢复")').first.click()
            pg.wait_for_timeout(800)
            check('428 恢复后归档区消失', '已归档对话' not in pg.locator('.wb-rail').inner_text())
            pg.evaluate("window.print = () => { window.__printed = true; }")
            pg.get_by_role('button', name='打印对话', exact=True).click()
            pg.wait_for_timeout(800)
            check('430 打印对话调 window.print 且加打印 class',
                  pg.evaluate("window.__printed === true && document.body.classList.contains('wb-print-chat')"))
            pg.evaluate("document.body.classList.remove('wb-print-chat')")

            # --- 438 代码块 / 439 表格 / 443 链接 ---
            check('438 发代码消息', send_msg(pg, '代码测试：```python\nprint(1)\n```'))
            check('438 代码块渲染为 pre', pg.locator('.wb-msg-user .wb-code').count() > 0)
            pg.locator('.wb-msg-user .wb-code-copy:has-text("复制代码")').last.click()
            check('438 点复制代码变已复制', wait_text(pg, '.wb-chat-list', '已复制代码', tries=6, delay=1000))
            check('439 发表格消息', send_msg(pg, '| 名称 | 数量 |\n| --- | --- |\n| 苹果 | 3 |'))
            check('439 表格渲染', pg.locator('.wb-msg-user table.wb-table').count() > 0)
            check('439 导出表格 CSV 按钮在位', pg.locator('.wb-msg-user button:has-text("导出表格 CSV")').count() > 0)
            check('443 发链接消息', send_msg(pg, '链接测试 https://example.com/e5test'))
            check('443 链接卡显示域名', pg.locator('.wb-msg-user .wb-link-card').count() > 0 and pg.evaluate("new URL(document.querySelector('.wb-msg-user .wb-link-card a').href).hostname === 'example.com'"))
            check('443 链接新标签页打开', pg.locator('.wb-msg-user a[target="_blank"]').count() > 0)

            # --- 440/441 图片附件 / 442 文件预览 ---
            with pg.expect_file_chooser() as fc:
                pg.locator('.wb-plus-btn').click()
            fc.value.set_files(str(avatar_png))
            img_ok = False
            for _ in range(45):
                if '待发送附件' in pg.locator('.wb-composer').inner_text():
                    img_ok = True
                    break
                pg.wait_for_timeout(2000)
            if not img_ok:
                try:
                    print('DIAG 440 no-pending composer', pg.locator('.wb-composer').inner_text()[:500], flush=True)
                except Exception as e:
                    print('DIAG 440 dump failed', e, flush=True)
            check('440/441 附件待发送出现', img_ok)
            check('440/441 发图片附件', send_msg(pg, 'E5图片附件测试'))
            pg.wait_for_timeout(1500)
            check('440 放大图片按钮在位', pg.locator('.wb-msg-user button:has-text("放大图片")').count() > 0)
            check('441 下载图片链接在位', pg.locator('.wb-msg-user a:has-text("下载图片")').count() > 0 and '/v1/files/download' in (pg.locator('.wb-msg-user a:has-text("下载图片")').first.get_attribute('href') or ''))
            zm = pg.locator('.wb-msg-user button:has-text("放大图片")')
            if zm.count() > 0:
                zm.last.click()
                pg.wait_for_timeout(800)
                check('440 点放大出现 lightbox', pg.locator('.wb-zoom-backdrop img').count() > 0)
                pg.locator('.wb-zoom-backdrop button:has-text("关闭")').first.click()
                pg.wait_for_timeout(500)
            check('440 关闭 lightbox', pg.locator('.wb-zoom-backdrop').count() == 0)
            with pg.expect_file_chooser() as fc2:
                pg.locator('.wb-plus-btn').click()
            fc2.value.set_files(str(txt_file))
            att_ok = False
            for _ in range(45):
                if '待发送附件' in pg.locator('.wb-composer').inner_text():
                    att_ok = True
                    break
                pg.wait_for_timeout(2000)
            check('442 文本附件上传完成待发送', att_ok)
            check('442 发文本附件', send_msg(pg, 'E5文件附件测试'))
            pg.wait_for_timeout(1500)
            pv = pg.locator('.wb-msg-user button:has-text("预览文件")')
            pv_ok = pv.count() > 0
            if not pv_ok:
                try:
                    print('DIAG 442 no-preview user_msgs', pg.locator('.wb-msg-user').count(), 'attach_chips', pg.locator('.wb-attach-chip').count(), flush=True)
                    print('DIAG 442 last_user_html', pg.locator('.wb-msg-user').last.inner_html()[:800], flush=True)
                    print('DIAG 442 msgAtts', pg.evaluate("() => { const ks = Object.keys(localStorage).filter(k => k.includes('chat.attach.')); return ks.map(k => k + '=' + localStorage.getItem(k)).join(' | ').slice(0, 800); }"), flush=True)
                    print('DIAG 442 inflight', pg.evaluate("() => { const ks = Object.keys(sessionStorage).filter(k => k.includes('inflight')); return ks.map(k => k + '=' + sessionStorage.getItem(k)).join(' | ').slice(0, 500); }"), flush=True)
                except Exception as e:
                    print('DIAG 442 dump failed', e, flush=True)
            check('442 预览文件按钮在位', pv_ok)
            if pv.count() > 0:
                pv.last.click()
                ok442modal = wait_text(pg, '.wb-preview-modal', 'E5测试文件内容', tries=12, delay=5000)
                if not ok442modal:
                    try:
                        print('DIAG 442 modal text=', pg.locator('.wb-preview-modal').inner_text()[:500], flush=True)
                    except Exception as e:
                        print('DIAG 442 modal dump failed', e, flush=True)
                check('442 预览弹窗显示文件内容', ok442modal)
                pg.locator('.wb-preview-modal button:has-text("关闭")').first.click()
                pg.wait_for_timeout(500)

            # --- 444/445 未接入 ---
            vm = pg.locator('.wb-composer-foot button:has-text("语音消息")').first
            vd = pg.locator('.wb-composer-foot button:has-text("视频消息")').first
            check('444 语音消息禁用且标未接入', vm.is_disabled() and '未接入' in (vm.get_attribute('title') or ''))
            check('445 视频消息禁用且标未接入', vd.is_disabled() and '未接入' in (vd.get_attribute('title') or ''))

            # --- 437 朗读（bot 首条回复） ---
            if pg.locator('.wb-msg-bot .wb-msg-actions button:has-text("朗读")').count() == 0:
                check('437 点朗读后进入播放或报实情', False, 'no bot message to read')
            else:
                pg.locator('.wb-msg-bot .wb-msg-actions button:has-text("朗读")').first.click()
                speak_ok = False
                speak_note = ''
                for _ in range(15):
                    acts = pg.locator('.wb-msg-bot .wb-msg-actions').first.inner_text()
                    if '停止朗读' in acts:
                        speak_ok = True
                        speak_note = 'playing'
                        pg.locator('.wb-msg-bot .wb-msg-actions button:has-text("停止朗读")').first.click()
                        break
                    chat_txt = pg.locator('.wb-chat').inner_text()
                    if any(w in chat_txt for w in ('朗读未成功', '引擎', '合成失败')):
                        speak_ok = True
                        speak_note = 'honest-error'
                        break
                    pg.wait_for_timeout(2000)
                check('437 点朗读后进入播放或报实情', speak_ok, speak_note)

            # --- 461 回复长度 / 462 记忆开关 ---
            pg.locator('select[aria-label="回复长度"]').select_option('简短')
            pg.wait_for_timeout(300)
            check('461 简短模式发消息附提醒', send_msg(pg, 'E5回复长度测试') and '（请简短回答。）' in pg.locator('.wb-msg-user').last.inner_text())
            pg.locator('select[aria-label="回复长度"]').select_option('标准')
            pg.wait_for_timeout(300)
            mem_box = pg.locator('.wb-right-body label:has-text("记住这次对话") input[type="checkbox"]')
            if mem_box.count() > 0:
                mem_box.first.uncheck()
                pg.wait_for_timeout(300)
                check('462 关记忆后发消息附提醒', send_msg(pg, 'E5记忆开关测试') and '（这次对话请不要写入长期记忆。）' in pg.locator('.wb-msg-user').last.inner_text())
                mem_box.first.check()
            else:
                check('462 记忆开关复选框在位', False, 'no checkbox')

            # --- 详情面板 info tab ---
            pg.get_by_role('tab', name='详细信息').click()
            pg.wait_for_timeout(1500)
            body = pg.locator('.wb-right-body').inner_text()
            check('447 简介只读显示', '（创建时未写简介）' in body)
            created_ok = pg.evaluate("""() => { const hs=[...document.querySelectorAll('.wb-right-body h3')]; const h=hs.find(x=>x.textContent.includes('创建时间')); if(!h) return false; const p=h.nextElementSibling; return !!p && p.textContent.trim() !== '—'; }""")
            check('448 创建时间显示非空', created_ok)
            aid = bot_id('A-管账')
            usage = {}
            for _ in range(3):
                _ur = api_call(pg, 'GET', f'/v1/a2a/usage/bot/{aid}')
                usage = _ur.get('json') or {}
                if usage.get('calls') is not None:
                    break
                print('DIAG usage retry', _ur.get('status'), flush=True)
                pg.wait_for_timeout(5000)
            print('DIAG aid', repr(aid), 'usage', usage, flush=True)
            check('449 用量接口任务数 >=1', (usage.get('calls') or 0) >= 1, str(usage.get('calls')))
            check('449 界面显示任务数', '任务数：' in body)
            check('450 无运行记录时如实显示暂无', '暂无运行记录' in body)
            check('451 界面显示平均花费', '平均花费' in body)
            check('452 界面显示最近活跃', '最近活跃：' in body)
            check('454 技能列表工具不限制', '工具不限制' in body)
            check('455 无例行程序如实显示', '这个 Bot 没有例行程序。' in body)
            check('456 电脑状态区在位', '电脑' in body and any(w in body for w in ('空闲', '工作中', '已暂停', '已接管')))
            check('459 语言设置链入设置页', pg.locator('.wb-right-body a:has-text("去设置页切换语言")').first.get_attribute('href') == '#/p/settings')
            check('465 删除 Bot 按钮在位', pg.locator('.wb-right-body button:has-text("删除 Bot")').count() > 0)

            # --- 453 标签 ---
            pg.locator('input[aria-label="新标签"]').fill('E5标签')
            pg.locator('input[aria-label="新标签"]').press('Enter')
            pg.wait_for_timeout(800)
            check('453 加标签后芯片出现', 'E5标签' in pg.locator('.wb-right-body').inner_text())

            # --- 458 声音设置 ---
            v0 = pg.locator('select[aria-label="静音阈值"]').input_value()
            v1 = '600' if v0 != '600' else '800'
            pg.locator('select[aria-label="静音阈值"]').select_option(v1)
            ok458 = wait_text(pg, '.wb-right-body', '语音设置已保存到后端。', tries=12, delay=5000)
            if not ok458:
                try:
                    print('DIAG 458 retry, sound_para=', pg.evaluate("() => { const ps=[...document.querySelectorAll('.wb-right-body p')]; const p=ps.find(x=>x.textContent.includes('静音阈值走 PUT')); return p ? p.textContent.slice(0, 400) : 'sound para not found'; }"), flush=True)
                except Exception as e:
                    print('DIAG 458 dump failed', e, flush=True)
                pg.locator('select[aria-label="静音阈值"]').select_option(v1)
                ok458 = wait_text(pg, '.wb-right-body', '语音设置已保存到后端。', tries=6, delay=5000)
            check('458 改静音阈值后端保存回执', ok458)
            pg.locator('select[aria-label="静音阈值"]').select_option(v0)
            pg.wait_for_timeout(1500)

            # --- 463 记忆清理 ---
            r = api_call(pg, 'POST', f'/v1/workbench/bots/{aid}/memory', {"text": "E5测试记忆：管账用红色文件夹"})
            print('DIAG 463 memory POST', r.get('status'), str(r.get('json'))[:300], flush=True)
            check('463 前置 API 写一条记忆', bool(r.get('ok')), str(r.get('status')))
            click_bot_row(pg, 'A-管账')
            pg.wait_for_timeout(2000)
            pg.get_by_role('tab', name='详细信息').click()
            mem_btns = pg.locator('.wb-right-body button:has-text("删除记忆")')
            mem_ok = False
            for _ in range(36):
                if mem_btns.count() > 0:
                    mem_ok = True
                    break
                pg.wait_for_timeout(5000)
            if not mem_ok:
                try:
                    print('DIAG 463 mem section=', pg.evaluate("() => { const hs=[...document.querySelectorAll('.wb-right-body h3')]; const h=hs.find(x=>x.textContent.includes('简报与记忆')); return h ? h.parentElement.innerText.slice(0, 400) : 'mem section not found'; }"), flush=True)
                except Exception as e:
                    print('DIAG 463 dump failed', e, flush=True)
            check('463 记忆列表出现删除按钮', mem_ok)
            if mem_ok:
                n_before = mem_btns.count()
                mem_btns.first.click()
                pg.wait_for_timeout(500)
                check('463 第一次点变确认删除', pg.locator('.wb-right-body button:has-text("确认删除")').count() > 0)
                pg.locator('.wb-right-body button:has-text("确认删除")').first.click()
                del_ok = False
                for _ in range(12):
                    if pg.locator('.wb-right-body button:has-text("删除记忆")').count() < n_before:
                        del_ok = True
                        break
                    pg.wait_for_timeout(5000)
                n_after = pg.locator('.wb-right-body button:has-text("删除记忆")').count()
                check('463 确认删除后条目减少', del_ok, str(n_before) + '->' + str(n_after))

            # --- 464 停用 ---
            pg.locator('.wb-right-body button:has-text("停用 Bot")').first.click()
            pg.wait_for_timeout(800)
            check('464 停用后发送按钮禁用', pg.locator('.wb-send-btn').is_disabled())
            check('464 停用后行置灰', 'wb-bot-deactivated' in (pg.locator('.wb-bot-row:has-text("A-管账")').first.get_attribute('class') or ''))
            pg.locator('.wb-right-body button:has-text("取消停用")').first.click()
            pg.wait_for_timeout(800)
            check('464 取消停用后发送恢复', not pg.locator('.wb-send-btn').is_disabled())

            # --- 457 打开电脑 ---
            pg.locator('.wb-right-body button:has-text("打开电脑")').first.click()
            nav_ok = False
            for _ in range(10):
                if 'computers' in pg.evaluate("location.hash"):
                    nav_ok = True
                    break
                pg.wait_for_timeout(1000)
            check('457 打开电脑跳到电脑页', nav_ok, pg.evaluate("location.hash"))
            pg.evaluate("location.hash = '#/p/workbench'")
            pg.wait_for_selector('.wb-composer textarea', timeout=120000)
            row_ok = False
            for _ in range(24):
                if pg.locator('.wb-bot-row:has-text("A-管账")').count() > 0:
                    row_ok = True
                    break
                pg.wait_for_timeout(5000)
            check('457 回工作台后 Bot A 行在位', row_ok)
            if row_ok:
                pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
            pg.wait_for_timeout(2000)

            # --- 446 画像编辑 / 460 问候语 ---
            pg.get_by_role('tab', name='画像').click()
            pg.wait_for_timeout(1200)
            check('460 欢迎语输入框在位', pg.locator('textarea[aria-label="欢迎语"]').count() > 0)
            pg.locator('input[aria-label="画像角色"]').fill('管账E5')
            pg.get_by_role('button', name='保存画像', exact=True).click()
            check('446 保存画像回执', wait_text(pg, '.wb-right-body', '画像已保存。', tries=12, delay=5000))
            bl = api_call(pg, 'GET', '/v1/workbench/bots')
            bj = bl.get('json') or {}
            brows = bj.get('bots', []) if isinstance(bj, dict) else []
            arow = next((x for x in brows if x.get('name') == 'A-管账'), {})
            check('446 画像角色落库', arow.get('job') == '管账E5', str(arow.get('job')))
            api_call(pg, 'PATCH', f"/v1/workbench/bots/{aid}", {"job": "管账"})
            pg.screenshot(path=str(OUT / 'e5s2-messages.png'))

            # --- 刷新后持久化：427 备注 + 453 标签 ---
            pg.reload(wait_until='domcontentloaded', timeout=120000)
            pg.wait_for_selector('.wb-new-bot-btn', timeout=180000)
            pg.wait_for_timeout(2000)
            check('刷新后选 Bot A 行在位', click_bot_row(pg, 'A-管账'))
            pg.wait_for_selector('.wb-msg-user', timeout=120000)
            pg.wait_for_timeout(1000)
            pg.get_by_role('button', name='对话备注', exact=True).click()
            pg.wait_for_timeout(500)
            check('427 刷新后备注仍在', pg.locator('textarea[aria-label="对话备注"]').input_value() == 'E5测试备注')
            pg.get_by_role('tab', name='详细信息').click()
            pg.wait_for_timeout(1500)
            check('453 刷新后标签仍在', 'E5标签' in pg.locator('.wb-right-body').inner_text())
            pg.screenshot(path=str(OUT / 'e5s2-detail.png'))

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
