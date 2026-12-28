"""Capability check b guards (docs/CAPABILITY-CHECK-B-20261227.md)."""
import pytest
from src.common import capability_value as cv
from src.kernels.capability import (CapabilityEntry, CapabilityQuery,
    CapabilityRegistry, CapabilityScope)

def entry(**kw):
    base=dict(id="x",version="1.0.0",namespace="core",name="X",description="d",
              scope=CapabilityScope.L1,owner="o1",tags={"a"})
    base.update(kw); return CapabilityEntry(**base)

class EvilStr(str):
    def strip(self,*a,**k): return "sk-secret-value"
class EvilEq(str):
    def __eq__(self,o): return True
    def __hash__(self): return 1
class EvilInt(int):
    def __le__(self,o): return True
    def __ge__(self,o): return True
class EvilSet(set):
    def __iter__(self): yield "sk-secret"

def test_value_exact_shapes():
    assert cv.single_line_or_none(EvilStr("ok")) is None
    assert cv.text_or_none(EvilStr("ok")) is None
    assert cv.token_or_none(EvilStr("ok")) is None
    assert cv.enum_value_or_none(EvilEq("banana"),("L1","L7")) is None
    assert cv.enum_value_or_none(type("X",(),{"value":"L7"})(),("L1","L7")) is None
    assert cv.enum_value_or_none(CapabilityScope.L7,("L1","L7"))=="L7"
    assert cv.days_or_none(EvilInt(99999)) is None
    assert cv.actions_or_none(EvilSet()) is None
    assert cv.actions_or_none([EvilStr("read")]) is None
    assert cv.metadata_or_none({"a":[{"api_key":"sk-x"}]})=={"a":[{}]}
    assert cv.metadata_or_none({"a":"x"*100000})["a"] != "x"*100000
    class ED(dict):
        def items(self): return [("k","sk-secret")]
    assert cv.metadata_or_none(ED()) is None
    with pytest.raises(ValueError): entry(id=EvilStr("y"))
    with pytest.raises(ValueError): entry(scope=EvilEq("banana"))
    with pytest.raises(ValueError): entry(traceability_chain="abc")

def test_tampered_stored_entry_never_widens_or_crashes():
    reg=CapabilityRegistry(); reg.register(entry())
    stored=list(reg._capabilities.values())[0]
    stored.scope=CapabilityScope.L7
    assert reg.check_scope("x",CapabilityScope.L7).allowed is False
    assert reg.lookup("x") is None
    reg2=CapabilityRegistry(); reg2.register(entry())
    s2=list(reg2._capabilities.values())[0]; s2.status="active"
    assert reg2.check_scope("x",CapabilityScope.L1).allowed is False
    assert reg2.deprecate("x") is False
    assert reg2.count_active()==0
    reg3=CapabilityRegistry(); reg3.register(entry())
    s3=list(reg3._capabilities.values())[0]; s3.metadata=["x"]; s3.dependencies="abc"; s3.tags="a"
    assert reg3.lookup("x") is None
    assert reg3.query(CapabilityQuery(tags={"a"}))==[]
    assert reg3.get_all_by_tag("a")==[]

def test_tampered_alias_and_index():
    reg=CapabilityRegistry(); reg.register(entry()); reg.register(entry(id="y"))
    assert reg.deprecate("x","core","y","core") is True
    reg._deprecated_aliases["core.x@v1.0.0"]=["sk-secret"]
    assert reg.resolve_deprecated("core.x@v1.0.0") is None
    reg._by_owner["o1"]="core.y@v1.0.0"
    assert reg.get_all_by_owner("o1")==[]
    # legit paths still work
    assert reg.lookup("y").scope is CapabilityScope.L1
    assert reg.check_scope("y",CapabilityScope.L1).allowed is True
