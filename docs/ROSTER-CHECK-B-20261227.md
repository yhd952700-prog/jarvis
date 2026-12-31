# ROSTER-CHECK-B 20261227
Residual: roster_value clean faces + llm_decomposer materialize.
Defects fixed: registry test_count container secret riding; duplicate employee/agent rows; control/newline names; agent_count fake vs shown agents; id-less agent rows; stale assignment to nonexistent agent after roster change.
Guards red4 green4, regression roster+planner+bot 33 passed --noconftest, ruff F,E9 clean.
Unverified: CI terminal, full conftest, Windows, real account.
