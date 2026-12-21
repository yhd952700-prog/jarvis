"""API package for provider and runtime metrics.

Only ``src.api.routes`` (knowledge, mounted by ``src.gateway.main``)
and ``src.api.avatar_state_api`` (mounted by the gateway) are live
routers here.  The former top-level legacy scaffolds (``admin_api`` /
``agents_api`` / ``cost_api`` / ``health_api`` / ``knowledge_api`` /
``memory_api`` / ``tasks_api``) were unmounted in-memory shells with
no frontend/openapi surface and were deleted backend-five11; each
responsibility's sole authority is the corresponding ``src.gateway``
router (tasks: ``src.gateway.tasks_api`` + ``task_ledger``).
(``plugins_api`` legacy scaffold deleted backend-five6: the only
plugin surfaces are ``src.gateway.plugins`` / ``external_plugins``.)
"""
