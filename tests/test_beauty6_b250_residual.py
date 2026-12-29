from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b250 nofake*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b250_nofake_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-nofake' in seg, rel
        assert '.jc-nofake-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b250 nofake guard' in s, rel
        js=s.split('beauty6-b250 nofake guard')[1][:5600]
        assert "jc-nofake" in js and '诚实管家' in js, rel
        assert 'jc-nofake-log' in js and '上次' in js, rel
        assert "querySelector('.jc-entryname')" in js, rel
        assert "'jc-nofake'" in s.split('beauty6-b182 window-sync guard')[1][:16000], rel
def test_b250_existing_entryname_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-entryname' in s and '入口管家' in s and 'jc-trash' in s and '回收站管家' in s, rel
def test_b250_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B249-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 077 没连接老实说没接不假成功' in chk
