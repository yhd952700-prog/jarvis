"""apple-check guards: AppleScript mutation/outbound verbs + shape."""
from src.computer.terminal.detection.applescript import (
    OSASCRIPT_OPAQUE_DESCRIPTION,
    OSASCRIPT_RISKY_DESCRIPTION,
    classify_osascript,
)
from src.integrations.chat_adapters import list_chat_platforms, send


def _osa(program):
    return classify_osascript(f"osascript -e '{program}'")


def test_read_only_still_unflagged():
    assert _osa("get name of first application process whose frontmost is true") == set()
    assert _osa("get the name of every disk") == set()
    assert _osa('activate application "Finder"') == set()
    assert _osa('display notification "done"') == set()


def test_file_mutation_verbs_flagged():
    for program in (
        'tell application "Finder" to duplicate file "a" to folder "b"',
        'tell application "Finder" to make new folder at desktop',
        'tell application "Finder" to set name of file "a" to "b"',
        'tell application "Finder" to copy file "a" to folder "b"',
        'tell application "Finder" to create new document',
        'tell application "Finder" to rename file "a" to "b"',
        "replace text of document 1 with \"x\"",
        "insert text \"x\" at end of document 1",
        "remove paragraph 1 of document 1",
        "clear contents of document 1",
        "paste",
        "cut",
    ):
        assert OSASCRIPT_RISKY_DESCRIPTION in _osa(program), program


def test_outbound_and_system_verbs_flagged():
    for program in (
        'tell application "Mail" to send outgoing message',
        'tell application "Messages" to send "hi" to buddy "x"',
        "reply to message 1",
        "forward message 1",
        "print document 1",
        'export document 1 to file "x"',
        'upload file "a"',
        'download file "a"',
        'install package "a"',
        'uninstall application "a"',
        'mount volume "smb://x/y"',
        'unmount disk "x"',
        'tell application "System Events" to sleep',
        'set the clipboard to "x"',
        'open location "https://example.com"',
        'launch application "Finder"',
    ):
        assert OSASCRIPT_RISKY_DESCRIPTION in _osa(program), program


def test_garbage_shape_fail_closed_not_crash():
    for bad in (None, 123, True, ["osascript"], {"x": 1},
                b"osascript -e 'delete file \"a\"'"):
        assert classify_osascript(bad) == {OSASCRIPT_OPAQUE_DESCRIPTION}
    assert classify_osascript("") == set()
    assert classify_osascript("echo hello") == set()


def test_imessage_bridge_stays_off_and_unconnected():
    entry = [p for p in list_chat_platforms() if p["id"] == "imessage"]
    assert len(entry) == 1
    assert entry[0]["official"] is False
    assert entry[0]["default_enabled"] is False
    assert entry[0]["connected"] is False
    assert send("imessage", "hi", "approval-1") == {
        "ok": False, "reason": "unofficial_bridge_default_off"}
