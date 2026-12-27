import pytest
from src.dual_engine import registry_fields as r
from src.dual_engine.computer import SidecarUnavailableError

def test_space_judged():
    assert r.envelope_space_id({"api_key":"SECRET"})=="global_legacy"
    assert r.envelope_space_id("x"*100000)=="global_legacy"
    assert r.envelope_space_id(" s1 ")=="s1"

def test_build_judged():
    for m,p in [(["x"],{}),("SECRET_METHOD",{}),("avatar_id","abc")]:
        with pytest.raises(r.RegistryFieldsContractError) as e:
            r.build_request(m,"s1",p)
        assert "SECRET" not in str(e.value)
    req=r.build_request("avatar_id","s1",{"api_key":"SECRET","allow_chief":True,"kind":"empty"})
    assert req["params"]=={"allow_chief":True,"kind":"empty"}
    with pytest.raises(Exception):
        r.build_request("avatar_id",{"api_key":"SECRET"},{})

def test_unwrap_judged():
    with pytest.raises(r.RegistryFieldsContractError):
        r.unwrap_response("x")
    with pytest.raises(r.RegistryFieldsContractError) as e:
        r.unwrap_response({"ok":False,"error":{"name":{"k":"SECRET"},"message":["SECRET"],"params":{"api_key":"SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(r.RegistryFieldsRefusalError) as e:
        r.unwrap_response({"ok":False,"error":{"name":"RegistryFieldsCoreError","reason":"bad_avatar","message":"no","params":{"api_key":"SECRET","kind":"custom"}}})
    assert e.value.params=={"kind":"custom"}

def test_sidecar_and_judge_judged():
    touched=[]
    class S:
        def call(self,*a,**k): touched.append(1); return "garbage"
    with pytest.raises(SidecarUnavailableError):
        r.sidecar_transport(S())({"space_id":{"api_key":"SECRET"},"method":"avatar_id","params":{}})
    assert not touched
    with pytest.raises(SidecarUnavailableError) as e:
        r.sidecar_transport(S())({"space_id":"s1","method":"avatar_id","params":{}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(r.RegistryFieldsContractError):
        r.judge("avatar_id","s1","abc")
