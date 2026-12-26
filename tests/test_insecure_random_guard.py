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

def test_w4_link_card_asserts_exact_hostname():
    # CodeQL py/incomplete-url-substring-sanitization x3 was a test
    # assertion; exact hostname comparison is stronger, not weaker.
    for name in ["w4-e5s2-playwright.py", "w4-e5s3-playwright.py",
                 "w4-e5s4-playwright.py"]:
        t = (ROOT / "w4-tools" / name).read_text()
        assert "hostname === 'example.com'" in t
        assert "'example.com' in pg.locator" not in t
