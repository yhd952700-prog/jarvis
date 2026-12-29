from pathlib import Path
import base64, io, re
ROOT = Path(__file__).resolve().parents[1]

def _imgs(rel):
    s = (ROOT / rel).read_text(encoding='utf-8')
    return re.findall(r'data:image/webp;base64,([A-Za-z0-9+/=]+)', s)

def test_b298_mascot_transparent_both_index():
    from PIL import Image
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        ms = _imgs(rel)
        assert len(ms) == 15, (rel, len(ms))
        for i, m in enumerate(ms):
            im = Image.open(io.BytesIO(base64.b64decode(m)))
            assert im.mode == 'RGBA', (rel, i, im.mode)
            a = im.getchannel('A')
            w, h = im.size
            corners = [a.getpixel(p) for p in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]]
            assert max(corners) < 16, (rel, i, corners)
            assert a.getpixel((w // 2, h // 2)) > 200, (rel, i)

def test_b298_no_new_manager_186_kept():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'jc-calrule' in s and '日历管家' in s, rel
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b298_dual_doc():
    import hashlib
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B298-20261228.md').read_text(encoding='utf-8')
    for k in ['自首', '前科', '对手', '新加', '修了', '还剩', '186', '七帽', '自嘲清单', '承诺登记', '随机盲抽', '不加管家']:
        assert k in doc, k
