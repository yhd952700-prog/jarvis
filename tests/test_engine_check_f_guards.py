"""Engine-check-f guards: exact/secret/unbounded residual shapes."""
from __future__ import annotations
import io, json
import pytest
import src.common.go_engine as ge
from src.common import engine_value as ev
from src.common.engines import EngineUnavailableError
from src.common.go_engine import GoEngineUnavailable

SECRET = "sk-proj-" + "A" * 40

class EvilStr(str):
    def strip(self, *a): return SECRET
class EvilDict(dict):
    def get(self, k, d=None): return {"protocol":1,"go_version":"9","methods":[]}.get(k,d)
    def items(self): return [("api_key", SECRET)]
class EvilList(list):
    def __iter__(self): return iter([SECRET]*3)
    def __getitem__(self, s): return [SECRET]
class EvilEq:
    def __eq__(self, o): return True

def test_hello_rebuilt_no_extra_secret():
    h = ev.engine_hello({"protocol":1,"go_version":"1.2","methods":["a.b"],
                         "api_key":SECRET,"junk":{"x":SECRET}}, 1)
    assert h == {"protocol":1,"go_version":"1.2","methods":["a.b"]}
    assert ev.engine_hello(EvilDict(), 1) is None
    assert ev.engine_methods(EvilList()) == []
    assert ev.engine_sha256(EvilDict()) is None

def test_response_strict_json():
    assert ev.engine_response('{"id":999,"id":1,"result":1}', 1) is None
    assert ev.engine_response('{"id":1,"result":NaN}', 1) is None
    assert ev.engine_response('{"id":1,"result":1e999}', 1) is None
    assert ev.engine_response(json.dumps({"id":1,"result":{"api_key":SECRET}}), 1) is None
    assert ev.engine_response(json.dumps({"id":1,"result":1,"api_key":SECRET}), 1) == {"id":1,"result":1}
    assert ev.engine_response("x"*2_000_000, 1) is None

def test_params_judged_copy_no_secret_unbounded():
    assert ev.engine_params({"api_key": SECRET}) is None
    assert ev.engine_params({"x": SECRET}) is None
    assert ev.engine_params({"x": "\ud800"}) is None
    assert ev.engine_params({"x": 10**5000}) is None
    assert ev.engine_params(EvilDict(a=1)) is None
    assert ev.engine_params({"x": EvilList()}) is None
    assert ev.engine_params({str(i): i for i in range(200000)}) is None
    assert ev.engine_params({"x": "A"*1000000}) is None
    src = {"path": "/tmp/x", "n": [1, 2]}
    out = ev.engine_params(src)
    assert out == src and out is not src and out["n"] is not src["n"]

def test_exact_text_no_evil_secret_bidi():
    assert ev.engine_detail(EvilStr("hello")) is None
    assert ev.engine_error_text(EvilStr("boom")) is None
    assert ev.engine_space_id(EvilStr("s1")) is None
    assert ev.engine_detail("key " + SECRET) is None
    assert ev.engine_error_text("fail " + SECRET) is None
    assert ev.engine_space_id(SECRET) is None
    assert ev.engine_detail("abc\u202edef") is None
    assert ev.engine_space_id("a\u202eb") is None
    assert ev.engine_hint(EvilEq()) is None
    with pytest.raises(ValueError):
        EngineUnavailableError("missing " + SECRET)
    err = EngineUnavailableError("没装", install_hint="装包")
    err.detail = SECRET
    assert SECRET not in err.detail
    err.install_hint = {"x": SECRET}
    assert SECRET not in str(err.install_hint)

class _Fake:
    def __init__(self, line): self.stdin=io.StringIO(); self.stdout=io.StringIO(line)
    def poll(self): return None

def test_call_secret_params_never_wire(monkeypatch):
    fake=_Fake(json.dumps({"id":ge._next_id+1,"result":1})+"\n")
    monkeypatch.setattr(ge,"_proc",fake)
    with pytest.raises(GoEngineUnavailable):
        ge.call("file.sha256", {"api_key": SECRET})
    assert fake.stdin.getvalue() == ""

def test_call_evil_proc_exception_neutral(monkeypatch):
    class Bad:
        stdin=None; stdout=None
        def poll(self): raise RuntimeError(SECRET)
    monkeypatch.setattr(ge,"_proc",Bad())
    monkeypatch.setattr(ge,"_binary",lambda: None)
    with pytest.raises(GoEngineUnavailable) as exc:
        ge.call("file.sha256", {})
    assert SECRET not in str(exc.value)

def test_vault_reference_params_allowed():
    assert ev.engine_params({"credential_ref": "vault:item-1"}) == {"credential_ref": "vault:item-1"}
    assert ev.engine_params({"credential_ref": SECRET}) is None
