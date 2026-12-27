"""Org check residual guards 2026-12-27: domains CLI capacity handle."""
import argparse

import pytest


class Fake:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def call(self, method, space, params):
        self.calls.append((method, space, params))
        return self.result


def test_domain_match_flag_only_true():
    from src.integrations.rakazo.organization_domains import (
        email_matches_allowed_domains)
    for bad in ("false", "true", 1, [], {"x": 1}):
        assert email_matches_allowed_domains(
            "a@x.com", ["x.com"], client=Fake({"matches": bad})) is False
    assert email_matches_allowed_domains(
        "a@x.com", ["x.com"], client=Fake({"matches": True})) is True


def test_domain_inputs_no_split_no_secret_ride():
    from src.integrations.rakazo.organization_domains import (
        email_matches_allowed_domains, normalize_allowed_domain)
    fake = Fake({"matches": True})
    assert email_matches_allowed_domains("a@x.com", "x.com", client=fake)
    assert fake.calls[0][2]["allowed_domains"] == ["x.com"]
    for email, domains in (({"secret": "SECRET"}, ["x.com"]),
                           ("a@x.com", 123), ("a@x.com", [{"s": "SECRET"}]),
                           ("a b@x.com", ["x.com"])):
        fake = Fake({"matches": True})
        assert email_matches_allowed_domains(email, domains, client=fake) is False
        assert "SECRET" not in repr(fake.calls)
    fake = Fake({"domain": "x.com"})
    assert normalize_allowed_domain({"secret": "SECRET"}, client=fake) is None
    assert fake.calls == []
    fake = Fake({"domain": "x.com"})
    assert normalize_allowed_domain(
        "x.com", {"secret": "SECRET"}, client=fake) == "x.com"
    assert "SECRET" not in repr(fake.calls)
    fake = Fake({"domain": {"secret": "SECRET"}})
    assert normalize_allowed_domain("x.com", client=fake) is None


def test_member_capacity_bounded():
    from src.cli.org_commands import Member, OrgRole
    for bad in (-1, -500, 1001, 1e18, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            Member("m1", "A", OrgRole.LEAD, capacity_pct=bad)
    assert Member("m1", "A", OrgRole.LEAD, capacity_pct=0).capacity_pct == 0
    assert Member("m1", "A", OrgRole.LEAD, capacity_pct=100).capacity_pct == 100


def test_handle_org_garbage_no_crash(capsys):
    from src.cli.org_commands import OrgManager, handle_org_command
    manager = OrgManager()
    # agent="false" must not filter to agents; missing attrs no crash
    assert handle_org_command(argparse.Namespace(
        org_command="members", team=None, role=None,
        agent="false", human=False), manager) == 0
    assert handle_org_command(
        argparse.Namespace(org_command="tree"), manager) == 0
    assert handle_org_command(argparse.Namespace(
        org_command={"secret": "SECRET"}), manager) == 1
    assert "SECRET" not in capsys.readouterr().out
    assert handle_org_command(
        argparse.Namespace(org_command="teams"), object()) == 1
    assert handle_org_command("garbage", manager) == 1


def test_add_remove_error_no_secret_repr():
    from src.cli.org_commands import OrgManager
    manager = OrgManager()
    with pytest.raises(ValueError) as exc:
        manager.add_member(name="A", role={"secret": "SECRET"})
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ValueError) as exc:
        manager.remove_member({"secret": "SECRET"})
    assert "SECRET" not in str(exc.value)
