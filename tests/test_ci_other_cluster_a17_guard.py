"""other-cluster-a17 guard: exact-scalar copies one authority.

Plain-text (4), finite-number (3), exact-str-keys (3), canonical
text (3), strict-int (3) and bare-email (2) faces each copied the
same body; any copy drifting (evil-subclass hooks, astronomical
int, NFC/space fold) made slices disagree on the same input.
Faces now alias policy_value (leaf) / distill_value authorities.
"""
import ast
import importlib
import math
from pathlib import Path

from src.common.distill_value import bare_email_text
from src.common.policy_value import (
    canonical_text, exact_str_keys, finite_number_or_none,
    plain_text_or_none, strict_int,
)

ROOT = Path(__file__).resolve().parents[1]
FACES = [
    ("json_codec", "_exact_text", plain_text_or_none),
    ("log_value", "_plain_str", plain_text_or_none),
    ("totp_value", "_plain", plain_text_or_none),
    ("version_value", "_plain_text", plain_text_or_none),
    ("series_value", "_finite", finite_number_or_none),
    ("trace_value", "_exact_number", finite_number_or_none),
    ("tracing_value", "_exact_number", finite_number_or_none),
    ("audio_value", "_exact_envelope_keys", exact_str_keys),
    ("forecast_value", "_exact_keys", exact_str_keys),
    ("series_value", "_exact_keys", exact_str_keys),
    ("mascot_value", "_canonical", canonical_text),
    ("metrics_value", "_canonical", canonical_text),
    ("restore_value", "_canonical", canonical_text),
    ("retry_value", "_true_int", strict_int),
    ("sandbox_value", "exit_code_or_none", strict_int),
    ("shell_cli_value", "_exact_int", strict_int),
    ("budget_value", "_bare_email", bare_email_text),
    ("member_value", "_bare_email", bare_email_text),
]


def test_faces_alias_single_authority_no_copies():
    for module, name, authority in FACES:
        path = ROOT / "src" / "common" / f"{module}.py"
        tree = ast.parse(path.read_text())
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef)]
        assert name not in defs, f"{module}.{name} copy is back"
        mod = importlib.import_module(f"src.common.{module}")
        assert getattr(mod, name) is authority, f"{module}.{name}"


class _EvilStr(str):
    def __hash__(self):
        raise RuntimeError("evil hash")

    def __eq__(self, other):
        raise RuntimeError("evil eq")


def test_authority_behavior_benign_and_evil():
    assert plain_text_or_none("abc") == "abc"
    assert plain_text_or_none(_EvilStr("abc")) == "abc"
    assert plain_text_or_none(3) is None
    assert finite_number_or_none(2) == 2.0
    assert finite_number_or_none(1.5) == 1.5
    assert finite_number_or_none(10 ** 400) is None
    assert finite_number_or_none(math.inf) is None
    assert finite_number_or_none(True) is None
    assert exact_str_keys({"a": 1}, frozenset({"a"})) is True
    assert exact_str_keys({"a": 1}, frozenset({"b"})) is False
    assert exact_str_keys({1: 1}, frozenset({"a"})) is False
    assert canonical_text("a\u00a0b") == "a b"
    assert canonical_text("e\u0301") == "\u00e9"
    assert strict_int(7) == 7
    assert strict_int(True) is None
    assert strict_int(7.0) is None
    assert bare_email_text("a.b@example.com") is True
    assert bare_email_text("mail a@example.com") is False
