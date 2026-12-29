from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b297 calrule*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('/*beauty6-')[0]
def test_b297_calrule_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-calrule' in seg, rel
        assert '.jc-calrule-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b297 calrule guard' in s, rel
        js=s.split('beauty6-b297 calrule guard')[1][:6000]
        assert "jc-calrule" in js and '日历管家' in js, rel
        assert 'jc-calrule-log' in js and '上次' in js, rel
        assert "querySelector('.jc-keyfail')" in js, rel
        assert "'jc-calrule'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b297_existing_keyfail_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-keyfail' in s and '钥匙管家' in s and 'jc-conflict' in s and '冲突管家' in s, rel
def test_b297_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B296-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186','七帽','自嘲清单','承诺登记','随机盲抽','管家计数不算功能完成']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 126 跨年闰年夏令时不算错' in chk
    assert '- [ ] 029' in chk
