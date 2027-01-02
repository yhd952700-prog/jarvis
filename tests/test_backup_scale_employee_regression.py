"""Backup scale bench regressions (2027-01-01, run 53220942846).

1. Import dropped 8 of 1000 employees: agent ids minted as
   ``<hex32>-aN`` were refused by lifecycle identity judgement
   because leet-folding the hash fabricated a labelled value
   (~0.4% of ids).  The bare hex already exempted as an
   identifier shape; the short suffix must exempt too, while
   real labelled secrets keep refusing.
2. ``GET /v1/employees`` exceeded the bench's 600s timeout at
   1000 employees: ``list_agents`` re-read the whole employee
   JSON per employee via ``store.load`` on top of
   ``list_all_employees``' ``load_many``.  It must batch.
3. Store reconstruction built a throwaway judged agent pool
   per employee and immediately overwrote it.
"""
from __future__ import annotations

import hashlib

from src.common.lifecycle_value import lifecycle_identity_or_none
from src.common.mascot_value import _labelled_bad_text
from src.common.profile_value import _bare_identifier_shape

# The exact agent ids the bench lost (employees 254/327/502/
# 535/575/580/623/906 of the deterministic seed).
LOST_AGENT_IDS = [
    "319689e85f1ea796fe018b76dceb1583-a2",
    "33961c7f2247e4720cdf7a3007db07ac-a0",
    "33961c7f2247e4720cdf7a3007db07ac-a1",
    "33961c7f2247e4720cdf7a3007db07ac-a2",
    "0126a824d7fae9f9dba071f1cb77e400-a0",
    "3b6652ab56c884a671dade65cf2a6336-a0",
    "3a2629186d8e9068882d133071b6ee70-a0",
    "3a2629186d8e9068882d133071b6ee70-a1",
    "3a2629186d8e9068882d133071b6ee70-a2",
    "ba03c7f86addafb265975ef41b10601d-a1",
    "f568b52726a21f81e846509480fd490c-a2",
    "0d9826a99a31075814862f9671828847-a0",
    "0d9826a99a31075814862f9671828847-a1",
]


def test_suffixed_hash_agent_ids_are_identities():
    for agent_id in LOST_AGENT_IDS:
        assert _bare_identifier_shape(agent_id)
        assert lifecycle_identity_or_none(agent_id) == agent_id


def test_all_bench_agent_ids_are_identities():
    for index in range(1000):
        employee_id = hashlib.sha256(
            f"scale-employee-{index}".encode()).hexdigest()[:32]
        for slot in range(3):
            agent_id = f"{employee_id}-a{slot}"
            assert _bare_identifier_shape(agent_id), agent_id


def test_labelled_secrets_still_refuse():
    for bad in (
        "magic_link-abc123xyz",
        "invite_code-abcdef",
        "pin code 1234",
        "secret abc123def456",
        "bank_account-12345678",
    ):
        assert _labelled_bad_text(bad), bad


def test_list_agents_batches_store_reads():
    import inspect

    from src.gateway.ai_management import AIStateManager

    source = inspect.getsource(AIStateManager.list_agents)
    assert "load_many()" in source
    assert "store.load(" not in source


def test_deserialize_skips_throwaway_pool():
    import inspect

    from src.ai.employee_store import EmployeeStore

    source = inspect.getsource(EmployeeStore._deserialize_employee)
    assert "_skip_agent_pool=True" in source


def test_restore_target_underscore_edge_path_keeps():
    # Ops drill flake (run 53226204497): tempfile random suffix
    # ended in "_" and the restore target was refused as an
    # edge identity.  Underscore edges are ordinary filename
    # spelling; labelled segments still refuse.
    from src.common.restore_value import judged_entry_path

    assert judged_entry_path(
        "/tmp/jarvis-drill-369_gv1_/restored") is not None
    assert judged_entry_path("a/__init__.py") is not None
    assert judged_entry_path(
        "_bank_account-12345678_.txt") is None
    assert judged_entry_path("nu11.txt") is None
