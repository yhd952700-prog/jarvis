from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b237 longmem*/'
def _seg(rel):
    s=(ROOT/rel).read_text(encoding='utf-8')
    assert s.count(MARK)==1, rel
    return s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
def test_b237_longmem_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=_seg(rel)
        assert '.jc-longmem' in seg, rel
        assert '.jc-longmem-seg' in seg, rel
        assert '!important' not in seg, rel
        assert 'forced-colors:active' in seg and 'CanvasText' in seg, rel
        assert 'prefers-reduced-motion:reduce' in seg, rel
        assert 'beauty6-b237 longmem guard' in s, rel
        js=s.split('beauty6-b237 longmem guard')[1][:5600]
        assert "jc-longmem" in js and '记忆管家' in js, rel
        assert 'jc-longmem-log' in js and '上次' in js, rel
        assert "querySelector('.jc-pwdalert')" in js, rel
        assert "'jc-longmem'" in s.split('beauty6-b182 window-sync guard')[1][:10600], rel
def test_b237_existing_leastpriv_kept():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'jc-pwdalert' in s and '报警管家' in s, rel
def test_b237_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B236-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 181 长期记忆规矩几个月记得' in chk
