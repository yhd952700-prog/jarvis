import math, pytest
from src.kernels.audit import AuditEvent, AuditEventType, AuditScope, get_audit_write_health
BASE=dict(event_id="e1",event_type=AuditEventType.ACCESS_CHECK,principal_id="p",scope=AuditScope.L0,timestamp=1.0,correlation_id="c",outcome="allow")
def test_enum_str_normalized():
    e=AuditEvent(**{**BASE,"event_type":"access_check","scope":"L0"})
    assert e.event_type is AuditEventType.ACCESS_CHECK and e.scope is AuditScope.L0
    assert e.to_dict()["event_type"]=="access_check"
@pytest.mark.parametrize("mod",[{"event_type":"banana"},{"scope":"banana"},{"principal_id":["x"]},{"details":"str"},{"timestamp":math.nan},{"timestamp":True},{"outcome":"false words"},{"event_id":""},{"event_hash":["x"]}])
def test_garbage_rejected(mod):
    with pytest.raises(ValueError): AuditEvent(**{**BASE,**mod})
def test_details_copied():
    d={"a":{"b":1}}; e=AuditEvent(**{**BASE,"details":d}); d["a"]["b"]=9
    assert e.details["a"]["b"]==1
def test_health_bad_now():
    assert get_audit_write_health(now="banana")["inflight"]==0
    assert get_audit_write_health(now=math.nan)["inflight"]==0
def test_none_correlation_and_unknown_hash_alg_contract():
    # Established contract (batch append + hash-chain tests):
    # correlation_id=None constructs (store fills a uuid on append);
    # an unknown hash_alg constructs but compute_hash refuses it
    # fail-closed instead of falling back to the default.
    e=AuditEvent(**{**BASE,"correlation_id":None})
    assert e.correlation_id is None
    e=AuditEvent(**{**BASE,"hash_alg":"banana"})
    with pytest.raises(ValueError): e.compute_hash()
