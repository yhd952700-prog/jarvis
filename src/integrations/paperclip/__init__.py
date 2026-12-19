"""Paperclip ports for Jarvis (core-fusion B, 2026-12-19).

Modules: budget policy evaluation and canonical account-handle
validation, adapted from paperclipai/paperclip
(commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77, MIT).
Both default ON (explicit env 0/false/off/no rolls back):
budget_policy is the single budget evaluator (advanced_config soft
adapter + config_consumption true alert/approval, blocks_work=False;
employee/cost/a2a-cap surfaces are adapters over the same engine) and account_handle is
wired into Model Hub account handling (advisory + insert guard,
fail-open). See THIRD_PARTY_NOTICES.md and SBOM-paperclip.json.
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
    evaluate_usd_budget,
    evaluation_view,
    usd_to_micro,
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
    "evaluate_usd_budget",
    "evaluation_view",
    "usd_to_micro",
    "validate_incident_resolution",
    "window_bounds",
    "ACCOUNT_HANDLE_MAX_LENGTH",
    "PaperclipAccountHandleDisabled",
    "account_handle_enabled",
    "to_account_handle",
]
