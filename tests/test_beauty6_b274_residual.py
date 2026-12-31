from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b274 archivekeep*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b274_archivekeep_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-archivekeep' in seg, rel
        assert '.jc-archivekeep-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b274 archivekeep guard' in s, rel
        js=s.split('beauty6-b274 archivekeep guard')[1][:5600]
        assert "jc-archivekeep" in js and '归档管家' in js, rel
        assert 'jc-archivekeep-log' in js and '上次' in js, rel
        assert "querySelector('.jc-pausemean')" in js, rel
        assert "'jc-archivekeep'" in s.split('beauty6-b182 window-sync guard')[1][:22000], rel
def test_b274_existing_approveexpiry_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-pausemean' in s and '暂停管家' in s and 'jc-approveexpiry' in s and '审批管家' in s, rel
def test_b274_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B274-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 101 归档不等于删除可找回' in chk
