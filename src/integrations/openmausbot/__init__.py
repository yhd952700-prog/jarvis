"""OpenMausBot ports for Jarvis (F line).

First module: one-sentence creation draft + confirmation gate,
design-ported from milind-soni/OpenMausBot (Apache-2.0 outside the
upstream ``enterprise/`` directory, which was never checked out or
read). No upstream code was copied or executed; see
THIRD_PARTY_NOTICES.md and SBOM-openmausbot.json in this package.
Behind a feature flag that defaults OFF; not wired into the
workbench, Registry, or Runtime.
"""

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
    reset_refused_routes,
    unless_refused,
)
from .creation_draft import (
    STATUS_CONFIRMED,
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
)

__all__ = [
    "AdaptiveScheduler",
    "OpenMausBotAdaptivePollDisabled",
    "adaptive_poll_enabled",
    "create_adaptive_scheduler",
    "OpenMausBotAdminScopeDisabled",
    "admin_scope_enabled",
    "lacks_admin_scope",
    "reset_refused_routes",
    "unless_refused",
    "STATUS_CONFIRMED",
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
]
