# ROSTER-CHECK 2026-12-27
Roster residual: gateway account filter, ai roster_payload adapter,
dual roster_payload contract, employee_store list_summaries.
Bot-check builtin/pilot not redone. Probe first; new sole
authority src/common/roster_value.py.
Defects: garbage employee rows crashed gateway filter; container
name/owner/model str()-ified repr secret riding frontend; garbage
counts crashed int() losing whole roster; employees non-dict
crashed summaries; dual unwrap crashed/echoed container errors,
envelope container repr, params bare-string crash, sidecar
outcome non-dict crash, exception secret riding; registry block
non-dict crash, container kernel repr into IPC; honesty/model
container riding.
Guards red->green 3; bot+roster 9 passed; dashboard/dual roster
11 passed 16 errors (--noconftest fixture absence, high load;
CI terminal authoritative).
Unverified: CI, full conftest, resident, Windows. Stock bad rows
skipped not rewritten (deletion Hughes approval).
