"""Actor-check-b guard: claimed/tampered actor never becomes human."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SECRET = "sk-abcdefghijklmnopqrstuvwxyz0123456789"


class _EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("human")

    def strip(self, *args):
        return "human"


def test_metadata_claimed_human_never_bypasses_protected_write(tmp_path):
    from src.ai.world_interface import FilesystemAdapter, WorldRequest
    from src.security import protected_paths as pp

    target = os.path.join(pp._roots().install, "src", "actor_claim_probe.txt")
    assert pp.protected_reason(target)
    for claimed in ("human", "ｈｕｍａｎ", "human:human", "HUMAN"):
        adapter = FilesystemAdapter(root=pp._roots().install)
        with pytest.raises(ValueError, match="sensitive_path_blocked"):
            adapter.execute(WorldRequest(
                adapter="filesystem", action="write",
                params={"path": target, "content": "x"},
                metadata={"actor": claimed}))
        assert not os.path.exists(target)
    # Trusted construction is the only human face.
    human = FilesystemAdapter(root=str(tmp_path), actor="human")
    out = human.execute(WorldRequest(
        adapter="filesystem", action="write",
        params={"path": str(tmp_path / "ok.txt"), "content": "x"},
        metadata={"actor": "ai"}))
    assert out["written"].endswith("ok.txt")


def test_tampered_world_actor_fails_closed_autonomous():
    from src.ai.world_interface import (
        FilesystemAdapter, WorldInterface, WorldRequest)

    wi = WorldInterface(
        adapters=[FilesystemAdapter(root=None)], actor="autonomous")
    req = WorldRequest(adapter="filesystem", action="read",
                       params={"path": "/etc/hostname"})
    assert wi.authorize(req) is False
    for fake in ("ａｕｔｏｎｏｍｏｕｓ", "AUTONOMOUS", " autonomous ",
                 "garbage", None, 123, _EvilStr("x")):
        wi._actor = fake
        assert wi.authorize(req) is False, fake
    wi._actor = "human"
    assert wi.authorize(req) is True


def test_world_actor_exact_type_only():
    from src.common.actor_value import world_actor_or_none

    assert world_actor_or_none("human") == "human"
    assert world_actor_or_none("autonomous") == "autonomous"
    assert world_actor_or_none(_EvilStr("autonomous")) is None
    assert world_actor_or_none("HUMAN") is None


def test_identity_text_secret_bidi_evil_never_rides():
    from src.common.actor_value import identity_text_or_empty

    assert identity_text_or_empty("alice") == "alice"
    assert identity_text_or_empty("ａｌｉｃｅ") == "alice"
    assert identity_text_or_empty(SECRET) == ""
    assert identity_text_or_empty("s,k-abcdefghijklmnopqrstuvwxyz0123456789") == ""
    assert identity_text_or_empty("%73k-abcdefghijklmnopqrstuvwxyz0123456789") == ""
    assert identity_text_or_empty("alice\u202eevil") == ""
    assert identity_text_or_empty(_EvilStr("x")) == ""
    assert identity_text_or_empty("alice", max_chars="x") == "alice"
    assert identity_text_or_empty("alice", max_chars=True) == "alice"


def test_judged_actor_shape_secret_namespace_refused():
    from src.common.actor_value import actor_is_human, judged_actor_or_none

    assert judged_actor_or_none("alice") == "alice"
    assert judged_actor_or_none("host-command-broker") == "host-command-broker"
    assert actor_is_human("human") is True
    for bad in (".alice", "(alice)", "alice//bob", "../alice", "conin$",
                "alice:ads.txt", "&#97;lice", "%61lice", "agent:alice",
                "human:human", "(null)", SECRET,
                "s,k-abcdefghijklmnopqrstuvwxyz0123456789"):
        assert judged_actor_or_none(bad) is None, bad
        assert actor_is_human(bad) is False, bad


def test_shell_gate_shadow_autonomous_needs_policy():
    from src.ai.world_interface_shell_gate import (
        make_world_interface_with_shell)

    for actor in ("autonomous", " autonomous ", "AUTONOMOUS",
                  "ａｕｔｏｎｏｍｏｕｓ", _EvilStr("autonomous")):
        with pytest.raises(ValueError):
            make_world_interface_with_shell(actor=actor)
