"""CLI check c guards: residual command-line entry argv shapes."""
import importlib

import pytest

MAINS = [
    "src.intel.__main__",
    "src.artifacts.cli",
    "src.upgrade.cli",
    "src.tasks.reminders_cli",
    "src.desktop.__main__",
    "src.selfupgrade.__main__",
    "src.selfmod.cli",
    "src.ai.chat",
    "src.desktop._runner",
    "src.knowledge.evaluation",
    "src.observability.death_report",
    "src.selfmod.generator",
    "src.selfupgrade.pages_check",
    "src.upgrade.orchestrator",
    "src.workers.process_supervisor",
    "src.workflow.audit_reconciliation",
]


@pytest.mark.parametrize("name", MAINS)
def test_residual_main_argv_shape_no_secret(name):
    main = importlib.import_module(name).main
    for bad in ("--help", [{"api_key": "SECRET"}], [123], [["x"]], 123):
        with pytest.raises(ValueError) as exc:
            main(bad)
        assert "SECRET" not in str(exc.value)
