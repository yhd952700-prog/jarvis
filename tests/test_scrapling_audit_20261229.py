"""Scrapling audit guard superseded by OSS face 7.

The adaptive-relocation judgement learned from Scrapling was
deleted 2026-12-31 (zero production callers); the official
Scrapling package is the relocation authority now. See
tests/test_scrapling_face7.py.
"""
import src.common.browser_value as bv


def test_relocation_judgement_not_revived():
    assert not hasattr(bv, "judged_element_relocation")
    assert not hasattr(bv, "relocated_element_may_use")
