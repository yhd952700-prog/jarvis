from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b165 offline-soft*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b165_offline_soft_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        # 离线既有文案说自动重连,本轮只把报错红改淡提示
        assert '当前离线：未能连接后端，不显示假数据；恢复网络后自动重新连接。' in s, rel
        assert '网络已恢复，正在重新核对后端健康…' in s, rel
        seg=_seg(rel)
        # 离线横幅去报错红:虚线边+玻璃底+次级字,特异性压过.bad红规则
        assert '#liveBanner.bad[data-jc-state="offline"]{border:1px dashed var(--border-strong);background:var(--panel-glass);color:var(--ink2);box-shadow:none}' in seg, rel
        assert 'var(--red)' not in seg and 'kind-error' not in seg, rel
        # 琥珀呼吸点表等待同步,恢复核对中同语言
        assert '#liveBanner.bad[data-jc-state="offline"] .dot2{background:var(--amber);animation:jc-offline-pulse 2s var(--ease-in-out) infinite}' in seg, rel
        assert '#pwaBanner.on:not(.bad):not(.ok) .dot2{background:var(--amber);animation:jc-offline-pulse 2s var(--ease-in-out) infinite}' in seg, rel
        assert '@keyframes jc-offline-pulse{0%,100%{opacity:1}50%{opacity:var(--op-shadow)}}' in seg, rel
        # 减少动效不呼吸,高对比走系统色
        assert '@media (prefers-reduced-motion:reduce){#liveBanner.bad[data-jc-state="offline"] .dot2,#pwaBanner.on:not(.bad):not(.ok) .dot2{animation:none}}' in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
def test_b165_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        seg=_seg(rel)
        # 只换色与点动画,不加高不推版
        assert 'min-height:' not in seg and 'padding:' not in seg and 'margin:' not in seg, rel
def test_b165_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B165-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 061 离线同步淡提示' in chk
