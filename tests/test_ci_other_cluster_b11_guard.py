"""other-cluster-b11 guard: bare-email judgement one authority.

backup_value kept its own looser bare-email pattern, so
``password=<v>@x.yz`` / ``bank_account=<d>@x.yz`` /
``pin=<d>@x.yz`` read as a bare email and rode backup text
past the secret/PII judgement every other face applies.
approval/audit/cost/ledger shared the strict pattern and
mascot/permission/catalog inlined it; budget/member already
alias the authority (ci-other-cluster-a17). All faces now
delegate to distill_value.bare_email_text.
"""
import importlib
from pathlib import Path

from src.common.backup_value import _clean_text, judged_backup_id
from src.common.distill_value import bare_email_text as judge

ROOT = Path(__file__).resolve().parents[1]
FACES = ["approval_value", "backup_value", "audit_value",
         "budget_value", "member_value", "cost_value",
         "ledger_value"]
INLINE = ["mascot_value", "permission_value", "catalog_value"]


def test_faces_delegate_single_authority():
    for name in FACES + INLINE:
        src = (ROOT / "src" / "common" / f"{name}.py").read_text()
        # No local copy of either email pattern survives.
        assert "[^@\\s;|<>?#,:]" not in src, name
        if name != "approval_value":
            # approval keeps prose-strip/labelled-email patterns;
            # only its bare-email judgement delegates.
            assert "[A-Za-z0-9._%+-]+@" not in src, name
        assert "distill_value import bare_email_text" in src, name
    for name in FACES:
        mod = importlib.import_module(f"src.common.{name}")
        for text in ("alice@example.com", "a@b.c",
                     "password=hunter2@x.yz", "x@y.zz"):
            assert mod._bare_email(text) is judge(text), (name, text)


def test_loose_email_secret_shapes_refused_benign_keeps():
    for bad in ("password=hunter2@x.yz", "token=abc123456@evil.example",
                "bank_account=123456789@x.yz", "pin=1234@x.yz",
                "magic_link=abcdef@x.yz", "secret=abcdef123456@x.yz"):
        assert _clean_text(bad, 4096) is None, bad
        assert judged_backup_id(bad) is None, bad
    for keep in ("alice@example.com", "a+b@sub.example.co.uk",
                 "x@y.zz"):
        assert _clean_text(keep, 4096) == keep, keep
        assert judged_backup_id(keep) == keep, keep
