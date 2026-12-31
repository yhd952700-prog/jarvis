from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_own_ids_use_crypto_random():
    for p in ["ui2-clean/index.html","ui2-workbench/index.html"]:
        t=(ROOT/p).read_text()
        assert 'mh-acct-"+Date.now()+"-"+Math.random' not in t
        assert '"apps-"+Date.now()+"-"+Math.random' not in t
        assert "const r=Math.random()*16|0" not in t
        assert t.count("crypto.getRandomValues")>=3

def test_newuuid_fallback_uses_crypto_not_math_random():
    # CodeQL js/insecure-randomness x2: UUID fallback must use
    # crypto.getRandomValues; remaining Math.random is jitter/vendor only.
    foundation = (ROOT / "ui2-clean/foundation.inline.js").read_text()
    assert "Math.random" not in foundation
    for p in ["ui2-clean/index.html", "ui2-workbench/index.html"]:
        t = (ROOT / p).read_text()
        assert "var r = Math.random()" not in t
        assert "Math.floor(Math.random()" not in t
