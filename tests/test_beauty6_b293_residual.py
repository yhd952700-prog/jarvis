from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b293 dblclick*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('/*beauty6-')[0]
def test_b293_dblclick_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-dblclick' in seg, rel
        assert '.jc-dblclick-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b293 dblclick guard' in s, rel
        js=s.split('beauty6-b293 dblclick guard')[1][:5600]
        assert "jc-dblclick" in js and '连点管家' in js, rel
        assert 'jc-dblclick-log' in js and '上次' in js, rel
        assert "querySelector('.jc-timeout')" in js, rel
        assert "'jc-dblclick'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b293_existing_timeout_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-timeout' in s and '超时管家' in s and 'jc-gibberish' in s and '乱码管家' in s, rel
def test_b293_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B293-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186','七帽','自嘲清单','承诺登记','随机盲抽','管家计数不算功能完成']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 121 手滑连点只执行一次' in chk
    assert '- [ ] 029' in chk
