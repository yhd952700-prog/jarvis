import sys; sys.path.insert(0,'/tmp/hot7')
from src.common.rea_status import rea_boundary_check, rea_status
def test_status():
    s=rea_status(); assert s['pinned_version']=='7.2.0' and s['bundled'] is False and s['runs_reverse_engineering'] is False
def test_gate():
    assert rea_boundary_check('own','audit',True)['allowed'] is True
    assert rea_boundary_check('authorized','debug',True)['allowed'] is True
    assert rea_boundary_check('own','audit',False)['allowed'] is False
    assert rea_boundary_check('third_party','audit',True)['allowed'] is False
    for p in ('drm_bypass','anti_cheat_bypass','clone','unauthorized_access','bogus'):
        assert rea_boundary_check('own',p,True)['allowed'] is False
