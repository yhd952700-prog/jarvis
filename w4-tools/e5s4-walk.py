#!/usr/bin/env python3
"""E5 s4-walk: 由 s3 走查脚本派生 s4 脚本（标识替换 + 300s bootstrap + 428 恢复点击加守卫 + 476–500 段）。"""
import sys

SRC = 'w4-tools/w4-e5s3-playwright.py'
DST = 'w4-tools/w4-e5s4-playwright.py'
s = open(SRC, encoding='utf-8').read()

def rep(old, new, n=1):
    global s
    assert s.count(old) == n, f'count {s.count(old)} != {n}: {old[:80]}'
    s = s.replace(old, new)

# 1) docstring + identifiers.
rep('E5 子批 3（451-475）Playwright 走查：全新网关 + 全新数据目录，端口 8961。',
    'E5 子批 4（476-500）Playwright 走查：全新网关 + 全新数据目录，端口 8961。\n覆盖：401–465 回归 + 466–475 审批段顺手重跑 + 476 催办未接入 / 477 统计 /\n478 拒绝原因 / 479 声音 / 480 震动 / 481 全屏 / 482 缩放 / 483 多窗口未接入 /\n484 剪贴板未接入 / 485 键盘 / 486 鼠标 / 487 声音未接入 / 488 网络 /\n489 存储未接入 / 490 清理未接入 / 491 快照未接入 / 492 共享未接入 /\n493 截屏历史 / 494 日志 / 495 时区 / 496 模板 / 497 分组 / 498 搜索 /\n499 导出 / 500 失败重跑。另顺手重跑 W4M-3 待复核的 437 朗读 / 449 用量。\n注意：485/486/488/493/494 活体受白名单默认拒绝限制（无会话），走查只验建会话\n403 如实拒绝 + 其余 UI 在位，不冒充执行。')
rep("EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')",
    "EVID = Path('/home/hatch/workspace/recovery/upgrade3-evidence/closing/rebuild')")
rep("data_dir = str(EVID / 'w4-smoke-data-e5s3')", "data_dir = str(EVID / 'w4-smoke-data-e5s4')")
rep("gw_log = str(EVID / 'w4-frontend-gateway-e5s3.log')", "gw_log = str(EVID / 'w4-frontend-gateway-e5s4.log')")
rep("BACKUP_LOG = '/tmp/w4-e5s3-walk-backup.log'", "BACKUP_LOG = '/tmp/w4-e5s4-walk-backup.log'")
rep("PRINCIPAL = 'w4e5s3'", "PRINCIPAL = 'w4e5s4'")
rep("'e5s3-messages.png'", "'e5s4-messages.png'")
rep("'e5s3-approvals.png'", "'e5s4-approvals.png'")
rep("'e5s3-detail.png'", "'e5s4-detail.png'")

# 2) bootstrap 300s (walk1a 已证 180s 不足；s4 沿用）。
rep('''    pg.wait_for_selector("button:has-text('我已保存，进入工作台')", timeout=180000)''',
    '''    pg.wait_for_selector("button:has-text('我已保存，进入工作台')", timeout=300000)  # W4M-5 A段：bootstrap 180s->300s（walk1a 验证）''')

# 3) 428 恢复点击加守卫（walk1a 行 315 无守卫 .click() 30s 超时崩溃）。
rep(
"""            pg.locator('.wb-arch-row:has-text("A-管账") button:has-text("恢复")').first.click()
            pg.wait_for_timeout(800)
            check('428 恢复后归档区消失', '已归档对话' not in pg.locator('.wb-rail').inner_text())""",
"""            _arch = pg.locator('.wb-arch-row:has-text("A-管账") button:has-text("恢复")')
            if _arch.count() > 0:
                _arch.first.click()
                pg.wait_for_timeout(800)
                check('428 恢复后归档区消失', '已归档对话' not in pg.locator('.wb-rail').inner_text())
            else:
                check('428 恢复按钮在位', False, 'no arch row for A')""")

# 4) 插入 476–500 段（审批段之后、刷新持久化之前）。
S4 = '''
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
'''
rep("            # --- 刷新后持久化：427 备注 + 453 标签 ---",
    S4 + "            # --- 刷新后持久化：427 备注 + 453 标签 ---")

open(DST, 'w', encoding='utf-8').write(s)
print('e5s4-walk ok')
sys.exit(0)
