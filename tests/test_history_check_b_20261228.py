"""History-check-b guards (2026-12-28): residual history faces.

CLI health history, ReAct action history, reflection score/
journal history, shell command history and the authorization-
path token count judge through src/common/history_value.
"""
import math

import pytest

SECRET = "sk-" + "A" * 40
SPLIT = "s.k-" + "A" * 40
PUA = "\ue000"
BIDI = "\u202e"


def test_cli_health_history_entry_judged():
    from src.cli.health_commands import CliHealthStatus, HealthHistoryEntry
    ok = HealthHistoryEntry(
        timestamp="2026-01-01T00:00:00",
        overall_status=CliHealthStatus.HEALTHY,
        components={"db": "healthy", "café": "unknown",
                    "中文组件": "degraded"})
    assert ok.components["café"] == "unknown"
    for kwargs in [
        dict(timestamp=SECRET, components={"db": "healthy"}),
        dict(timestamp="2999-01-01T00:00:00",
             components={"db": "healthy"}),
        dict(timestamp="not-a-time", components={"db": "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"agent:db": "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"human/db": "healthy", "null": "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"CON": "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"db": "healthy", "DB": "unhealthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"db": "healthy", "ｄｂ": "degraded"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"db": SECRET}),
        dict(timestamp="2026-01-01T00:00:00",
             components={SPLIT: "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={"db" + PUA: "healthy"}),
        dict(timestamp="2026-01-01T00:00:00",
             components={f"c{i}": "healthy" for i in range(5000)}),
    ]:
        with pytest.raises(ValueError):
            HealthHistoryEntry(
                overall_status=CliHealthStatus.HEALTHY, **kwargs)


def test_cli_health_get_history_tampered_clean():
    from src.cli.health_commands import (
        CliHealthStatus, HealthChecker, HealthHistoryEntry)
    checker = HealthChecker.__new__(HealthChecker)
    entry = HealthHistoryEntry(
        timestamp="2026-01-01T00:00:00",
        overall_status=CliHealthStatus.HEALTHY,
        components={"db": "healthy"})
    entry.timestamp = "2999-01-01T00:00:00"
    entry.components = {"db": SECRET}
    checker._history = [entry, "garbage", None, 42]
    assert checker.get_history(limit=5, hours=1)["entries"] == []
    checker._history = "notalist"
    assert checker.get_history(limit=5)["entries"] == []
    checker._history = [HealthHistoryEntry(
        timestamp="2026-01-01T00:00:00",
        overall_status=CliHealthStatus.HEALTHY,
        components={"db": "healthy"})]
    out = checker.get_history(limit=5)
    assert out["entries"][0]["components"] == {"db": "healthy"}


def test_react_action_history_judged():
    from src.ai.reasoning.react import (
        ReActAgent, ReActStep, ReActStepType)
    agent = ReActAgent.__new__(ReActAgent)
    agent._steps = [ReActStep(
        step_id="s1", step_type=ReActStepType.ACTION, content="c",
        action_name=SECRET,
        action_input={"api_key": SECRET, "q": SPLIT,
                      "query": "hello"},
        observation=BIDI + SECRET + PUA)]
    row = agent.action_history()[0]
    assert row["action"] is None
    assert row["observation"] is None
    assert SECRET not in str(row) and SPLIT not in str(row)
    assert row["input"]["query"] == "hello"
    agent._steps = ["garbage", None]
    assert agent.action_history() == []
    agent._steps = "notalist"
    assert agent.action_history() == []
    agent._steps = [ReActStep(
        step_id="s2", step_type=ReActStepType.ACTION, content="c",
        action_name="search", action_input={"query": "q1"},
        observation="result_q1")]
    assert agent.action_history() == [{
        "action": "search", "input": {"query": "q1"},
        "observation": "result_q1"}]


def test_reflection_score_history_judged():
    from src.ai.reasoning.reflection import (
        ReflectionEngine, ReflectionEntry, ReflectionPhase,
        SelfCritique)
    engine = ReflectionEngine.__new__(ReflectionEngine)

    def entry(score):
        made = ReflectionEntry(
            entry_id="e1", iteration=1,
            phase=ReflectionPhase.OBSERVATION, content="c",
            critique=SelfCritique(
                overall_score=0.5, scores=[], summary="ok",
                strengths=[], weaknesses=[], suggestions=[]))
        made.critique.overall_score = score
        return made
    engine._journal = [entry(-0.0), entry(math.nan), entry(1e308),
                       entry(5.0), entry(-3.0), entry(True),
                       entry(0.5)]
    assert engine.score_history() == [0.0, 0.5]
    # Critique-check: journal handouts are judged copies, so
    # tampering one poisons nothing; the stored entry tampered
    # directly is skipped/refused on read.
    engine.journal[0].critique.summary = SECRET
    assert engine.journal[0].to_dict()["critique"]["summary"] == "ok"
    engine._journal[0].critique.summary = SECRET
    with pytest.raises(ValueError):
        engine._journal[0].to_dict()
    engine._journal = ["garbage", None]
    assert engine.score_history() == []
    assert engine.journal == []
    engine._journal = "notalist"
    assert engine.score_history() == []
    assert engine.journal_by_phase("observation") == []

    class EvilInt(int):
        def __eq__(self, other):
            raise RuntimeError("evil")
    engine._journal = [entry(0.5)]
    assert engine.journal_by_iteration(EvilInt(1)) == []
    assert len(engine.journal_by_iteration(1)) == 1


def test_history_token_count_bounded_never_raises():
    from src.ai.jarvis import _history_token_count
    assert _history_token_count(
        [{"content": "abcd"}, {"content": "ef"}]) == 2
    assert _history_token_count(["abcd"]) == 1
    assert _history_token_count("hello world history") == 0
    assert _history_token_count({"content": "hello"}) == 0

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("evil get")
    assert _history_token_count([EvilDict(content="x")]) == 0

    class EvilStr(str):
        def __len__(self):
            raise RuntimeError("evil len")
    assert _history_token_count([{"content": EvilStr("abcd")}]) == 1
    big = [{"content": "x" * 1000} for _ in range(200000)]
    # Bounded newest window: 10000 entries x 250 tokens.
    assert _history_token_count(big) == 2500000


def test_shell_history_secret_masked_bounded():
    from src.common.shell_cli_value import history_clean
    assert history_clean(
        [f"export KEY={SECRET}", "ls -la"]) == ["[redacted]", "ls -la"]
    assert history_clean(
        [f"curl -H 'Authorization: Bearer {SPLIT}'"]) == ["[redacted]"]

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("evil iter")
    assert history_clean(EvilList(["ls"])) == []
    assert len(history_clean(["ls"] * 500000)) == 1000
    assert history_clean(["echo café", "中文命令"]) == [
        "echo café", "中文命令"]
