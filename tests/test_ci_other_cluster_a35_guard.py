"""other a35: companion drift behind 4 of the 395 CI failures.

text_tools examples/namespaces added 5 hosts without egress
registration; pstack 58 landed without a skills/NOTICE.md section;
orphan9 guard walked CI's .venv site-packages; repay4 guard still
read cost_tracker.py after repay4-next18 deleted it.
"""
import ast
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_egress_example_hosts_registered_non_egress():
    text = (ROOT / "src/security/egress_registry.py").read_text(
        encoding="utf-8")
    for host in ("s3.example.com", "www.example.com",
                 "www.topografix.com", "www.opengis.net",
                 "www.garmin.com"):
        line = next(l for l in text.splitlines()
                    if l.strip().startswith(f'"{host}"'))
        assert "egress=False" in line, host
    assert text.count(": EgressEntry(") == 109


def test_notice_covers_pstack_58():
    notice = (ROOT / "skills/NOTICE.md").read_text(encoding="utf-8")
    assert "Lauren Tan" in notice
    test = (ROOT / "tests/test_poteto_pstack_skills.py").read_text(
        encoding="utf-8")
    names = []
    for var in ("PSTACK", "PRINCIPLES"):
        block = test.split(var + " = [")[1].split("]")[0]
        names += re.findall(r'"([^"]+)"', block)
    assert len(names) == 58
    for name in names:
        assert f"| {name} |" in notice, name


def test_orphan9_guard_skips_venvs():
    tree = ast.parse((ROOT / "tests/test_ci_orphan_cluster9_guard.py")
                     .read_text(encoding="utf-8"))
    skip = next(ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign)
                and n.targets[0].id == "SKIP_DIRS")
    assert {".venv", "venv", ".tox"} <= skip


def test_repay4_guard_follows_cost_tracker_deletion():
    text = (ROOT / "tests/test_repay4_next5_dead_gateway_guard.py") \
        .read_text(encoding="utf-8")
    assert 'src/cost/cost_tracker.py").read_text' not in text
    assert "src/cost/metering.py" in text
