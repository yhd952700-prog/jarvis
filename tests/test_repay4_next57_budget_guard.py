"""repay4-next57: deleted cost_tracker leaves no stale Budget guard."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def test_cost_tracker_deleted_metering_live():
    assert not (ROOT / "src/cost/cost_tracker.py").exists()
    assert (ROOT / "src/cost/metering.py").exists()
def test_no_stale_budget_assertion():
    text = (ROOT / "tests/test_dedup_check_o_guards.py").read_text()
    assert 'defs("Budget") == ["src/cost/cost_tracker.py"]' not in text
    hits = [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py")
            if re.search(r"^class Budget\b", p.read_text(errors="ignore"), re.M)]
    assert hits == []

def test_no_stale_deleted_face_assertions():
    for fn, dead in [("test_dedup_check_e_guards.py", "src/audit/store.py"),
                     ("test_dedup_check_e_guards.py", "src/identity/__init__.py"),
                     ("test_dedup_check_l_guards.py", "src/compliance/registry.py")]:
        assert f'==["{dead}"]' not in (ROOT / "tests" / fn).read_text()
        assert f'== ["{dead}"]' not in (ROOT / "tests" / fn).read_text()
    for dead in ["src/audit/store.py", "src/identity/__init__.py",
                 "src/compliance/registry.py"]:
        assert not (ROOT / dead).exists()
