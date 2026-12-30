"""GDPR residual guards (gdpr-check-b 20261227): exact/secret/
unbounded shapes, identity-mismatch stores, terminal mutation."""
import pytest


SECRET = "sk-" + "x" * 30


class EvilStr(str):
    def strip(self, *a, **k):
        return "alice"


class EvilEq(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__












