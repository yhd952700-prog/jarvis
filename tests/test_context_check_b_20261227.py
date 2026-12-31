"""context-check-b guards: residual context shapes fail-closed."""
import json

import pytest

from src.ai import context_budget as cb
from src.ai import context_compression as cc


class EvilStr(str):
    def __new__(cls, value="x" * 10):
        return super().__new__(cls, value)

    def strip(self, *a):
        raise RuntimeError("SECRET_HOOK")

    def __iter__(self):
        raise RuntimeError("SECRET_ITER")


LOG = "\n".join(
    f"2026-01-01T00:00:00 INFO line {i} " + "x" * 80 for i in range(60))


def test_evil_text_hooks_never_run():
    assert cc.classify(EvilStr()) == cc.KIND_OTHER
    assert cb.estimate_tokens(EvilStr("abcd")) == 1
    with pytest.raises(ValueError):
        cc.retrieve_token({"api_key": "SECRET"}, "t")
    with pytest.raises(ValueError):
        cc.retrieve_token("s1", {"api_key": "SECRET"})


def test_engine_result_evil_and_audit_bounded():
    class EvilResult:
        @property
        def text(self):
            raise RuntimeError("SECRET_RESULT")

    class Eng:
        def available(self):
            return "false"

        def compress_text(self, t, k):
            return EvilResult()

    out = cc.compress_tool_output(LOG, space_id="s1", engine=Eng())
    assert out.compressed is False and out.text == LOG

    class Eng2:
        def available(self):
            return True

        def compress_text(self, t, k):
            return cc.EngineResult('{"a":1}', True, 10, 1)

    seen = []
    js = json.dumps({"data": ["x" * 5000]})
    out = cc.compress_tool_output(
        js, space_id="s" * 100000, principal_id="p" * 100000,
        tool_name="t" * 100000, engine=Eng2(),
        audit=lambda e, d: seen.append(d))
    assert out.compressed is True
    assert all(len(v) <= 256 for v in seen[0].values()
               if isinstance(v, str))


def test_store_symlink_dupkey_huge_and_ids(tmp_path):
    store = cc.SpaceOriginalStore(base=tmp_path / "store")
    tok = store.put("s1", "hello original")
    path = store._path("s1", tok)
    victim = tmp_path / "victim.json"
    victim.write_text(json.dumps(
        {"space_id": "s1", "expires_at": 9999999999,
         "text": "OUTSIDE_SECRET"}))
    path.unlink()
    path.symlink_to(victim)
    assert store.get("s1", tok) is None
    path.unlink()
    path.write_text(
        '{"space_id":"s1","expires_at":1,'
        '"expires_at":9999999999,"text":"REVIVED"}')
    assert store.get("s1", tok) is None
    path.write_text(json.dumps(
        {"space_id": "s1", "expires_at": 9999999999,
         "text": "z" * 20_000_000}))
    assert store.get("s1", tok) is None
    with pytest.raises(ValueError):
        store.put("s1", "y" * 5_000_000)
    with pytest.raises(ValueError):
        store.put("s" * 100000, "hi")
    with pytest.raises(ValueError):
        cc.SpaceOriginalStore(base={"api_key": "SECRET"})


def test_budget_verdict_backfill_judged(monkeypatch):
    import src.dual_engine.context_budget_judgement as jud
    orig = jud.judge
    monkeypatch.setattr(
        jud, "judge",
        lambda m, s, f: {"source": "env"}
        if m == "resolve_context_window" else orig(m, s, f))
    with pytest.raises(TypeError):
        cb.resolve_context_window()
    monkeypatch.setattr(
        jud, "judge",
        lambda m, s, f: {"source": "known", "window": "SECRET"}
        if m == "resolve_context_window" else orig(m, s, f))
    with pytest.raises(TypeError) as exc:
        cb.resolve_context_window()
    assert "SECRET" not in str(exc.value)
    monkeypatch.setattr(
        jud, "judge",
        lambda m, s, f: {"parts": [{"i": -1, "take": 5,
                                    "layer": "key"}]}
        if m == "deterministic_summary" else orig(m, s, f))
    with pytest.raises(TypeError):
        cb.deterministic_summary(
            [{"content": "First fact here."},
             {"content": "Other msg here."}])


def test_trim_verdict_and_summarize_judged(monkeypatch):
    import src.dual_engine.context_budget_judgement as jud
    orig = jud.judge
    hist = [{"role": "user", "content": "first"},
            {"role": "assistant", "content": "second"}]

    def fake(method, space, facts):
        if method == "trim_plan":
            return {"action": "plan", "selected_indices": [-1],
                    "dropped_indices": [], "summary_mode": "none",
                    "budget": 100, "base": 1, "used": 1,
                    "dropped_turns": 0, "kept_turns": 1,
                    "window": 2000}
        if method == "trim_counts":
            return {"estimated": 2, "summary_tokens": 0}
        return orig(method, space, facts)

    monkeypatch.setattr(jud, "judge", fake)
    with pytest.raises(TypeError):
        cb.trim_history(hist, window_tokens=2000,
                        system_text="sys", current_message="now")
    monkeypatch.setattr(jud, "judge", orig)
    big = [{"role": "user", "content": "hello " * 200},
           {"role": "assistant", "content": "world " * 200}] * 10
    with pytest.raises(ValueError):
        cb.trim_history(big, window_tokens=2000, system_text="sys",
                        current_message="now",
                        summarize="notcallable")


def test_legit_paths_still_work(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_CONTEXT_WINDOW", raising=False)
    assert cb.resolve_context_window(configured=32000) == (32000,
                                                           "config")
    store = cc.SpaceOriginalStore(base=tmp_path / "s")
    tok = store.put("s1", "hello original")
    assert store.get("s1", tok) == "hello original"
    assert cc.classify('{"a": 1}') == cc.KIND_JSON
    assert cb.estimate_tokens("abcd") == 1
