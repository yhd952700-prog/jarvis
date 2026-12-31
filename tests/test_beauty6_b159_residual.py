from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='/*beauty6-b159 tabular-nums*/'
def test_b159_tabular_both_index():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert s.count(MARK)==1, rel
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        assert 'body{font-variant-numeric:tabular-nums}' in seg, rel
        assert 'time,.badge,td,th{font-variant-numeric:tabular-nums}' in seg, rel
def test_b159_no_height_growth():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        seg=s.split(MARK)[1].split('.jf-field-hint')[0].split('/*beauty6-')[0]
        assert 'min-height' not in seg and 'height:' not in seg, rel
def test_b159_dual_doc_186():
    import hashlib
    a=(ROOT/'ui2-clean/index.html').read_bytes(); b=(ROOT/'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest()==hashlib.md5(b).hexdigest()
    doc=(ROOT/'docs/CLICK-AUDIT-B159-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186']:
        assert k in doc, k
    chk=(ROOT/'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [x] 045 数字金额时间格式统一' in chk
