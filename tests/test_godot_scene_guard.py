"""Godot audit guard (queue 112, MIT design learned).

Godot composes everything from reusable scene subtrees wired
by typed signals; autoload singletons are global state debt,
resources are shared by reference unless duplicated, and
nodes are freed deferred (queue_free). Jarvis 3D scenes may
mount an instance only from the registered catalog, with
declared typed signals, bounded named singletons, no
mutation of shared resources, bounded node count, and
deferred disposal. Garbage reads None and never mounts.
"""
from src.common.render_value import (
    judged_scene_instance,
    scene_instance_may_mount,
)

GOOD = dict(
    scene="space-office",
    catalog=("space-office", "boot-particles"),
    signals=(("employee_state_changed", ("str", "str")),),
    singletons=("event_bus",),
    mutates_shared_resource=False,
    node_count=120,
    deferred_free=True,
)


def test_registered_scene_instance_mounts():
    assert judged_scene_instance(**GOOD) == "mount"
    assert scene_instance_may_mount(**GOOD) is True
    assert judged_scene_instance(
        **{**GOOD, "signals": (), "singletons": ()}) == "mount"


def test_unregistered_scene_and_untyped_signal_refused():
    assert judged_scene_instance(
        **{**GOOD, "scene": "random-download"}
    ) == "refuse_unregistered_scene"
    assert judged_scene_instance(
        **{**GOOD, "signals": (("ping", ()),)}
    ) == "refuse_untyped_signal"
    assert judged_scene_instance(
        **{**GOOD, "signals": (("ping", ("any",)),)}
    ) == "refuse_untyped_signal"
    assert judged_scene_instance(
        **{**GOOD, "signals": (("", ("str",)),)}
    ) == "refuse_untyped_signal"


def test_singleton_debt_and_shared_mutation_refused():
    assert judged_scene_instance(
        **{**GOOD, "singletons": ("a", "b", "c", "d")}
    ) == "refuse_singleton_debt"
    assert judged_scene_instance(
        **{**GOOD, "singletons": ("event_bus", "event_bus")}
    ) == "refuse_singleton_debt"
    assert judged_scene_instance(
        **{**GOOD, "mutates_shared_resource": True}
    ) == "refuse_shared_resource_mutation"


def test_node_bound_and_deferred_free_required():
    assert judged_scene_instance(
        **{**GOOD, "node_count": 100000}
    ) == "refuse_node_count"
    assert judged_scene_instance(
        **{**GOOD, "node_count": 0}
    ) == "refuse_node_count"
    assert judged_scene_instance(
        **{**GOOD, "deferred_free": False}
    ) == "refuse_immediate_free"


def test_garbage_reads_none_never_mounts():
    for bad in (
        {**GOOD, "scene": 112},
        {**GOOD, "catalog": "space-office"},
        {**GOOD, "signals": "ping"},
        {**GOOD, "signals": (("ping", "str"),)},
        {**GOOD, "singletons": "event_bus"},
        {**GOOD, "mutates_shared_resource": "no"},
        {**GOOD, "node_count": "120"},
        {**GOOD, "node_count": True},
        {**GOOD, "deferred_free": 1},
    ):
        assert judged_scene_instance(**bad) is None
        assert scene_instance_may_mount(**bad) is False
