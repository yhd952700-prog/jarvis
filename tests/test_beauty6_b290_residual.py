from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b290 badfile*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b290_badfile_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-badfile' in seg, rel
        assert '.jc-badfile-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b290 badfile guard' in s, rel
        js=s.split('beauty6-b290 badfile guard')[1][:5600]
        assert "jc-badfile" in js and '坏文件管家' in js, rel
        assert 'jc-badfile-log' in js and '上次' in js, rel
        assert "querySelector('.jc-namestr')" in js, rel
        assert "'jc-badfile'" in s.split('beauty6-b182 window-sync guard')[1][:30000], rel
def test_b290_existing_name_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-namestr' in s and '名字管家' in s and 'jc-clock' in s and '时钟管家' in s, rel
def test_b290_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B290-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 118 坏文件人话不卡死' in chk
    assert '- [ ] 029' in chk
