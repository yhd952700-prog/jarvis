"""OpenMausBot ports for Jarvis (F line).

Modules: one-sentence creation draft + confirmation gate
(design port), adaptive_poll and admin_scope (code-level rewrites),
from milind-soni/OpenMausBot (Apache-2.0 outside the
upstream ``enterprise/`` directory, which was never checked out or
read). No upstream code was copied or executed; see
THIRD_PARTY_NOTICES.md and SBOM-openmausbot.json in this package.
creation_draft (upstream BotCreationDraft staging core) is wired
into the workbench Bot creation draft/patch/confirm/discard
endpoints, adaptive_poll into the preview idle watchdog, and
admin_scope into tray approvals polling (all default ON; explicit
off disables, garbage never enables admin_scope).
"""

from .activity import ActivityRow, describe_tool, employee_activity
from .adaptive_poll import (
    AdaptiveScheduler,
    OpenMausBotAdaptivePollDisabled,
    adaptive_poll_enabled,
    create_adaptive_scheduler,
)
from .admin_scope import (
    OpenMausBotAdminScopeDisabled,
    admin_scope_enabled,
    lacks_admin_scope,
    REFUSAL_TTL_SECONDS,
    reset_refused_routes,
    unless_refused,
)
from .creation_draft import (
    STATUS_CONFIRMED,
    STATUS_CONFIRMING,
    STATUS_DISCARDED,
    STATUS_DRAFT,
    CreationDraft,
    DraftStateError,
    OpenMausBotCreationDraftDisabled,
    confirm_creation_draft,
    create_creation_draft,
    creation_draft_enabled,
    discard_creation_draft,
    normalize_avatar_id,
    patch_creation_draft,
)

__all__ = [
    "ActivityRow",
    "describe_tool",
    "employee_activity",
    "AdaptiveScheduler",
    "OpenMausBotAdaptivePollDisabled",
    "adaptive_poll_enabled",
    "create_adaptive_scheduler",
    "OpenMausBotAdminScopeDisabled",
    "admin_scope_enabled",
    "lacks_admin_scope",
    "REFUSAL_TTL_SECONDS",
    "reset_refused_routes",
    "unless_refused",
    "STATUS_CONFIRMED",
    "STATUS_CONFIRMING",
    "STATUS_DISCARDED",
    "STATUS_DRAFT",
    "CreationDraft",
    "DraftStateError",
    "OpenMausBotCreationDraftDisabled",
    "confirm_creation_draft",
    "create_creation_draft",
    "creation_draft_enabled",
    "discard_creation_draft",
    "normalize_avatar_id",
    "patch_creation_draft",
]
