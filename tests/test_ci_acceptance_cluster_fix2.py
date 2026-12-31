"""Deployed closure: artifact listing must read the attach-chips DOM.

Run 52752131533: upload landed on the container fs (PASS) but the
"listed" check failed -- on the single-user welcome empty state the
composer/chips are not visible, so inner_text(body) never contains
the chip name or the success toast. The listing surface is the
#attachChipsDesk DOM node; read its textContent (visible or not).
"""
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1]
       / "scripts" / "verify_deployed_product_closure.py").read_text(
           encoding="utf-8")


def test_browser_can_read_dom_text():
    assert "def dom_text" in SRC
    assert "textContent" in SRC


def test_artifact_listed_checks_attach_chips_dom():
    assert 'dom_text("#attachChipsDesk")' in SRC
