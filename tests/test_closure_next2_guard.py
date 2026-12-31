"""Closure next2 guard: no empty deprecated router shells left mounted.

2026-12-29 proof36-43 migrated/deleted every deprecated route
(deprecated 22->0 in openapi), but eight empty
``APIRouter(..., deprecated=True)`` shells stayed defined and mounted
in main.py (fleet/pump builders, a2b/a3s/a3m router, accounts_router
in data_portability/account_erasure/e11_capabilities) with zero
routes each. Half-finished inventory: shells + mounts deleted, the
formal routers carrying the real routes stay.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

SHELLS = [
    ("src/ai/fleet_status.py", "build_fleet_router"),
    ("src/ai/resident_pump.py", "build_pump_router"),
    ("src/gateway/a2b.py", "router = APIRouter"),
    ("src/gateway/a3s.py", "router = APIRouter"),
    ("src/gateway/a3m.py", "router = APIRouter"),
    ("src/gateway/account_erasure.py", "router = APIRouter"),
    ("src/gateway/data_portability.py", "accounts_router = APIRouter"),
    ("src/gateway/e11_capabilities.py", "accounts_router = APIRouter"),
]

FORMAL = [
    ("src/gateway/a3m.py", '@me_router.get("/export")'),
    ("src/gateway/a3s.py", '@upgrade_records_router.get("/rollback-records")'),
    ("src/gateway/account_erasure.py", '@owner_router.post("/delete-my-data")'),
    ("src/gateway/data_portability.py", '@owner_router.post("/export/all")'),
    ("src/gateway/e11_capabilities.py", '@privacy_router.get("/third-party-notices")'),
]


def test_no_deprecated_apirouter_in_src():
    hits = []
    for path in SRC.rglob("*.py"):
        for i, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
            if re.search(r"APIRouter\([^)]*deprecated\s*=\s*True", line):
                hits.append(f"{path.relative_to(ROOT)}:{i}")
    assert not hits, f"deprecated router shells remain: {hits}"


def test_shells_and_mounts_gone_formal_kept():
    main = (SRC / "gateway/main.py").read_text()
    for rel, needle in SHELLS:
        lines = (ROOT / rel).read_text().splitlines()
        assert not any(l.startswith(needle) for l in lines), \
            f"{rel} shell remains"
    for name in ("_build_pump_router", "_build_fleet_router", "a2b_router",
                 "a3s_router", "a3m_router", "erasure_router",
                 "data_accounts_router", "e11_accounts_router"):
        assert name not in main, f"main still mounts {name}"
    for rel, needle in FORMAL:
        assert needle in (ROOT / rel).read_text(), f"{rel} formal route lost"
    for name in ("a3m_me_router", "a3s_upgrade_records_router",
                 "erasure_owner_router", "data_owner_router",
                 "e11_privacy_router"):
        assert name in main, f"main lost formal mount {name}"
