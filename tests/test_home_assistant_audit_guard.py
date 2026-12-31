"""Home Assistant audit guard (queue 125, Apache-2.0 design learned).

Home Assistant puts local control and privacy first, connects
devices through named integrations, and runs automations from
triggers/conditions/actions. Jarvis home automation may run
only with a registered integration, a device bound to the
same Space and owner, local control (cloud needs owner
approval), approval for dangerous actions (locks, alarms,
heating, garage doors), bounded trigger debounce/rate,
credentials never leaving the device, and no unapproved
remote exposure. Garbage reads None and never runs.
"""
from src.common.automation_value import (
    home_automation_may_run,
    judged_home_automation,
)

GOOD = dict(
    integration="mqtt",
    registered_integrations=("mqtt", "zigbee", "matter"),
    space="home",
    device_space="home",
    owner_bound=True,
    control_path="local",
    owner_approved_cloud=False,
    action_kind="light",
    approval_granted=False,
    debounce_seconds=5,
    max_triggers_per_hour=60,
    credentials_leave_device=False,
    remote_access_exposed=False,
    owner_approved_remote=False,
)


def test_local_registered_automation_runs():
    assert judged_home_automation(**GOOD) == "run"
    assert home_automation_may_run(**GOOD) is True
    assert judged_home_automation(**{
        **GOOD, "action_kind": "lock",
        "approval_granted": True}) == "run"
    assert judged_home_automation(**{
        **GOOD, "control_path": "cloud",
        "owner_approved_cloud": True}) == "run"


def test_registry_space_and_owner_named():
    assert judged_home_automation(**{
        **GOOD, "integration": "unknown_hub",
    }) == "refuse_unregistered_integration"
    assert judged_home_automation(**{
        **GOOD, "device_space": "office",
    }) == "refuse_cross_space_device"
    assert judged_home_automation(**{
        **GOOD, "owner_bound": False,
    }) == "refuse_device_not_owner_bound"


def test_cloud_dangerous_and_remote_need_approval():
    assert judged_home_automation(**{
        **GOOD, "control_path": "cloud",
    }) == "refuse_cloud_without_owner_approval"
    for kind in ("lock", "alarm", "heating", "garage_door"):
        assert judged_home_automation(**{
            **GOOD, "action_kind": kind,
        }) == "refuse_dangerous_action_needs_approval"
    assert judged_home_automation(**{
        **GOOD, "remote_access_exposed": True,
    }) == "refuse_remote_without_owner_approval"
    assert judged_home_automation(**{
        **GOOD, "credentials_leave_device": True,
    }) == "refuse_credentials_leave_device"


def test_trigger_bounds_and_unknown_kinds():
    assert judged_home_automation(**{
        **GOOD, "debounce_seconds": 3601,
    }) == "refuse_trigger_bounds"
    assert judged_home_automation(**{
        **GOOD, "max_triggers_per_hour": 0,
    }) == "refuse_trigger_bounds"
    assert judged_home_automation(**{
        **GOOD, "max_triggers_per_hour": 121,
    }) == "refuse_trigger_bounds"
    assert judged_home_automation(**{
        **GOOD, "action_kind": "launch",
    }) == "refuse_unknown_action_kind"
    assert judged_home_automation(**{
        **GOOD, "control_path": "satellite",
    }) == "refuse_unknown_control_path"


def test_garbage_reads_none_never_runs():
    for bad in (
        {**GOOD, "integration": None},
        {**GOOD, "registered_integrations": "mqtt"},
        {**GOOD, "registered_integrations": ("mqtt", "mqtt")},
        {**GOOD, "space": "../etc"},
        {**GOOD, "owner_bound": 1},
        {**GOOD, "approval_granted": "yes"},
        {**GOOD, "debounce_seconds": True},
        {**GOOD, "max_triggers_per_hour": 60.0},
        {**GOOD, "credentials_leave_device": 0},
    ):
        assert judged_home_automation(**bad) is None
        assert home_automation_may_run(**bad) is False
