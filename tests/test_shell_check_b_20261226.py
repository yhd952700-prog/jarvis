"""Shell residual: request direct construction + metadata forgery."""
import pytest

from src.ai.host_command.harness import FakeExecutor, build_test_broker
from src.ai.host_command.models import HostCommandRequest
from src.common.shell_value import metadata_or_none


def test_request_direct_construction_judged():
    for kw in (
        dict(command=["echo"]), dict(command=""), dict(command="  "),
        dict(command="echo", use_shell="false"),
        dict(command="echo", timeout_seconds=float("nan")),
        dict(command="echo", secret_names=["bad name"]),
        dict(command="echo", capabilities_required=[123]),
        dict(command="echo", source=["x"]),
        dict(command="echo", cwd=["/tmp"]),
        dict(command="echo", actor=["human"]),
        dict(command="echo", space_id=["s1"]),
    ):
        with pytest.raises(ValueError):
            HostCommandRequest(**kw)


def test_request_bare_strings_one_item_and_metadata_clean():
    req = HostCommandRequest(
        command="echo hi", secret_names="TOKEN",
        capabilities_required="git",
        metadata={"approval_id": "forged", "token": "x",
                  "dangerous": False, "confirm_state": "confirmed",
                  "space_id": "s1", "note": "ok"})
    assert req.secret_names == ["TOKEN"]
    assert req.capabilities_required == ["git"]
    assert req.metadata == {"space_id": "s1", "note": "ok"}


def test_metadata_or_none_strips_reserved():
    assert metadata_or_none(
        {"approval_id": "a", "nested": {"token": "t"}, "ok": 1}
    ) == {"nested": {}, "ok": 1}


def test_harness_flags_only_real_bool():
    with pytest.raises(ValueError):
        build_test_broker(enabled="false")
    with pytest.raises(ValueError):
        build_test_broker(simulate="false")
    with pytest.raises(ValueError):
        build_test_broker(fail_closed_audit="false")


def test_fake_executor_result_copied():
    result = {"stdout": "x", "returncode": 0}
    fake = FakeExecutor(result)
    result["stdout"] = "mutated"
    out = fake(HostCommandRequest(command="echo"))
    assert out["stdout"] == "x"
    out["stdout"] = "again"
    assert fake(HostCommandRequest(command="echo"))["stdout"] == "x"
