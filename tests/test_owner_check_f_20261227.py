"""owner-check-f: evil subclass hooks / unbounded iteration judged."""
from src.common.owner_value import (
    approvers_or_none, channel_sender_or_none, owner_actor_or_empty,
    owner_subtree, owner_warnings)
from src.gateway.owner import describe_owner_origin

SECRET = "sk-SECRET123456789"


class EvilList(list):
    def __iter__(self):
        yield from [f"u{i}" for i in range(5000)]

    def __len__(self):
        return 1


class EvilStr(str):
    def strip(self, *a):
        return SECRET

    def lower(self):
        return "telegram"

    def split(self, *a):
        return [SECRET]


class EvilInt(int):
    def __str__(self):
        return SECRET


def test_approvers_evil_list_capped():
    result = approvers_or_none(EvilList(["alice"]))
    assert result is None or len(result) <= 1000
    assert result == frozenset({"alice"})


def test_subtree_warnings_evil_list_exact():
    assert owner_subtree(EvilList(["alice", "bob"])) == ("alice", "bob")
    assert owner_warnings(EvilList(["ok"])) == ["ok"]


def test_channel_evil_hooks_no_secret():
    assert channel_sender_or_none("telegram", EvilStr("12345")) == "12345"
    assert channel_sender_or_none("telegram", EvilInt(123)) == "123"
    assert channel_sender_or_none(EvilStr("telegram"), "12345") == "12345"
    assert channel_sender_or_none("whatsapp", EvilStr("+85298718421")) \
        == "whatsapp:+85298718421"


def test_actor_evil_str_no_secret():
    assert owner_actor_or_empty(EvilStr("hello world")) == "hello world"


def test_origin_property_crash_no_secret():
    class Root:
        @property
        def principal(self):
            raise RuntimeError(SECRET)

    class Mgr:
        def account_nodes(self):
            return {}

        def account_root(self):
            return Root()

        def describe_identity_namespaces(self):
            return {"account_warnings": []}

    result = describe_owner_origin(Mgr())
    assert result["origin"] == "none"
    assert SECRET not in repr(result)
