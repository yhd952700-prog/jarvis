"""patch-check-b guards: generator output-root escape / garbage shapes /
duplicate findings / silent drops, and apply_edits mid-batch rollback."""
import json
import os

import pytest

from src.selfmod.errors import InvalidEdit, SelfModError
from src.selfmod.generator import Finding, generate, generate_all, _load_findings
from src.selfmod.models import FileEdit
from src.selfmod.patcher import apply_edits
from src.selfmod.paths import PathPolicy


def _out(ws):
    return ws / "outputs" / "self-improve" / "candidates"


def test_finding_id_cannot_escape_output_root(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    for fid in (".", "..", "...", ".hidden", "trailing."):
        with pytest.raises(SelfModError):
            generate(Finding(id=fid, title="x"), workspace=ws, out_dir=_out(ws))
    assert not (ws / "outputs" / "self-improve" / "finding.json").exists()
    assert not (ws / "outputs" / "finding.json").exists()


def test_generate_symlink_directory_refused(tmp_path):
    ws = tmp_path / "ws"
    out = _out(ws)
    out.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (out / "link1").symlink_to(outside, target_is_directory=True)
    with pytest.raises(SelfModError):
        generate(Finding(id="link1", title="x"), workspace=ws, out_dir=out)
    assert list(outside.glob("*")) == []


def test_generate_garbage_shapes_refuse_not_crash(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    for finding, kw in [
        ({"id": "a1"}, {}),
        (None, {}),
        (Finding(id="a2"), {"workspace": ["x"]}),
        (Finding(id="a3"), {"out_dir": {"x": 1}}),
    ]:
        args = {"workspace": ws, "out_dir": _out(ws)}
        args.update(kw)
        with pytest.raises(SelfModError):
            generate(finding, **args)
    # Non-serializable / surrogate raw must not crash or leave a half record.
    rec = generate(
        Finding(id="a4", title="t\ud800", raw={"x": object(), "y": "\ud800", "z": float("nan")}),
        workspace=ws, out_dir=_out(ws),
    )
    assert rec["verdict"] == "unfixable"
    saved = json.loads((_out(ws) / "a4" / "finding.json").read_text(encoding="utf-8"))
    assert saved["x"] is None and saved["z"] is None


def test_generate_all_prevalidated_no_partial_no_overwrite(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    for findings in ("abc", None, [Finding(id="ok1"), {"id": "x"}],
                     [Finding(id="dup", title="first"), Finding(id="dup", title="second")],
                     [Finding(id="..", title="escape")]):
        with pytest.raises(SelfModError):
            generate_all(findings, workspace=ws, out_dir=_out(ws))
    # Nothing from the rejected batches was written.
    assert not (_out(ws) / "ok1").exists()
    assert not (_out(ws) / "dup").exists()
    assert not (_out(ws) / "_run.json").exists()


def test_load_findings_no_silent_drop(tmp_path):
    rep = tmp_path / "rep.json"
    rep.write_text(json.dumps({"gaps": [{"id": "g1"}, "junk", {"id": "g2"}]}), encoding="utf-8")
    with pytest.raises(SelfModError):
        _load_findings(rep)
    rep.write_text("{bad json", encoding="utf-8")
    with pytest.raises(SelfModError):
        _load_findings(rep)
    with pytest.raises(SelfModError):
        _load_findings(["x"])
    with pytest.raises(SelfModError):
        _load_findings(tmp_path / "missing.json")
    rep.write_text(json.dumps({"gaps": [{"id": "g1"}, {"id": "g2"}]}), encoding="utf-8")
    assert [f.id for f in _load_findings(rep)] == ["g1", "g2"]


def test_apply_mid_batch_failure_rolls_back(tmp_path):
    (tmp_path / "a.txt").write_text("old-a", encoding="utf-8")
    (tmp_path / "blocker").write_text("file not dir", encoding="utf-8")
    pol = PathPolicy(tmp_path)
    with pytest.raises(Exception):
        apply_edits(tmp_path, [FileEdit("a.txt", "new-a"),
                               FileEdit("blocker/b.txt", "x")], pol)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "old-a"
    # New file created earlier in a failing batch is removed again.
    with pytest.raises(Exception):
        apply_edits(tmp_path, [FileEdit("fresh.txt", "done"),
                               FileEdit("blocker/b.txt", "x")], pol)
    assert not (tmp_path / "fresh.txt").exists()


def test_apply_refuses_symlink_and_nonregular_targets(tmp_path):
    (tmp_path / "real.txt").write_text("real", encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(tmp_path / "real.txt")
    pol = PathPolicy(tmp_path)
    with pytest.raises(InvalidEdit):
        apply_edits(tmp_path, [FileEdit("link.txt", "new")], pol)
    assert (tmp_path / "link.txt").is_symlink()
    if hasattr(os, "mkfifo"):
        os.mkfifo(tmp_path / "fifo")
        with pytest.raises(InvalidEdit):
            apply_edits(tmp_path, [FileEdit("fifo", "new")], pol)
        with pytest.raises(InvalidEdit):
            apply_edits(tmp_path, [FileEdit("fifo", None)], pol)
    for tree, policy in [(["x"], pol), (tmp_path, None)]:
        with pytest.raises(InvalidEdit):
            apply_edits(tree, [FileEdit("real.txt", "y")], policy)
    assert (tmp_path / "real.txt").read_text(encoding="utf-8") == "real"
