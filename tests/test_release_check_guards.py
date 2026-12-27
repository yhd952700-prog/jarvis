"""release-check 20261226 guards: release record shape, fake acceptance."""
import json

import pytest

from src.upgrade.release_record import (
    PRE_RELEASE_ACCEPTANCE_12, RELEASE_EIGHT_PIECES, ReleaseRecord,
    ReleaseRecordError)

BASE = dict(
    version="2.0.1", commit="a" * 40, changes=["x"], dependencies="d",
    schema="s", api="a", compatibility="c", build_time="t",
    sha256="b" * 64, tests="t",
    acceptance_12={k: True for k in PRE_RELEASE_ACCEPTANCE_12},
    eight_pieces={k: True for k in RELEASE_EIGHT_PIECES})


def _record(**kw):
    return ReleaseRecord(**{**BASE, **kw})


def test_release_good_record_passes():
    _record().validate()
    assert _record(baseline_trusted=True).baseline_trusted is True


def test_release_fake_true_checklists_refused():
    for kw in (
            dict(acceptance_12={k: "false"
                                for k in PRE_RELEASE_ACCEPTANCE_12}),
            dict(eight_pieces={k: "false" for k in RELEASE_EIGHT_PIECES}),
            dict(acceptance_12={k: 1 for k in PRE_RELEASE_ACCEPTANCE_12}),
            dict(acceptance_12=[True] * 12),
            dict(eight_pieces="yes")):
        with pytest.raises(ReleaseRecordError):
            _record(**kw).validate()


def test_release_baseline_trusted_only_true():
    for bad in ("false", "true", 1, ["yes"], None):
        assert _record(baseline_trusted=bad).baseline_trusted is False


def test_release_bad_shape_fields_refused_not_crash():
    for kw in (dict(dependencies=None), dict(dependencies=["x"]),
               dict(schema=123), dict(tests={"ok": True}),
               dict(changes="abc"), dict(changes=[" ", ""]),
               dict(changes=[["x"]]), dict(changes=None),
               dict(commit=["a" * 40]), dict(sha256={"x": 1})):
        with pytest.raises(ReleaseRecordError):
            _record(**kw).validate()


def test_release_cli_json_fake_values_refused(tmp_path, capsys):
    from src.upgrade.cli import main
    raw = {**BASE, "baseline_trusted": "false",
           "acceptance_12": {k: "false"
                             for k in PRE_RELEASE_ACCEPTANCE_12}}
    path = tmp_path / "RECORD.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert main(["release-record", "--record", str(path)]) == 1
    raw = {**BASE, "dependencies": ["x"], "baseline_trusted": "false"}
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert main(["release-record", "--record", str(path)]) == 1
    raw = {**BASE, "baseline_trusted": True, "tag": "v2.0.1"}
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert main(["release-record", "--record", str(path),
                 "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["baseline_trusted"] is True
