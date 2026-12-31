"""CI red root 1 guard: Semgrep blocking on idna_host has_fake_a_label.

True means "fake A-label present" = reject (fail-closed), not swallowed
success; the suppression comment must say so, logic unchanged.
"""
import pathlib

SRC = pathlib.Path(__file__).resolve().parents[1] / "src/common/idna_host.py"


def test_fake_a_label_suppression_present():
    text = SRC.read_text(encoding="utf-8")
    assert "nosemgrep: jarvis-swallow-exception-return-success" in text


def test_fake_a_label_semantics_unchanged():
    import sys
    sys.path.insert(0, str(SRC.parents[1]))
    from common.idna_host import has_fake_a_label
    assert has_fake_a_label("xn--a.example.com") is True
    assert has_fake_a_label("example.com") is False
