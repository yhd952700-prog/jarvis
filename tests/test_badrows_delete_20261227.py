"""删除线守卫：旧 usage/events 面缺席、owner member 在位、libs 重复库缺席。"""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
def test_old_usage_events_route_gone():
    s = (ROOT/"src/gateway/owner_data.py").read_text()
    assert '@router.get("/{principal}/usage/events")' not in s
    assert "member" in s.split("def owner_usage_events")[1][:400]
def test_libs_duplicate_gone():
    assert not (ROOT/"libs/jarvis-core").exists()
    assert "COPY --chown=app:app libs/" not in (ROOT/"Dockerfile").read_text()
def test_no_old_route_callers():
    for p in ["scripts/acceptance/account_tree_e2e.py","scripts/acceptance/usage_ledger_reconciliation.py","tests/test_backend_five16_space_negtests.py"]:
        assert "/usage/events" not in (ROOT/p).read_text() or "/v1/owner/usage/events" in (ROOT/p).read_text()
        assert "accounts/member1/usage/events" not in (ROOT/p).read_text()
        assert "accounts/root1/usage/events" not in (ROOT/p).read_text()
        assert "accounts/child_a/usage/events" not in (ROOT/p).read_text()
        assert "accounts/dave/usage/events" not in (ROOT/p).read_text()
