import pytest
from pydantic import ValidationError
from src.gateway.offline import LocalGenerateRequest, _status_payload
from src.ai.local_model import LocalModelHarness, LocalModelError

def test_false_string_never_online():
    s=_status_payload({"online":"false","detail":["x"],"checked_at":{"a":1}})
    assert s["online"] is False and s["mode"]!="online"
    assert isinstance(s["probe"]["detail"],str) and s["checked_at"] is None

def test_garbage_probe_offline_not_crash():
    for p in [None,[],"online",42]:
        s=_status_payload(p); assert s["online"] is False

def test_request_shape():
    for kw in [dict(prompt="   "),dict(prompt="x",backend="banana"),dict(prompt="x",backend="s"*100),dict(prompt="x",max_tokens=True),dict(prompt="x",approval_id="evil")]:
        with pytest.raises(ValidationError): LocalGenerateRequest(**kw)
    assert LocalGenerateRequest(prompt=" hi ",backend="stub").prompt=="hi"

def test_llama_container_text_refused():
    h=LocalModelHarness(); h._loaded_model="m"
    h._llm=lambda prompt,max_tokens,stop:{"choices":[{"text":["evil"]}]}
    with pytest.raises(LocalModelError): h._generate_llama_cpp("hi",8,0.0)
    h._llm=lambda prompt,max_tokens,stop:{"choices":[{"text":123}]}
    with pytest.raises(LocalModelError): h._generate_llama_cpp("hi",8,0.0)

def test_load_and_error_shape():
    h=LocalModelHarness()
    try: h.load(["evil"])
    except LocalModelError as e: assert "evil" not in str(e)
    e=LocalModelError(["x"],code=["evil"]); assert isinstance(str(e),str) and isinstance(e.code,str) and "evil" not in e.code
