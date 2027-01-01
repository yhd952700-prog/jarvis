"""Face5 residue guard: self-built eval judgement pile deleted.

Zero production callers; promptfoo whole official set is the sole
deterministic assertion authority. Symbols must not return as a
judgement pile without a real wired caller + mature upstream set.
"""
import src.common.eval_value as ev


def test_judgement_symbols_deleted():
    for name in ['judged_experiment_run', 'experiments_may_compare']:
        assert not hasattr(ev, name), name
