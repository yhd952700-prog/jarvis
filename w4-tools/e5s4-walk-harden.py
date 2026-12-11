#!/usr/bin/env python3
"""E5 s4-walk 加固（walk1 复盘后）：api_call 20s->60s；461-446 详情段整块加守卫。"""
p = 'w4-tools/w4-e5s4-playwright.py'
lines = open(p, encoding='utf-8').read().split('\n')

# 1) api_call 超时 20s -> 60s（walk1 实测：6 次建 Bot POST 服务端全部落库，
#    客户端 20s 超时才报 FAIL；脚手架对实测延迟的适配，非产品标准放宽）。
s = '\n'.join(lines)
assert s.count('with urllib.request.urlopen(req, timeout=20) as r:') == 1
s = s.replace('with urllib.request.urlopen(req, timeout=20) as r:',
              'with urllib.request.urlopen(req, timeout=60) as r:  # walk1 实测：服务端写库成功但响应 >20s，客户端超时误报 FAIL')
lines = s.split('\n')

# 2) 详情依赖段（461 回复长度 .. 446 画像，行 440-584，1-based）整块加守卫：
#    无已选 Bot 时详情面板不存在，461 select 会 30s 超时崩溃（walk1 崩溃点）；
#    改为记一处 FAIL 后跳过整块，继续跑 466-475 审批段与 476-500。
start, end = 440, 584  # 1-based, 含两端
block = lines[start - 1:end]
assert all((not ln.strip()) or ln.startswith('            ') for ln in block), 'indent not uniform'
assert block[0].strip().startswith('# --- 461'), block[0]
assert '446 画像角色落库' in block[-2] or '446' in '\n'.join(block[-4:]), block[-4:]
guard = [
    "            _detail = pg.get_by_role('tab', name='详细信息').count() > 0",
    "            if not _detail:",
    "                check('461-465 详情面板未开（无已选 Bot，环境）', False, 'no detail panel; dependent checks skipped')",
    "            if _detail:",
    "                pg.get_by_role('tab', name='详细信息').click()",
    "                pg.wait_for_timeout(800)",
]
lines[start - 1:end] = guard + ['    ' + ln if ln.strip() else ln for ln in block]
open(p, 'w', encoding='utf-8').write('\n'.join(lines))
print('hardened')
