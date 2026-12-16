"""Paperclip ports for Jarvis (F line, feature/open-source-integration).

Modules: budget policy evaluation and (batch 2) canonical
account-handle validation, adapted from
paperclipai/paperclip (commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
MIT). Read-only metering behind a feature flag that defaults OFF;
hard_stop is reported, never enforced here. See THIRD_PARTY_NOTICES.md
and SBOM-paperclip.json in this package.
"""

from .account_handle import (
    ACCOUNT_HANDLE_MAX_LENGTH,
    PaperclipAccountHandleDisabled,
    account_handle_enabled,
    to_account_handle,
)
from .budget_policy import (
    BudgetEvaluation,
    BudgetIncident,
    BudgetIncidentResolutionAction,
    BudgetIncidentStatus,
    BudgetMetric,
    BudgetPolicy,
    BudgetScopeType,
    BudgetStatus,
    BudgetThresholdType,
    BudgetWindowKind,
    PaperclipBudgetDisabled,
    UnpricedUsagePolicy,
    budget_enabled,
    evaluate_budget,
    validate_incident_resolution,
    window_bounds,
)

__all__ = [
    "BudgetEvaluation",
    "BudgetIncident",
    "BudgetIncidentResolutionAction",
    "BudgetIncidentStatus",
    "BudgetMetric",
    "BudgetPolicy",
    "BudgetScopeType",
    "BudgetStatus",
    "BudgetThresholdType",
    "BudgetWindowKind",
    "PaperclipBudgetDisabled",
    "UnpricedUsagePolicy",
    "budget_enabled",
    "evaluate_budget",
    "validate_incident_resolution",
    "window_bounds",
    "ACCOUNT_HANDLE_MAX_LENGTH",
    "PaperclipAccountHandleDisabled",
    "account_handle_enabled",
    "to_account_handle",
]
