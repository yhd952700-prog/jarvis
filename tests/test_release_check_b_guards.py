"""release-check-b 20261228 guards: shadow/labelled/evil/dup-key."""
import json

import pytest

from src.upgrade.release_record import (
    PRE_RELEASE_ACCEPTANCE_12, RELEASE_EIGHT_PIECES, ReleaseRecord,
    ReleaseRecordError)

BASE = dict(
    version="2.0.1", commit="a" * 40, changes=["fix login bug"],
    dependencies="python 3.12", schema="schema v5", api="api v2",
    compatibility="compat ok", build_time="2026-12-29T00:00:00Z",
    sha256="b" * 64, tests="pytest 100 passed",
    acceptance_12={k: True for k in PRE_RELEASE_ACCEPTANCE_12},
    eight_pieces={k: True for k in RELEASE_EIGHT_PIECES})


def _record(**kw):
    return ReleaseRecord(**{**BASE, **kw})


def test_release_b_good_prose_passes():
    _record(changes=["token count 5", "bank account explained",
                     "password manager notes"]).validate()


def test_release_b_shadow_checklist_conflict_refused():
    acc = {k: True for k in PRE_RELEASE_ACCEPTANCE_12}
    acc["【" + PRE_RELEASE_ACCEPTANCE_12[0] + "】"] = False
    with pytest.raises(ReleaseRecordError):
        _record(acceptance_12=acc).validate()
    acc = {k: True for k in PRE_RELEASE_ACCEPTANCE_12}
    acc[PRE_RELEASE_ACCEPTANCE_12[0].upper()] = False
    with pytest.raises(ReleaseRecordError):
        _record(acceptance_12=acc).validate()


def test_release_b_labelled_text_refused():
    for kw in (dict(changes=["my pin is 1234"]),
               dict(changes=["teacher account:alice"]),
               dict(changes=["password hunter2"]),
               dict(dependencies="my pin is 1234"),
               dict(tests="credit score 750"),
               dict(build_time="team nu11")):
        with pytest.raises(ReleaseRecordError):
            _record(**kw).validate()


def test_release_b_evil_containers_refused_not_crash():
    class EvilDict(dict):
        def get(self, *a):
            raise RuntimeError("boom")

    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError("boom")

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("boom")

    for kw in (dict(acceptance_12=EvilDict(
                    {k: True for k in PRE_RELEASE_ACCEPTANCE_12})),
               dict(dependencies=EvilStr("d")),
               dict(changes=EvilList(["x"])),
               dict(changes=[EvilStr("x")])):
        with pytest.raises(ReleaseRecordError):
            _record(**kw).validate()


def test_release_b_huge_changes_refused():
    with pytest.raises(ReleaseRecordError):
        _record(changes=["x"] * 100000).validate()
    with pytest.raises(ReleaseRecordError):
        _record(changes=["x" * 100000]).validate()


def test_release_b_cli_dup_shadow_unknown_secret_refused(tmp_path):
    from src.upgrade.cli import main
    raw = {**BASE, "tag": "v2.0.1"}
    path = tmp_path / "RECORD.json"
    false_acc = json.dumps({k: False for k in PRE_RELEASE_ACCEPTANCE_12})
    path.write_text('{"acceptance_12":' + false_acc + ","
                    + json.dumps(raw)[1:], encoding="utf-8")
    assert main(["release-record", "--record", str(path)]) == 1
    for extra in ({"bank_account": "123456789"},
                  {"note": "my pin is 1234"},
                  {"【version】": "9.9.9"}, {"Version": "9.9.9"}):
        path.write_text(json.dumps({**raw, **extra}), encoding="utf-8")
        assert main(["release-record", "--record", str(path)]) == 1
    path.write_text(json.dumps({**raw, "author": "alice"}),
                    encoding="utf-8")
    assert main(["release-record", "--record", str(path),
                 "--json"]) == 0
