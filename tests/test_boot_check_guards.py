"""Boot-check guards: autostart (开机自启) residual shapes fail-closed."""
from pathlib import Path

import pytest

from src.desktop import autostart as a


class FakeReg:
    def __init__(self, items):
        self.items = list(items)
        self.deleted = []

    def EnumValue(self, key, idx):
        if idx >= len(self.items):
            err = OSError("no more")
            err.winerror = 259
            raise err
        name, value = self.items[idx]
        return name, value, 1

    def DeleteValue(self, key, name):
        self.deleted.append(name)
        self.items = [i for i in self.items if i[0] != name]


ITEMS = [
    ("OtherApp", r'"C:\Other\app.exe"'),
    ("JarvisOld", r'"C:\Jarvis\pythonw.exe" "C:\Jarvis\scripts\jarvis_desktop.py"'),
    ("EvilSibling", r'"C:\JarvisEvil\app.exe"'),
]


def test_open_browser_garbage_never_crashes_or_fakes():
    for bad in (123, b"--open-browser", ["--open-browser"],
                {"--open-browser": 1}, None, True):
        assert a.open_browser_enabled(bad) is False
    # substring in a path / longer flag is not the legacy flag
    assert a.open_browser_enabled(r'"C:\x\--open-browser.exe" --autostart') is False
    assert a.open_browser_enabled("pythonw x.py --open-browser-evil") is False
    assert a.open_browser_enabled("pythonw x.py --open-browser=1") is False
    # real legacy flag still recognised
    assert a.open_browser_enabled('pythonw x.py --autostart --open-browser') is True


def test_build_command_garbage_root_refused_not_fallback():
    for bad in (123, True, {"token": "s3cret"}, ["x"], "", "   ", b"C:\\Jarvis"):
        with pytest.raises(RuntimeError) as exc:
            a.build_command(bad)
        assert "s3cret" not in str(exc.value)
    # real root (this repo) still builds
    assert "--autostart" in a.build_command(Path(__file__).resolve().parents[1])


def test_read_disable_garbage_value_name_never_rides():
    for bad in ({"token": "s3cret"}, ["x"], 123, "", None):
        result = a.read(bad)
        assert result["enabled"] is False
        assert "s3cret" not in repr(result)
        result = a.disable(bad)
        assert result["enabled"] is False
        assert "s3cret" not in repr(result)


def test_broad_or_relative_root_deletes_nothing():
    for root in (Path("\\"), Path("C:"), Path("C:\\"), Path("Jarvis"),
                 Path("/"), Path("."), "C:\\", "\\"):
        fr = FakeReg(ITEMS)
        assert a._delete_values_pointing_to(None, fr, root) == []
        assert fr.deleted == []


def test_root_match_is_boundary_not_sibling_prefix():
    fr = FakeReg(ITEMS)
    removed = a._delete_values_pointing_to(None, fr, Path(r"C:\Jarvis"))
    assert removed == ["JarvisOld"]
    assert fr.deleted == ["JarvisOld"]


def test_delete_garbage_rows_skipped_not_crash():
    fr = FakeReg([
        ({"token": "s3cret"}, r'"C:\Jarvis\app.exe"'),
        ("BytesVal", b"C:\\Jarvis\\x"),
        ("ListVal", [r"C:\Jarvis\x"]),
        ("Good", r'"C:\Jarvis\app.exe" --autostart'),
    ])
    removed = a._delete_values_pointing_to(None, fr, Path(r"C:\Jarvis"))
    assert removed == ["Good"]
    assert "s3cret" not in repr(removed)
