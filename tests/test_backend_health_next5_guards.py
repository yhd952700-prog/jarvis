"""health-next5 guards: lazy sidecar warmup must not crash lifespan.

Probe 2026-12-29 (isolated 19053, lazy routes, load~12): first probe
health 200 at 31.0s; second probe died in lifespan -- identity
manager initialize -> kernels init/shutdown judgement ->
ensure_default_supervisor raised "sidecar warming up (lazy routes)"
because identity init was the first judged call and nobody had
triggered warmup earlier. Import-time judged calls may fail closed
fast (read defaults), but a state-transition verdict must never be
fabricated and must not crash boot on a warmup race: it waits
(bounded) for warmup, then takes the normal ensure path.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPUTER = (ROOT / "src/dual_engine/computer.py").read_text(
    encoding="utf-8")
JUDGE = (ROOT / "src/dual_engine/"
         "kernels_init_shutdown_judgement.py").read_text(
             encoding="utf-8")


def test_ensure_can_wait_for_warmup():
    assert "wait_for_warmup" in COMPUTER
    seg = COMPUTER.split("def ensure_default_supervisor", 1)[1]
    assert "wait_for_warmup" in seg.split("def ", 1)[0] or \
        "wait_for_warmup" in seg[:4000]


def test_kernel_transition_waits_for_warmup():
    assert "wait_for_warmup=True" in JUDGE


def test_fast_fail_closed_default_kept():
    # Default callers (import-time judged reads) still fail fast.
    assert "sidecar warming up (lazy routes)" in COMPUTER
    assert "wait_for_warmup: bool = False" in COMPUTER or \
        "wait_for_warmup=False" in COMPUTER
