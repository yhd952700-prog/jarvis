from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_own_ids_use_crypto_random():
    for p in ["ui2-clean/index.html","ui2-workbench/index.html"]:
        t=(ROOT/p).read_text()
        assert 'mh-acct-"+Date.now()+"-"+Math.random' not in t
        assert '"apps-"+Date.now()+"-"+Math.random' not in t
        assert "const r=Math.random()*16|0" not in t
        assert t.count("crypto.getRandomValues")>=3
