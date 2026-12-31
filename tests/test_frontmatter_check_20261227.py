"""frontmatter-check: skill frontmatter adapter shapes fail closed."""
from __future__ import annotations

import pytest

S = "SECRETXYZ"
M = "skill_frontmatter_judgement"


def test_envelope_and_build_judged():
    from src.dual_engine import skill_frontmatter_judgement as f

    assert f.envelope_space_id({"api_key": S}) == "global_legacy"
    assert f.envelope_space_id("x" * 100000) == "global_legacy"
    assert f.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(f.SkillFrontmatterContractError) as e:
        f.build_request([M], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(f.SkillFrontmatterContractError) as e:
        f.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(f.SkillFrontmatterContractError):
        f.build_request(M, "global_legacy", "abc")
    req = f.build_request(M, "global_legacy",
                          {"api_key": S, "phase": "boundary",
                           "is_str": True, "runs": [[1, 3]]})
    assert req["params"] == {"phase": "boundary", "is_str": True,
                             "runs": [[1, 3]]}
    with pytest.raises(Exception) as e:
        f.build_request(M, "x" * 100000, {})
    assert "x" * 100 not in str(e.value)
    with pytest.raises(Exception) as e:
        f.build_request(M, {"api_key": S}, {})
    assert S not in str(e.value)


def test_unwrap_judged():
    from src.dual_engine import skill_frontmatter_judgement as f

    with pytest.raises(f.SkillFrontmatterContractError):
        f.unwrap_response("nope")
    with pytest.raises(f.SkillFrontmatterContractError) as e:
        f.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(f.SkillFrontmatterContractError) as e:
        f.unwrap_response({"ok": False, "error": S})
    assert S not in str(e.value)
    # True TS refusal stays typed with reason; params cleaned.
    with pytest.raises(f.SkillFrontmatterRefusalError) as e:
        f.unwrap_response({"ok": False, "error": {
            "name": "SkillFrontmatterCoreError",
            "reason": "space_mismatch", "message": "mismatch",
            "params": {"api_key": S, "phase": "boundary"}}})
    assert e.value.reason == "space_mismatch"
    assert S not in str(e.value.params)
    assert f.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_fail_closed():
    from src.dual_engine import skill_frontmatter_judgement as f

    def boom(request):
        raise RuntimeError(S)

    with pytest.raises(Exception) as e:
        f.SkillFrontmatterClient(boom).call(M, "global_legacy", {})
    assert S not in str(e.value)

    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": 1}

    with pytest.raises(Exception):
        f.sidecar_transport(SC())({
            "space_id": {"api_key": S}, "method": M,
            "params": {"api_key": S}})
    assert touched == []
    with pytest.raises(Exception):
        f.sidecar_transport(SC())("junk")
    assert touched == []

    class Junk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(Exception) as e:
        f.sidecar_transport(Junk())({
            "space_id": "global_legacy", "method": M, "params": {}})
    assert S not in str(e.value)

    class Down:
        def call(self, *a, **k):
            raise RuntimeError(S)

    with pytest.raises(Exception) as e:
        f.sidecar_transport(Down())({
            "space_id": "global_legacy", "method": M, "params": {}})
    assert S not in str(e.value)

    # Typed TS refusal still maps to envelope.
    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError(
                "SkillFrontmatterCoreError[space_mismatch]: nope")

    out = f.sidecar_transport(Refuse())({
        "space_id": "global_legacy", "method": M, "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "space_mismatch"

    # judge() bare-string params judged, never char-split/crash raw.
    with pytest.raises(f.SkillFrontmatterContractError):
        f.judge(M, "abc")
