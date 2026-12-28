"""clock-check-c guards: garbage injected clocks never crash/loop."""
import math
import pytest
from src.voice.session import VoiceSession
from src.desktop import startup
from src.avatar_state.engine import AvatarStateEngine

def boom(): raise RuntimeError("boom")
GARBAGE=[lambda:float("nan"),lambda:float("inf"),lambda:"x",lambda:True,lambda:-5.0,boom,None,"x"]

@pytest.mark.parametrize("clk",GARBAGE)
def test_voice_garbage_clock(clk):
    s=VoiceSession(clock=clk)
    assert math.isfinite(s.status()["state_seconds"])
    s._set_state("listening"); assert math.isfinite(s.status()["state_seconds"])

@pytest.mark.parametrize("clk",GARBAGE)
def test_startup_garbage_clock_times_out(clk,monkeypatch):
    monkeypatch.setattr(startup,"probe_startup",lambda u:{"reachable":False,"state":"starting","body":None,"error":None,"legacy":False})
    # real monotonic fallback + tiny timeout: must terminate, not loop
    r=startup.wait_until_ready("http://x",timeout=0.01,sleep=lambda s:None,clock=clk)
    assert r["state"]=="timeout" and math.isfinite(r["elapsed"])

@pytest.mark.parametrize("clk",GARBAGE)
def test_avatar_garbage_clock(clk):
    e=AvatarStateEngine(clock=clk)
    assert e.tick()==[]
    counts=e.expire_transient_on_restore()
    assert isinstance(counts,dict)

def test_avatar_explicit_garbage_now_still_refused():
    e=AvatarStateEngine(clock=lambda:1700000000.0)
    with pytest.raises(ValueError): e.tick(now=float("nan"))
