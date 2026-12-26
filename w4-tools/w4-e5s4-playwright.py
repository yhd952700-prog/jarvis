#!/usr/bin/env python3
"""E5 子批 4（476-500）Playwright 走查：全新网关 + 全新数据目录，端口 8961。
覆盖：401–465 回归 + 466–475 审批段顺手重跑 + 476 催办未接入 / 477 统计 /
478 拒绝原因 / 479 声音 / 480 震动 / 481 全屏 / 482 缩放 / 483 多窗口未接入 /
484 剪贴板未接入 / 485 键盘 / 486 鼠标 / 487 声音未接入 / 488 网络 /
489 存储未接入 / 490 清理未接入 / 491 快照未接入 / 492 共享未接入 /
493 截屏历史 / 494 日志 / 495 时区 / 496 模板 / 497 分组 / 498 搜索 /
499 导出 / 500 失败重跑。另顺手重跑 W4M-3 待复核的 437 朗读 / 449 用量。
注意：485/486/488/493/494 活体受白名单默认拒绝限制（无会话），走查只验建会话
403 如实拒绝 + 其余 UI 在位，不冒充执行。
覆盖：426 对话置顶消息 / 427 对话备注 / 428 对话归档 / 429 对话分享 /
430 对话打印 / 431 输入框放大 / 432 输入框字数 / 433 换行发消息 /
434 输入框提示 / 435 表情回应 / 436 消息翻译未接入 / 437 消息朗读 /
438 代码块复制 / 439 表格导出 / 440 图片放大 / 441 图片下载 /
442 文件预览 / 443 链接预览 / 444 语音消息未接入 / 445 视频消息未接入 /
446 画像编辑 / 447 Bot 简介 / 448 Bot 创建时间 / 449 Bot 任务数 /
450 Bot 成功率 / 451 平均花费 / 452 最近活跃 / 453 详情页标签 /
454 技能列表 / 455 例行程序列表 / 456 电脑状态 / 457 电脑打开 /
458 声音设置 / 459 语言设置 / 460 Bot 问候语 / 461 回复长度 /
462 记忆开关 / 463 记忆清理 / 464 Bot 停用 / 465 Bot 删除。
466 审批筛选 / 467 审批排序 / 468 审批详情 / 469 审批附件未接入 / 470 审批备注 /
471 审批模板 / 472 新建规则未接入 / 473 审批额度提醒 / 474 审批人切换 / 475 审批过期时间。
另顺手重跑 W4M-3 三项待复核断言（前置等模型回复 / 437 朗读 / 449 用量）。"""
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
PRINCIPAL = 'w4e5s4'
PASSWORD = 'W4e5s4-test-20261210'

PASSES = []
FAILS = []

