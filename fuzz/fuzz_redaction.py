#!/usr/bin/env python3
"""ClusterFuzzLite/Atheris fuzz target for the text-redaction layer.

Redaction runs over untrusted text (logs, diagnostics, tool output) and a
miss leaks credentials, so it is the first fuzz target: arbitrary bytes
must never crash it, redaction must be idempotent, and the independent
leak self-check must agree that redacted output carries no known leak
shape. The same entry point is exercised by
tests/test_scorecard_governance.py with a seed corpus, so the target is
verified even where Atheris is not installed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from src.common.redaction import leak_violations, redact_text
except ImportError:  # installed layout (package-dir = src)
    from common.redaction import leak_violations, redact_text


def test_one_input(data: bytes) -> None:
    text = data.decode("utf-8", errors="ignore")
    once = redact_text(text)
    assert redact_text(once) == once, "redaction is not idempotent"
    violations = leak_violations(once)
    assert not violations, f"leak shapes survive redaction: {violations}"


def main() -> None:
    try:
        import atheris
    except ImportError:
        # Seed-corpus smoke mode for local/CI verification without Atheris.
        for seed in (b"", b"hello", b"mail me at a@example.com",
                     b"token=sk-1234567890abcdef", b"C:\\Users\\bob\\x"):
            test_one_input(seed)
        print("fuzz_redaction seed corpus ok (atheris not installed)")
        return
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
