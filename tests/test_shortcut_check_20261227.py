"""Shortcut check 20261227 guards."""
from __future__ import annotations
from src.desktop import desktop_shortcut as ds

def _setup(tmp_path, monkeypatch):
    root=tmp_path/"app"; root.mkdir(); (root/ds.TARGET_BAT).write_text("x")
    desk=tmp_path/"desk"; desk.mkdir(); (desk/ds.SHORTCUT_FILENAME).write_text("old")
    monkeypatch.setattr(ds,"_is_windows",lambda: True)
    return root,desk

def test_garbage_paths_never_raise(tmp_path, monkeypatch):
    root,desk=_setup(tmp_path,monkeypatch)
    assert ds.target_bat({"secret":"S"}) is None
    assert ds.icon_path([1]) is None
    assert ds.shortcut_path([1]) is None
    assert ds.shortcut_path(str(desk)) == desk/ds.SHORTCUT_FILENAME
    r=ds.ensure_desktop_shortcut({"secret":"S"}, desktop=desk, runner=lambda *a: ("saved",None))
    assert r["status"]=="skipped" and "S" not in str(r)
    r=ds.ensure_desktop_shortcut(root, desktop={"secret":"S"}, runner=lambda *a: ("saved",None))
    assert r["status"]=="skipped" and "S" not in str(r)
    # desktop that is a file is not a desktop dir
    r=ds.ensure_desktop_shortcut(root, desktop=desk/ds.SHORTCUT_FILENAME, runner=lambda *a: ("saved",None))
    assert r["status"]=="skipped"

def test_runner_garbage_no_fake_success_no_echo(tmp_path, monkeypatch):
    root,desk=_setup(tmp_path,monkeypatch)
    for out in [("whatever-secret",None),(None,None),"saved",("saved",),({"secret":"S"},None),(None,{"secret":"S"}),(None,"secret-token"),("saved","secret-token")]:
        r=ds.ensure_desktop_shortcut(root, desktop=desk, runner=lambda *a,o=out:o)
        assert r["status"]=="failed", (out,r)
        assert "secret" not in str(r) and "S" not in str(r.get("reason"))
    def boom(*a): raise RuntimeError("secret-token")
    r=ds.ensure_desktop_shortcut(root, desktop=desk, runner=boom)
    assert r["status"]=="failed" and "secret" not in str(r)
    # real verdicts still work
    assert ds.ensure_desktop_shortcut(root, desktop=desk, runner=lambda *a:(" saved ",None))["status"]=="updated"
    assert ds.ensure_desktop_shortcut(root, desktop=desk, runner=lambda *a:("foreign",None))["status"]=="already_exists"

def test_no_icon_clears_stale_icon_location():
    script=ds.build_powershell_script()
    assert "IconLocation = ''" in script
    assert "Arguments = ''" in script
