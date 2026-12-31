from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
A=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
B=(ROOT/'ui2-workbench/index.html').read_text(encoding='utf-8')
TASTE=(ROOT/'docs/HUGHES-TASTE-SPEC-20261227.md').read_text(encoding='utf-8')
def dark(s):
    i=s.index('html[data-theme="dark"]')
    return s[i:s.index('}',i)]
def tok(d,name):
    return re.search(rf'--{name}:(#[0-9a-fA-F]{{6}})',d).group(1).lower()
def rgb(h): return tuple(int(h[i:i+2],16) for i in (1,3,5))
def lum(h):
    c=[x/255 for x in rgb(h)]
    c=[x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4 for x in c]
    return .2126*c[0]+.7152*c[1]+.0722*c[2]
def cr(a,b):
    x,y=sorted([lum(a),lum(b)],reverse=True); return (x+.05)/(y+.05)
NEUTRAL=['paper','panel','raised','surface-selected','surface-chip','bubble-me','ink','ink2','ink3','line','border-strong','comp-screen-a','comp-screen-b','surface-hover']  # comp-bg merged into panel (backlog cluster4); panel already listed
def test_dark_block_both_copies_identical():
    assert dark(A)==dark(B)
def test_dark_neutrals_cool_not_yellow():
    d=dark(A)
    for n in NEUTRAL:
        r,g,b=rgb(tok(d,n))
        assert b>=r, (n,tok(d,n))  # 清爽不发黄: 中性面蓝>=红, 不暖棕
def test_dark_contrast():
    d=dark(A)
    for fg in ['ink','ink2','ink3','amber','green','blue','red']:
        for bg in ['paper','panel']:
            assert cr(tok(d,fg),tok(d,bg))>=4.5,(fg,bg,cr(tok(d,fg),tok(d,bg)))
    assert cr(tok(d,'on-accent'),tok(d,'amber'))>=4.5
def test_dark_no_old_warm_tokens():
    d=dark(A).lower()
    for old in ['#171410','#211d17','#2a251e','#3a2f1e','#453a28','#f0e9da','#c9bfa9','#b3a78d']:
        assert old not in d, old
def test_taste_spec_dark_line():
    assert '深色清爽不发黄' in TASTE
def test_button_backend_audit_doc():
    doc=(ROOT/'docs/BUTTON-BACKEND-AUDIT-20261227.md').read_text(encoding='utf-8')
    assert '467' in doc and 'ops/lock/set-password' in doc
    oa=(ROOT/'openapi.yaml').read_text(encoding='utf-8')
    assert '/v1/ops/lock/set-password:' in oa
    assert '/v1/ops/lock/clear-password:' in oa
    gw=(ROOT/'src/gateway/ops_console.py').read_text(encoding='utf-8')
    assert '@router.post("/lock/set-password")' in gw
    assert '@router.post("/lock/clear-password")' in gw
def test_rename_approve_remember_me():
    apps=(ROOT/'frontend/src/workbench/apps-island.tsx').read_text(encoding='utf-8')
    prof=(ROOT/'frontend/src/workbench/profile-island.tsx').read_text(encoding='utf-8')
    assert '}}>批准</button>' in apps and '}}>裁定</button>' not in apps
    assert '>记住我</button>' in prof
    import json
    en=json.loads((ROOT/'frontend/src/workbench/locales/en.json').read_text(encoding='utf-8'))
    assert en['批准']=='Approve' and en['记住我']=='Remember me'
def test_birthday_easter_egg_jun11():
    boot=(ROOT/'frontend/src/workbench/boot-v5.js').read_text(encoding='utf-8')
    assert '"06-11"' in boot and '生日快乐' in boot and 'Happy birthday' in boot
def test_openapi_yaml_parses_and_lock_paths():
    import yaml
    d=yaml.safe_load((ROOT/'openapi.yaml').read_text(encoding='utf-8'))
    assert '/v1/ops/lock/set-password' in d['paths']
    assert '/v1/ops/lock/clear-password' in d['paths']
    assert 'SetPasswordIn' in d['components']['schemas']
def test_no_orphan_comment_close_in_index():
    a=(ROOT/'ui2-clean/index.html').read_text(encoding='utf-8')
    assert 'true), */' not in a
