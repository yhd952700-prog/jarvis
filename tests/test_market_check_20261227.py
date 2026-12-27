"""market-check guard: share package shapes fail closed, no secret riding."""
import base64, io, json, zipfile
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from src.common.hash_chain import canonical_bytes
from functools import partial
from src.gateway.skill_share import (SkillShareError, build_share_package,
    is_share_package, load_or_create_signer, signer_fingerprint,
    verify_share_package)
S = {"api_key": "SECRET123"}
FILES = {"SKILL.md": b"# hi"}
def build(signer=None, files=None, **kw):
    signer = signer or Ed25519PrivateKey.generate()
    d = dict(skill_id="demo", name="Demo", version="1.0.0", space_id="s1",
             signer=signer, exported_at="2026-01-01T00:00:00+00:00")
    d.update(kw)
    return build_share_package(files or FILES, **d), signer
def verify(blob, signer, **kw):
    d = dict(expected_space_id="s1",
             trusted_fingerprints={signer_fingerprint(signer.public_key())},
             max_total_bytes=100000)
    d.update(kw)
    return verify_share_package(blob, **d)
def test_build_garbage_refused_no_secret():
    for kw in (dict(skill_id=S), dict(name=S), dict(space_id=S),
               dict(exported_at=S), dict(signer="x"), dict(name="x"*5000),
               dict(skill_id="a/b")):
        with pytest.raises(SkillShareError):
            build(**kw)
    for files in ({"SKILL.md": "text"}, {("a",): b"x", "SKILL.md": b"y"},
                  {"SKILL.md": b"y", "C:/evil.txt": b"z"},
                  {"SKILL.md": b"y", "a\nb.txt": b"z"},
                  {"SKILL.md": b"y", "../evil.txt": b"z"}):
        with pytest.raises(SkillShareError):
            build(files=files)
    class Evil(str):
        def __contains__(self, x): raise RuntimeError("SECRET123")
    with pytest.raises(SkillShareError):
        build(skill_id=Evil("demo"))
def test_verify_garbage_fail_closed():
    blob, signer = build()
    for kw in (dict(max_total_bytes=float("inf")),
               dict(max_total_bytes=float("nan")),
               dict(max_total_bytes="false"), dict(max_total_bytes=True),
               dict(trusted_fingerprints=signer_fingerprint(signer.public_key())),
               dict(trusted_fingerprints=[S]),
               dict(expected_space_id=S)):
        with pytest.raises(SkillShareError):
            verify(blob, signer, **kw)
    with pytest.raises(SkillShareError):
        verify("x", signer)
    assert not is_share_package(None)
    assert not is_share_package("x")
def _craft(manifest, raw=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("JARVIS-SHARE.json",
                   raw if raw is not None else json.dumps(manifest))
        z.writestr("demo/SKILL.md", b"# hi")
    return buf.getvalue()
def test_manifest_garbage_and_secret_not_riding():
    blob, signer = build()
    base = json.loads(zipfile.ZipFile(io.BytesIO(blob)).read("JARVIS-SHARE.json"))
    m = dict(base); m["signer"] = "evil"
    with pytest.raises(SkillShareError):
        verify(_craft(m), signer)
    # duplicate keys rejected even when last wins to the signed value
    raw = json.dumps(base).replace('"space_id": "s1"',
                                   '"space_id": "s2", "space_id": "s1"')
    with pytest.raises(SkillShareError):
        verify(_craft(base, raw=raw), signer)
    # signed extra secret keys never ride into returned manifest
    m = dict(base); m["extra"] = S
    canon = partial(canonical_bytes, ensure_ascii=False)
    unsigned = {k: v for k, v in m.items() if k != "signature"}
    m["signature"] = base64.b64encode(signer.sign(canon(unsigned))).decode()
    verified = verify(_craft(m), signer)
    assert "extra" not in verified.manifest
    assert "SECRET123" not in json.dumps(verified.manifest)
def test_signer_path_garbage(tmp_path):
    with pytest.raises(SkillShareError):
        load_or_create_signer(S)
    with pytest.raises(SkillShareError):
        load_or_create_signer(str(tmp_path))
    link = tmp_path / "link.pem"
    target = tmp_path / "target.pem"
    target.write_text("x")
    link.symlink_to(target)
    with pytest.raises(SkillShareError):
        load_or_create_signer(str(link))
def test_round_trip_still_works():
    blob, signer = build()
    assert verify(blob, signer).files == FILES
