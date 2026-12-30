import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_b357_real_jobs_frontend_entry_both_index():
    for rel in ['ui2-clean/index.html', 'ui2-workbench/index.html']:
        s = (ROOT / rel).read_text(encoding='utf-8')
        assert 'beauty6-b357' in s, rel
        assert 'jc-realjobs' in s, rel
        assert 'id="realJobsWrap"' in s, rel
        assert 'id="phRealJobsWrap"' in s, rel
        assert 'realJobsCatalog' in s, rel
        assert 'runRealJob' in s, rel
        assert '/v1/real-jobs/catalog' in s, rel
        assert '/v1/real-jobs/run/' in s, rel
        assert '真活工具' in s, rel

def test_b357_catalog_frontend_connected_semantic():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from src.gateway.real_jobs_api import router
    app = FastAPI(); app.include_router(router)
    body = TestClient(app).get('/v1/real-jobs/catalog').json()
    assert body['api_pending'] == 0
    assert body['frontend_connected'] == body['total'] >= 97
    assert all(j['frontend_connected'] is True for j in body['jobs'])

def test_b357_no_new_manager_186_kept():
    chk = (ROOT / 'docs/MASTER-186-CHECKLIST-20261227.md').read_text(encoding='utf-8')
    assert '- [ ] 029' in chk

def test_b357_dual_doc():
    a = (ROOT / 'ui2-clean/index.html').read_bytes()
    b = (ROOT / 'ui2-workbench/index.html').read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / 'docs/CLICK-AUDIT-B357-20261228.md').read_text(encoding='utf-8')
    for k in ['自首','前科','对手','新加','修了','还剩','186','七帽','自嘲清单','承诺登记','随机盲抽','不加管家','真接通','判定层','欠账','满分','吊死','开源','localStorage','闭环日期','还账','前端入口']:
        assert k in doc, k
