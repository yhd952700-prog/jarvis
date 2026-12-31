"""other-cluster-b38 guards: os_trash env refresh, slack camel/snake
keys, atomic host path under patched os.name."""
import os
import sys
import types

import pytest

from src.common.atomic_value import host_path
from src.common.atomic_write import atomic_write_text, read_bounded_text
from src.common.os_trash import send_to_trash
from src.common.slack_value import slk_json_loads


def test_slack_camel_and_snake_keys_coexist():
    out = slk_json_loads(
        b'{"ok":true,"displayName":"a","display_name":"b"}')
    assert out["displayName"] == "a"
    assert out["display_name"] == "b"
    for bad in (b'{"a":1,"a":2}', b'{"A":1,"a":2}',
                '{"ａ":1,"a":2}'.encode("utf-8")):
        with pytest.raises(ValueError):
            slk_json_loads(bad)


def test_atomic_write_survives_patched_os_name(tmp_path, monkeypatch):
    target = tmp_path / "app.env"
    target.write_text("OTHER=old\n", encoding="utf-8")
    monkeypatch.setattr(os, "name", "nt")
    atomic_write_text(target, "OTHER=new\n")
    assert read_bounded_text(target, 1024) == "OTHER=new\n"
    assert type(host_path(str(target))) is type(target)


def test_send_to_trash_refreshes_stale_home_trash(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    seen = {}

    plat = types.ModuleType("send2trash.plat_other")
    plat.HOMETRASH = "/stale/previous-home/Trash"
    pkg = types.ModuleType("send2trash")

    def fake_send2trash(path):
        seen["hometrashes"] = plat.HOMETRASH
        os.unlink(path)

    pkg.send2trash = fake_send2trash
    pkg.plat_other = plat
    monkeypatch.setitem(sys.modules, "send2trash", pkg)
    monkeypatch.setitem(sys.modules, "send2trash.plat_other", plat)

    target = tmp_path / "报告.txt"
    target.write_text("hello", encoding="utf-8")
    assert send_to_trash(str(target)) is True
    assert seen["hometrashes"] == str(
        home / ".local" / "share" / "Trash")