BACKUP_LOG = '/tmp/w4-e5s4-walk-backup.log'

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
    pg.wait_for_selector("button:has-text('我已保存，进入工作台')", timeout=300000)  # W4M-5 A段：bootstrap 180s->300s（walk1a 验证）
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
        with urllib.request.urlopen(req, timeout=60) as r:  # walk1 实测：服务端写库成功但响应 >20s，客户端超时误报 FAIL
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
    data_dir = str(EVID / 'w4-smoke-data-e5s4')
    gw_log = str(EVID / 'w4-frontend-gateway-e5s4.log')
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
            _arch = pg.locator('.wb-arch-row:has-text("A-管账") button:has-text("恢复")')
            if _arch.count() > 0:
                _arch.first.click()
                pg.wait_for_timeout(800)
                check('428 恢复后归档区消失', '已归档对话' not in pg.locator('.wb-rail').inner_text())
            else:
                check('428 恢复按钮在位', False, 'no arch row for A')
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

            _detail = pg.get_by_role('tab', name='详细信息').count() > 0
            if not _detail:
                check('461-465 详情面板未开（无已选 Bot，环境）', False, 'no detail panel; dependent checks skipped')
            if _detail:
                pg.get_by_role('tab', name='详细信息').click()
                pg.wait_for_timeout(800)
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
                pg.screenshot(path=str(OUT / 'e5s4-messages.png'))

            # --- 466-475 审批中心 ---
            def create_card(title, action_text):
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/approvals/cards', {"title": title, "action_text": action_text, "targets": ["E5测试目标"], "source": "user_said"})
                    if r.get('ok'):
                        return True
                    pg.wait_for_timeout(10000)
                return False
            check('前置 建待批卡 A', create_card('E5审批甲-管账', 'E5审批甲：请确认管账操作'))
            check('前置 建待批卡 B', create_card('E5审批乙-接手', 'E5审批乙：请确认接手操作'))
            pg.evaluate("location.hash = '#/p/approvals'")
            pg.wait_for_selector('.wb-page[data-page="Approvals"]', timeout=120000)
            pg.wait_for_timeout(2000)
            appr = pg.locator('.wb-page[data-page="Approvals"]')
            check('475 卡片显示剩余时间', '剩余约' in appr.inner_text() or '无到期时间' in appr.inner_text())
            pg.locator('input[aria-label="筛选关键词"]').fill('审批甲')
            pg.wait_for_timeout(800)
            check('466 关键词筛选只剩甲', pg.locator('.a3-panel .wb-result-card').count() == 1 and 'E5审批甲' in appr.inner_text())
            pg.locator('input[aria-label="筛选关键词"]').fill('不存在的词XYZ')
            pg.wait_for_timeout(800)
            check('466 无匹配时显示空态', pg.locator('.a3-panel .wb-result-card').count() == 0 and '没有符合筛选的待批请求。' in appr.inner_text())
            pg.locator('input[aria-label="筛选关键词"]').fill('')
            pg.wait_for_timeout(800)
            kind_vals = [o.get_attribute('value') for o in pg.locator('select[aria-label="筛选类型"] option').all()]
            kind_pick = next((v for v in kind_vals if v != '全部'), '')
            print('DIAG 466 kind options', kind_vals, 'pick', kind_pick, flush=True)
            if kind_pick:
                pg.locator('select[aria-label="筛选类型"]').select_option(kind_pick)
                pg.wait_for_timeout(800)
                check('466 类型筛选两卡仍在', pg.locator('.a3-panel .wb-result-card').count() == 2)
                pg.locator('select[aria-label="筛选类型"]').select_option('全部')
                pg.wait_for_timeout(800)
            else:
                check('466 类型筛选项在位', False, 'no kind option')
            pg.locator('select[aria-label="审批排序"]').select_option('剩余时间最短优先')
            pg.wait_for_timeout(800)
            _txt467 = appr.inner_text()
            check('467 剩余时间最短优先先建的在前', _txt467.index('E5审批甲') < _txt467.index('E5审批乙') and pg.locator('.a3-panel .wb-result-card').count() == 2)
            pg.locator('select[aria-label="审批排序"]').select_option('风险优先')
            pg.wait_for_timeout(800)
            check('467 风险优先两卡仍在', pg.locator('.a3-panel .wb-result-card').count() == 2)
            _high = pg.locator('.a3-panel .wb-result-card:has-text("高风险")').count()
            print('DIAG 467 high-risk cards', _high, flush=True)
            if _high == 1:
                check('467 风险优先高风险在前', '高风险' in pg.locator('.a3-panel .wb-result-card').first.inner_text())
            pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲") button:has-text("详情")').first.click()
            det_ok = wait_text(pg, '.a3-panel[role="dialog"]', '审批详情', tries=12, delay=5000)
            check('468 点详情出现详情面板', det_ok)
            if det_ok:
                det_txt = pg.locator('.a3-panel[role="dialog"]').inner_text()
                print('DIAG 468 det audit rows', pg.locator('.a3-panel[role="dialog"] ul li').count(), flush=True)
                check('468 详情含标题与审计记录', 'E5审批甲' in det_txt and '审计记录' in det_txt)
                check('468 详情无运行故暂无步骤', '暂无步骤。' in det_txt)
                check('468 详情审计至少一行', pg.locator('.a3-panel[role="dialog"] ul li').count() >= 1)
                pg.locator('.a3-panel[role="dialog"] button:has-text("关闭详情")').first.click()
                pg.wait_for_timeout(500)
                check('468 关闭详情后面板消失', pg.locator('.a3-panel[role="dialog"]').count() == 0)
            att = pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲") button:has-text("附件")').first
            check('469 附件按钮禁用且标未接入', att.is_disabled() and '未接入' in (att.get_attribute('title') or ''))
            pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲") input[aria-label="审批备注"]').first.fill('E5审批备注')
            pg.wait_for_timeout(500)
            check('470 备注写进本机存储', pg.evaluate("Object.keys(localStorage).some(k => k.startsWith('jarvis.e5.v1:approval.note.') && (localStorage.getItem(k) || '').includes('E5审批备注'))"))
            _cardA = pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲")')
            _cardA.locator('input[placeholder*="金额超预算"]').first.fill('E5模板原因')
            _cardA.locator('button:has-text("存为模板")').first.click()
            check('471 存为模板回执', wait_text(pg, '.wb-page[data-page="Approvals"]', '模板已保存（仅本机）。', tries=6, delay=2000))
            _cardA.locator('select[aria-label="原因模板"]').first.select_option('E5模板原因')
            pg.wait_for_timeout(500)
            check('471 选模板填入原因框', _cardA.locator('input[placeholder*="金额超预算"]').first.input_value() == 'E5模板原因')
            check('472 新建规则说明在位', '新建规则没有后端端点' in appr.inner_text())
            nr = pg.locator('.wb-page[data-page="Approvals"] button:has-text("新建规则")').first
            check('472 新建规则按钮禁用且标未接入', nr.is_disabled() and '未接入' in (nr.get_attribute('title') or ''))
            pg.locator('.wb-page[data-page="Approvals"] button:has-text("检查额度")').first.click()
            check('473 检查额度后显示未设上限', wait_text(pg, '.wb-page[data-page="Approvals"]', '未设每月上限', tries=12, delay=5000))
            aid = bot_id('A-管账')
            r = api_call(pg, 'POST', '/v1/a2a/usage/caps', {"bot_id": aid, "cap_usd": 100})
            print('DIAG 473 caps POST', r.get('status'), str(r.get('json'))[:200], flush=True)
            check('473 前置设 Bot A 上限 100', bool(r.get('ok')))
            pg.locator('.wb-page[data-page="Approvals"] button:has-text("检查额度")').first.click()
            check('473 设上限后显示未到上限', wait_text(pg, '.wb-page[data-page="Approvals"]', '未到上限', tries=12, delay=5000))
            pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲") button:has-text("委托…")').first.click()
            pg.wait_for_timeout(800)
            check('474 点委托出现委托对话框', pg.locator('.a3-panel h3:has-text("委托这项审批")').count() > 0)
            pg.screenshot(path=str(OUT / 'e5s4-approvals.png'))
            pg.evaluate("location.hash = '#/p/workbench'")
            pg.wait_for_selector('.wb-composer textarea', timeout=120000)
            pg.wait_for_timeout(1000)


            # --- 476/479/480 催办/声音/震动 + 478 拒绝原因 ---
            pg.evaluate("location.hash = '#/p/approvals'")
            pg.wait_for_selector('.wb-page[data-page="Approvals"]', timeout=120000)
            pg.wait_for_timeout(1500)
            appr = pg.locator('.wb-page[data-page="Approvals"]')
            nb = pg.locator('.a3-panel .wb-result-card:has-text("E5审批甲") button:has-text("催办")').first
            check('476 催办按钮禁用且标未接入', nb.is_disabled() and '未接入' in (nb.get_attribute('title') or ''))
            check('477 统计按状态在位', '按状态：' in appr.inner_text())
            snd = pg.locator('input[aria-label="审批声音"]')
            check('479 审批声音开关在位', snd.count() > 0)
            if snd.count() > 0:
                snd.first.check()
                pg.wait_for_timeout(500)
                check('479 声音开关写进本机存储', pg.evaluate("localStorage.getItem('jarvis.e5.v1:ui.approvalSound') === 'true'"))
                snd.first.uncheck()
            vib = pg.locator('input[aria-label="审批震动"]')
            check('480 审批震动开关在位', vib.count() > 0)
            if vib.count() > 0:
                vib.first.check()
                pg.wait_for_timeout(500)
                check('480 震动开关写进本机存储', pg.evaluate("localStorage.getItem('jarvis.e5.v1:ui.approvalVibrate') === 'true'"))
                vib.first.uncheck()
            _cardB = pg.locator('.a3-panel .wb-result-card:has-text("E5审批乙")')
            _cardB.locator('button:has-text("拒绝")').first.click()
            check('478 拒绝无原因被拦', wait_text(pg, '.wb-page[data-page="Approvals"]', '拒绝要写原因（必填）。', tries=6, delay=2000))
            _cardB.locator('input[placeholder*="金额超预算"]').first.fill('E5拒绝原因')
            _cardB.locator('button:has-text("拒绝")').first.click()
            check('478 有原因拒绝成功', wait_text(pg, '.wb-page[data-page="Approvals"]', '已拒绝。', tries=12, delay=5000))

            # --- 481/482 LiveComputer 全屏/缩放（工作台详情电脑区） ---
            pg.evaluate("location.hash = '#/p/workbench'")
            pg.wait_for_selector('.wb-composer textarea', timeout=120000)
            pg.wait_for_timeout(1000)
            if pg.locator('.wb-bot-row:has-text("A-管账")').count() > 0:
                pg.locator('.wb-bot-row:has-text("A-管账")').first.click()
                pg.wait_for_timeout(1500)
            pg.get_by_role('tab', name='详细信息').click()
            pg.wait_for_timeout(1500)
            check('481 全屏按钮在位', pg.locator('.wb-live-computer button:has-text("全屏")').count() > 0)
            if pg.locator('.wb-live-computer button:has-text("全屏")').count() > 0:
                pg.locator('.wb-live-computer button:has-text("全屏")').first.click()
                pg.wait_for_timeout(800)
                check('481 点全屏不报页错', len(errors) == 0, str(errors[:2]))
            check('482 缩放选择框在位', pg.locator('select[aria-label="电脑缩放"]').count() > 0)
            if pg.locator('select[aria-label="电脑缩放"]').count() > 0:
                pg.locator('select[aria-label="电脑缩放"]').select_option('125')
                pg.wait_for_timeout(500)
                check('482 缩放 125% 写进本机存储', pg.evaluate("localStorage.getItem('jarvis.e5.v1:ui.computerZoom') === '125'"))
                pg.locator('select[aria-label="电脑缩放"]').select_option('100')

            # --- 483-495 电脑页 ---
            pg.evaluate("location.hash = '#/p/computers'")
            pg.wait_for_selector('.wb-page[data-page="Computers"]', timeout=120000)
            pg.wait_for_timeout(1500)
            comp = pg.locator('.wb-page[data-page="Computers"]')
            for _nm in ['多窗口', '剪贴板', '电脑声音', '电脑存储', '电脑清理', '电脑快照', '电脑共享']:
                _b = comp.locator(f'button:has-text("{_nm}")').first
                check(f'483-492 {_nm}禁用且标未接入', _b.is_disabled() and '未接入' in (_b.get_attribute('title') or ''))
            pg.locator('input[aria-label="电脑时区"]').fill('Asia/Shanghai')
            pg.locator('button:has-text("保存时区")').first.click()
            pg.wait_for_timeout(500)
            check('495 时区写进本机存储', pg.evaluate("localStorage.getItem('jarvis.e5.v1:ui.computerTz') === JSON.stringify('Asia/Shanghai')"))
            pg.locator('input[placeholder*="office-pc-01"]').fill('E5测试电脑')
            pg.locator('button:has-text("创建会话")').first.click()
            check('485-494 建会话被拒如实报白名单', wait_text(pg, '.wb-page[data-page="Computers"]', '白名单', tries=12, delay=5000))
            print('NOTE 485/486/488/493/494 活体未验证：白名单默认拒绝、无会话（371 同口径：UI 在位 + 如实返回拒绝）', flush=True)

            # --- 496-500 例行程序 ---
            def create_routine(name, action_text):
                for _ in range(3):
                    r = api_call(pg, 'POST', '/v1/routines', {"name": name, "trigger_type": "schedule", "schedule": "", "schedule_text": "每天早上 8 点", "timezone": "Asia/Shanghai", "action_kind": "chat_message", "action_text": action_text, "agent_bot": "", "window_start": "08:00", "window_end": "22:00", "auto_run": False})
                    if r.get('ok'):
                        j = r.get('json') or {}
                        return (j.get('routine') or {}).get('routine_id') or (j.get('routine') or {}).get('id') or ''
                    pg.wait_for_timeout(10000)
                return ''
            rid1 = create_routine('E5例行甲', 'E5例行甲指令')
            rid2 = create_routine('E5例行乙', 'E5例行乙指令')
            check('前置 建例行程序甲乙', bool(rid1 and rid2), f'{rid1} {rid2}')
            pg.evaluate("location.hash = '#/p/routines'")
            pg.wait_for_selector('.wb-page[data-page="Routines"]', timeout=120000)
            pg.wait_for_timeout(2000)
            rt = pg.locator('.wb-page[data-page="Routines"]')
            check('498 搜索前两条都在', 'E5例行甲' in rt.inner_text() and 'E5例行乙' in rt.inner_text())
            pg.locator('input[aria-label="搜索例行程序"]').fill('例行甲')
            pg.wait_for_timeout(800)
            check('498 搜索只剩甲', 'E5例行甲' in rt.inner_text() and 'E5例行乙' not in rt.inner_text())
            pg.locator('input[aria-label="搜索例行程序"]').fill('')
            pg.wait_for_timeout(800)
            _rowA = pg.locator('.a3-panel:has-text("E5例行甲")')
            _rowA.locator('button:has-text("存为模板")').first.click()
            pg.wait_for_timeout(500)
            check('496 存为模板回执', wait_text(pg, '.wb-page[data-page="Routines"]', '已存为模板（仅本机）。', tries=6, delay=2000))
            check('496 模板进本机存储', pg.evaluate("() => { const v = localStorage.getItem('jarvis.e5.v1:routine.templates'); return !!v && v.includes('E5例行甲'); }"))
            _rowA.locator('input[aria-label="例行程序分组"]').first.fill('E5分组')
            _rowA.locator('button:has-text("保存分组")').first.click()
            pg.wait_for_timeout(500)
            check('497 分组写进本机存储', pg.evaluate("() => { const ks = Object.keys(localStorage).filter(k => k.startsWith('jarvis.e5.v1:routine.group.')); return ks.some(k => (localStorage.getItem(k) || '') === JSON.stringify('E5分组')); }"))
            check('497 分组标签出现', 'E5分组' in _rowA.inner_text())
            pg.locator('select[aria-label="例行程序分组筛选"]').select_option('E5分组')
            pg.wait_for_timeout(800)
            check('497 分组筛选只剩甲', 'E5例行甲' in rt.inner_text() and 'E5例行乙' not in rt.inner_text())
            pg.locator('select[aria-label="例行程序分组筛选"]').select_option('全部')
            pg.wait_for_timeout(800)
            check('496 模板选项在位', 'E5例行甲' in pg.locator('select[aria-label="例行程序模板"]').inner_text())
            with pg.expect_download() as _dl:
                pg.locator('button:has-text("导出 JSON")').first.click()
            check('499 导出 JSON 触发下载', _dl.value.suggested_filename == 'jarvis-routines.json')
            _rowA.locator('button:has-text("手动跑一次")').first.click()
            check('500 手动跑一次回执', wait_text(pg, '.wb-page[data-page="Routines"]', '已手动跑一次', tries=12, delay=5000))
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
            pg.screenshot(path=str(OUT / 'e5s4-detail.png'))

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
