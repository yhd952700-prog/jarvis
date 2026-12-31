"""shard40 guard: vague code-run request routes, never invents code."""
from src.kernels.execution import Goal, GoalDecomposer


def _compute(text):
    tasks = GoalDecomposer().decompose(Goal(id="s40", natural_language=text))
    return [t for t in tasks if t.capability_id == "python_compute"]


def test_run_some_code_routes_honest_failure_shape():
    for text in ("run some code for me", "execute code please",
                 "execute some code for me", "run the code"):
        compute = _compute(text)
        assert len(compute) == 1, text
        assert compute[0].inputs == {"goal": text}
        assert GoalDecomposer._extract_compute(text) is None


def test_negated_or_mere_mention_does_not_route():
    for text in ("do not run some code for me", "never execute code",
                 "explain what code means"):
        assert _compute(text) == [], text
