"""Guard: SingletonMixin subclasses must not be stubbed via cls.__new__.

AIStateManager/ConfigManager/ProjectStore inherit SingletonMixin.__new__,
which returns the process singleton. A test doing ``Cls.__new__(Cls)``
expecting a fresh stub instead gets the real instance (with e.g. ``_goals``
populated) whenever an earlier test in the shard created it, and also
pollutes that instance with stub attributes. CI 52942131630:
test_paperclip_goal_claim x3 failed ``Goal g1 not found`` because the
precheck saw the singleton's ``_goals``. Stubs must use
``object.__new__(Cls)``.
"""
import re
from pathlib import Path

_SINGLETONS = ("AIStateManager", "ConfigManager", "ProjectStore")
_PAT = re.compile(r"\b(?:" + "|".join(_SINGLETONS) + r")\.__new__\s*\(")


def test_no_singleton_stub_via_cls_new():
    tests = Path(__file__).resolve().parent
    offenders = []
    for path in tests.rglob("*.py"):
        if path.name == Path(__file__).name:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if _PAT.search(text):
            offenders.append(str(path.relative_to(tests)))
    assert offenders == [], offenders


def test_object_new_bypasses_singleton():
    from src.common.singleton import SingletonMixin

    class Probe(SingletonMixin):
        pass

    real = Probe()
    real._goals = {}
    stub = object.__new__(Probe)
    assert stub is not real
    assert not hasattr(stub, "_goals")
    assert Probe.__new__(Probe) is real  # the trap being guarded
