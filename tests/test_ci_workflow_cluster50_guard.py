"""Workflow cluster50 guard: captured exit codes must not fall through to 0.

mirror-liveness captured the probe rc, failed only on rc=1, warned on
rc=2, and exited 0 for everything else. The probe documents exits
0/1/2, so a crash by signal (OOM 137, segfault 139, timeout 124) or a
future exit code read as a green scheduled run -- the exact invisible
failure this workflow exists to catch. Every other rc-capture site in
the workflows falls through to ``exit "$code"`` / ``exit 1``; the
mirror step was the only one enumerating codes and defaulting to 0.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github/workflows"


def test_mirror_probe_unexpected_rc_fails():
    text = (WF / "mirror-liveness.yml").read_text()
    assert "rc=$?" in text, "mirror probe rc capture missing"
    assert 'exit "$rc"' in text, (
        "mirror-liveness: unexpected probe rc must fall through to "
        'exit "$rc", not exit 0'
    )
    assert 'if [ "$rc" -ne 0 ]' in text, (
        "mirror-liveness: non-zero rc outside 1/2 must be an error"
    )


def test_every_rc_capture_site_has_failing_fallthrough():
    workflows = sorted(WF.glob("*.yml"))
    assert len(workflows) >= 18, "workflow census shrank"
    captures = 0
    for wf in workflows:
        text = wf.read_text()
        for var in ("code", "rc"):
            if f"{var}=$?" in text:
                captures += 1
                assert f'exit "${var}"' in text or "exit 1" in text, (
                    f"{wf.name}: captures {var}=$? with no failing "
                    "fallthrough -- unexpected codes read green"
                )
    assert captures >= 5, "rc-capture census shrank"
