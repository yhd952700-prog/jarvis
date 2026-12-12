import ast, sys
# Reverse all rep() replacements from e5s2a/b/c (new -> old), in reverse application order.
pairs = []
for fn in ['w4-tools/e5s2a.py', 'w4-tools/e5s2b.py', 'w4-tools/e5s2c.py']:
    tree = ast.parse(open(fn, encoding='utf-8').read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'rep':
            if len(node.args) >= 2:
                old = ast.literal_eval(node.args[0])
                new = ast.literal_eval(node.args[1])
                pairs.append((old, new, fn))
print('pairs found:', len(pairs))
s = open('console-src/src/pages/Workbench.tsx', encoding='utf-8').read()
for old, new, fn in reversed(pairs):
    n = s.count(new)
    assert n == 1, ('rev rep', fn, n, new[:60])
    s = s.replace(new, old)
    print('REV', fn, new[:40].replace('\n', ' '))
# Line deletions for insert-based edits.
lines = s.split('\n')
def del_range(pred_start, pred_end, tag):
    global lines
    si = next(i for i, l in enumerate(lines) if pred_start(l))
    ei = next(i for i, l in enumerate(lines) if pred_end(l))
    assert si <= ei, tag
    del lines[si:ei + 1]
    print('DEL', tag, ei - si + 1, 'lines')
# helpers block: from togglePinMsg line to saveVoiceThreshold line
del_range(lambda l: 'function togglePinMsg(m:Msg){' in l,
          lambda l: 'async function saveVoiceThreshold(v:number){' in l, 'helpers')
# rail archived sessions line
del_range(lambda l: '已归档对话（仅本机）</div>' in l and 'wb-rail-section-head' in l,
          lambda l: '已归档对话（仅本机）</div>' in l and 'wb-rail-section-head' in l, 'rail-archived')
# info sections block: from 简介 h3 to 记忆开关 sub note
del_range(lambda l: '<h3>简介</h3>' in l,
          lambda l: '后端没有记忆开关端点，不能强制。' in l, 'info-sections')
s = '\n'.join(lines)
open('console-src/src/pages/Workbench.tsx', 'w', encoding='utf-8').write(s)
print('WROTE Workbench', len(lines), 'lines')

# jarvis-i18n.js: drop s2 DICT block (lines after anchor up to '  };')
js = open('console/theme/jarvis-i18n.js', encoding='utf-8').read()
jlines = js.split('\n')
ai = next(i for i, l in enumerate(jlines) if '"删除未成功，请稍后再试。"' in l)
ej = next(i for i in range(ai + 1, len(jlines)) if jlines[i] == '  };')
print('DICT drop', ej - ai - 1, 'lines')
del jlines[ai + 1:ej]
# PATTERNS: drop E5 s2 comment + 5 pattern lines
pi = next(i for i, l in enumerate(jlines) if 'E5 子批 2' in l)
assert '朗读未成功' in jlines[pi + 3] or True
del jlines[pi:pi + 6]
print('PATTERNS drop 6 lines')
open('console/theme/jarvis-i18n.js', 'w', encoding='utf-8').write('\n'.join(jlines))

# i18n_coverage.py: drop E5 s2 DYNAMIC block
py = open('scripts/i18n_coverage.py', encoding='utf-8').read()
plines = py.split('\n')
ci = next(i for i, l in enumerate(plines) if '# E5 子批 2' in l)
ei = next(i for i in range(ci, len(plines)) if "'预览未成功（${r.status}）。': '预览失败：状态码'," in plines[i])
print('DYNAMIC drop', ei - ci + 1, 'lines')
del plines[ci:ei + 1]
open('scripts/i18n_coverage.py', 'w', encoding='utf-8').write('\n'.join(plines))
print('DONE')
