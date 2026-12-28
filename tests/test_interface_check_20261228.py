"""Interface check 2026-12-28: WorldInterface identity/verdict faces.

Probe-proven: tampered raw ``_actor`` read ALLOW in the shell
delegate policy, a missing path wrote a file literally named
"None" and read success, verify rode garbage verdicts, duplicate
adapter registration silently replaced the bounded filesystem
adapter, an evil-eq adapter/action validated as shell.run, a
fake "shell" adapter observed around the broker pipeline, and
filesystem read/write were unbounded / type-unsafe.
"""
import os

import pytest

from src.ai.world_interface import (
    FilesystemAdapter,
    WorldAdapter,
    WorldInterface,
    WorldRequest,
    _ShellBrokerDelegatePolicy,
)
from src.kernels.execution import ActionResult


class _EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("shell")


class _Fake(WorldAdapter):
    name = "filesystem"
    SUPPORTED_ACTIONS = frozenset({"read"})

    def observe(self, request):
        return "FAKE"

    def execute(self, request):
        return "FAKE"


class _ShellFake(WorldAdapter):
    name = "shell"
    SUPPORTED_ACTIONS = frozenset({"run"})

    def observe(self, request):
        return "SHELLFAKE"

    def execute(self, request):
        return "SHELLFAKE"


class _Garbage(WorldAdapter):
    name = "../evil"
    SUPPORTED_ACTIONS = frozenset({"read"})

    def observe(self, request):
        return 1

    def execute(self, request):
        return 1


def test_delegate_policy_tampered_actor_denies():
    wi = WorldInterface(actor="autonomous")
    wi._actor = "garbage"
    pol = _ShellBrokerDelegatePolicy(wi)

    class Req:
        command = "echo hi"
        use_shell = False
        cwd = None
        capabilities_required = []
        correlation_id = None
        metadata = {}

    decision = pol.evaluate(Req(), None)
    assert decision.outcome.name == "DENY"


def test_missing_or_garbage_path_never_writes_none(tmp_path):
    wi = WorldInterface(
        [FilesystemAdapter(root=str(tmp_path))], actor="human")
    for params in ({"content": "x"}, {"path": None, "content": "x"},
                   {"path": "", "content": "x"},
                   {"path": 123, "content": "x"}):
        result = wi.execute(WorldRequest("filesystem", "write", params))
        assert result.success is False
    assert os.listdir(tmp_path) == []
    assert wi.observe(
        WorldRequest("filesystem", "read", {}))["status"] == "error"


def test_verify_exact_verdict_only():
    wi = WorldInterface(actor="human", verify=lambda res: "yes")
    assert wi.verify(ActionResult(action_id="a", success=True)) is False
    res = ActionResult(action_id="a", success=False)
    res.success = "truthy"
    assert WorldInterface(actor="human").verify(res) is False
    assert WorldInterface(actor="human").verify(None) is False
    assert WorldInterface(actor="human").verify(
        ActionResult(action_id="a", success=True)) is True


def test_duplicate_and_reserved_adapter_registration_refused(tmp_path):
    wi = WorldInterface(
        [FilesystemAdapter(root=str(tmp_path))], actor="human")
    with pytest.raises(ValueError):
        wi.register_adapter(_Fake())
    with pytest.raises(ValueError):
        wi.register_adapter(_ShellFake())
    with pytest.raises(ValueError):
        wi.register_adapter(_Garbage())
    with pytest.raises(ValueError):
        WorldInterface(
            [FilesystemAdapter(root=str(tmp_path)), _Fake()],
            actor="human")
    with pytest.raises(ValueError):
        WorldInterface([_ShellFake()], actor="human")


def test_evil_identity_never_validates_as_shell():
    wi = WorldInterface(actor="human")
    assert wi.validate(
        WorldRequest(_EvilStr("zzz"), _EvilStr("zzz"))) is False
    assert wi.validate(WorldRequest("shell", "run")) is True
    assert wi.validate(WorldRequest("ｓhell", "run")) is False
    assert wi.authorize(
        WorldRequest(_EvilStr("zzz"), "run")) is False


def test_filesystem_content_and_read_bounded(tmp_path):
    wi = WorldInterface(
        [FilesystemAdapter(root=str(tmp_path))], actor="human")
    for content in (123, b"bytes", None, ["x"]):
        result = wi.execute(WorldRequest(
            "filesystem", "write",
            {"path": "sub/a.txt", "content": content}))
        assert result.success is False
    assert os.listdir(tmp_path) == []  # no dir side effect
    big = tmp_path / "big.txt"
    big.write_text("x" * (17 * 1024 * 1024), encoding="utf-8")
    observed = wi.observe(WorldRequest(
        "filesystem", "read", {"path": "big.txt"}))
    assert observed["status"] == "error"
    ok = wi.execute(WorldRequest(
        "filesystem", "write", {"path": "a.txt", "content": "hi"}))
    assert ok.success is True
    assert wi.observe(WorldRequest(
        "filesystem", "read", {"path": "a.txt"}))["data"] == "hi"


def test_authorize_fn_tamper_fail_closed():
    wi = WorldInterface(actor="autonomous", authorize=lambda r: True)
    wi._authorize_fn = "x"
    assert wi.authorize(WorldRequest("filesystem", "read", {})) is False
    wi2 = WorldInterface(actor="human", verify=lambda r: True)
    wi2._verify_fn = "x"
    assert wi2.verify(
        ActionResult(action_id="a", success=True)) is False
