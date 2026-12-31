"""supply-chain-audit must run on push to main, not only PR/schedule.

cargo-check is the one blocking job in this workflow (cluster29: a
compile check is not a findings baseline), added so a Dependabot major
bump breaking the Rust SDK build cannot land unseen. But the workflow
triggered only on pull_request (paths), schedule and dispatch: a direct
push to main touching sdk/rust/** -- the way batches actually land --
never ran it, and the break would surface only at the Monday schedule,
days after landing. Pin a push trigger on main whose paths mirror the
pull_request paths exactly, so the blocking job gates the landing path
it was added for and the two path lists cannot drift apart.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "supply-chain-audit.yml"


def _trigger_block(text, trigger):
    on = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    m = re.search(rf"^  {trigger}:\s*$", on, flags=re.M)
    assert m, f"supply-chain-audit has no {trigger} trigger"
    rest = on[m.end():]
    nxt = re.search(r"^  [A-Za-z_]+:", rest, flags=re.M)
    return rest[:nxt.start()] if nxt else rest


def _paths(block):
    return re.findall(r'^\s+- "([^"]+)"\s*$', block, flags=re.M)


def test_push_to_main_mirrors_pull_request_paths():
    text = WF.read_text()
    push = _trigger_block(text, "push")
    assert "branches: [main]" in push, "push trigger must pin main"
    pr_paths = _paths(_trigger_block(text, "pull_request"))
    assert pr_paths, "pull_request paths missing"
    assert _paths(push) == pr_paths, (
        "push paths must mirror pull_request paths; a path gated on PR "
        "but not on direct push to main lands unseen"
    )
    assert "sdk/rust/**" in pr_paths


def test_blocking_cargo_check_is_behind_the_push_trigger():
    text = WF.read_text()
    jobs = text.split("\njobs:\n", 1)[1]
    block = re.split(r"^  cargo-check:\s*$", jobs, flags=re.M)[1]
    block = re.split(r"^  [A-Za-z0-9_-]+:\s*$", block, flags=re.M)[0]
    assert not re.search(r"^    continue-on-error:", block, flags=re.M), (
        "cargo-check stopped being blocking; if that is deliberate, "
        "revisit whether the push trigger is still needed"
    )
