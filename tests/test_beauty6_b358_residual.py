import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b358_text_tools_frontend_entry_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b358' in s, rel
        assert 'jc-texttools' in s, rel
        assert 'id="textToolsWrap"' in s, rel
        assert 'id="phTextToolsWrap"' in s, rel
        assert 'textToolsCatalog' in s, rel
        assert 'runTextTool' in s, rel
        assert '/v1/text-tools/catalog' in s, rel
        assert '/v1/text-tools/run/' in s, rel
        assert '文字工具' in s, rel

def test_b358_catalog_frontend_connected_semantic():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.text_tools_api import router
    app = FastAPI()
    app.include_router(router)
    c = TestClient(app)
    body = c.get('/v1/text-tools/catalog').json()
    assert body['api_pending'] == 0
    assert body['frontend_connected'] == body['total'] >= 34
    assert all(t['frontend_connected'] is True for t in body['tools'])
    r = c.post('/v1/text-tools/run/word-stem', json={'text': 'RUNNING runs'})
    assert r.status_code == 200, r.text

def test_b358_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b358_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B358-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186','七帽','自嘲清单','承诺登记','随机盲抽','不加管家','真接通','判定层','欠账','满分','吊死','开源','localStorage','闭环日期','还账','前端入口']:
        assert k in doc, k
