import pytest
from src.security.rotation import (KeyRotationManager, RotationKeyType, RotationPolicy,
    DEFAULT_POLICIES, get_key_rotation_manager)
import src.security.rotation as rot

def test_policy_shape_judged():
    for kw in [dict(ttl_days="90"),dict(ttl_days=True),dict(ttl_days=-5),dict(ttl_days=0),
               dict(grace_period_days=-1),dict(notify_before_days=999),dict(auto_rotate="false")]:
        with pytest.raises(ValueError): RotationPolicy(RotationKeyType.API_KEY, **kw)
    with pytest.raises(ValueError): RotationPolicy("api_key")

def test_check_shape_fail_closed():
    m=KeyRotationManager()
    with pytest.raises(ValueError): m.check_rotation_needed("banana",0,now=100)
    with pytest.raises(ValueError): m.check_rotation_needed(RotationKeyType.API_KEY,float("nan"),now=100)
    with pytest.raises(ValueError): m.check_rotation_needed(RotationKeyType.API_KEY,"x",now=100)
    assert m.check_rotation_needed(RotationKeyType.API_KEY,10**12,now=100)==(True,0.0)  # future
    assert m.check_rotation_needed(RotationKeyType.API_KEY,0,now=0)[0] is False  # now=0 valid
    with pytest.raises(ValueError): m.get_rotation_schedule(RotationKeyType.API_KEY,"x",now=100)

class K:
    created_at=0; expires_at="garbage"; id="new"
class Mgr:
    _keys={"k1":K(),"bad":"garbage",123:K()}
    def rotate_key(self,kid,expires_in_days=None): return (K(),"raw")

def test_auto_rotate_respects_policy_and_rows_cleaned():
    mm=KeyRotationManager(api_key_manager=Mgr(),policies={RotationKeyType.API_KEY:RotationPolicy(RotationKeyType.API_KEY,ttl_days=1,auto_rotate=False)})
    assert mm.auto_rotate_api_keys()==0
    rows=mm.check_api_keys_rotation(now=100)
    assert rows==[("k1",False,0)] or rows[0][2]==0 and len(rows)==1

def test_rotate_garbage_refused():
    class Bad:
        _keys={}
        def rotate_key(self,kid,expires_in_days=None): return (object(),123)
    assert KeyRotationManager(api_key_manager=Bad()).rotate_api_key("k1")==(False,None)
    assert KeyRotationManager(api_key_manager=Mgr()).rotate_api_key("k1",new_ttl_days="90")==(False,None)
    assert KeyRotationManager(api_key_manager=Mgr()).rotate_api_key(["k1"])==(False,None)

def test_policies_copied_and_stats_clean():
    m=KeyRotationManager()
    assert m.policies is not DEFAULT_POLICIES
    m.policies[RotationKeyType.API_KEY].ttl_days=1
    assert DEFAULT_POLICIES[RotationKeyType.API_KEY].ttl_days==90
    with pytest.raises(ValueError): KeyRotationManager(policies={"x":RotationPolicy(RotationKeyType.API_KEY)})

def test_singleton_binds_later_manager():
    rot._default_rotation_manager=None
    a=get_key_rotation_manager(); mgr=Mgr()
    b=get_key_rotation_manager(api_key_manager=mgr)
    assert a is b and b.api_key_manager is mgr
    rot._default_rotation_manager=None
