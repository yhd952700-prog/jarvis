import pytest
from src.dual_engine.host_model_stream import make_model_stream_handler
from src.dual_engine.runtime import RuntimeContractError

class P:
    model="m"; supports_tool_calls=True
    def chat_stream(self,messages,tools=None):
        assert tools and tools[0]["name"]=="calc"
        yield {"type":"tool_call","id":"c1","name":"calc","arguments":'{"x":1}'}
    def close(self): pass
class NoTools:
    model="m"
    def chat_stream(self,messages): yield "hi"
    def close(self): pass

def req(**p): return {"employee_id":"e","payload":p}
MSG=[{"role":"user","content":"go"}]
TOOLS=[{"name":"calc","description":"d","parameters":{"type":"object"}}]

def test_switch_off_refuses_not_drops(monkeypatch):
    monkeypatch.delenv("JARVIS_OPENCLAW_MODEL_TOOLS",raising=False)
    h=make_model_stream_handler(lambda e,m:P())
    with pytest.raises(RuntimeContractError) as e: h(req(messages=MSG,tools=TOOLS))
    assert e.value.reason=="tools_unsupported"

def test_structured_tool_calls(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENCLAW_MODEL_TOOLS","1")
    h=make_model_stream_handler(lambda e,m:P())
    r=h(req(messages=MSG,tools=TOOLS))
    assert r["tool_calls"]==[{"id":"c1","name":"calc","arguments":{"x":1}}]

def test_provider_without_surface_refuses(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENCLAW_MODEL_TOOLS","1")
    h=make_model_stream_handler(lambda e,m:NoTools())
    with pytest.raises(RuntimeContractError) as e: h(req(messages=MSG,tools=TOOLS))
    assert e.value.reason=="tools_unsupported"

def test_history_mapping_and_apikey_refused(monkeypatch):
    monkeypatch.setenv("JARVIS_OPENCLAW_MODEL_TOOLS","1")
    h=make_model_stream_handler(lambda e,m:NoTools())
    hist=[{"role":"assistant","content":"","tool_calls":[{"id":"c1","name":"calc","arguments":{}}]},
          {"role":"tool","content":"2","tool_call_id":"c1"}]
    assert h(req(messages=hist))["text"]=="hi"
    with pytest.raises(RuntimeContractError):
        h(req(messages=MSG,apiKey="x"))
    with pytest.raises(RuntimeContractError):  # tool_calls on user = misaligned
        h(req(messages=[{"role":"user","content":"x","tool_calls":[]}]))
