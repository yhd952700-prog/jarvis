# APPLE-CHECK 2026-12-26

Scope: Apple residual surfaces not covered by push-check (WebPush
Apple endpoint), keyring-check (macOS Keychain), channel-check
(chat adapters shape), phishing TS judgement (apple brand domain):
AppleScript/osascript approval classification, iMessage bridge
registration, macOS platform dirs. Probe first.

## True defects fixed
1. File/document mutation verbs unflagged: duplicate, make, copy,
   create, rename, set name, replace, insert, remove, clear, paste,
   cut, undo, redo -- `tell application "Finder" to duplicate file
   "a" to folder "b"` / `make new folder` / `set name of file`
   passed the approval gate as read-only.
2. Outbound/system verbs unflagged: send (Mail/Messages, incl.
   iMessage send via Messages app), reply, forward, print, export,
   import, upload, download, install, uninstall, synchronize,
   mount, unmount, disconnect, sleep, launch, set the clipboard,
   open location/file/folder/application/document/url.
   Word-based scan philosophy unchanged (a dialog merely asking
   prompts; missing a real send/mutation costs the operator);
   `activate` / `display notification` / `get ...` stay unflagged.
3. `classify_osascript` crashed on non-text shape (None/int/list/
   dict/bytes TypeError). Approval gate now fails closed with the
   opaque description, never crashes open.

## Verified unchanged
- iMessage: unofficial_bridge, default off, not connected, send
  refused `unofficial_bridge_default_off` even with approval id
  (Hughes installs/connects real accounts himself).
- Wrapper carriers (timeout/nice/nohup/stdbuf/setsid/command) with
  risky osascript already flagged; JXA `-l JavaScript` flagged.

Guard: tests/test_apple_check_20261226.py red 3 -> green 5;
regression terminal-check + channel-check 15 passed total
(--noconftest high load labelled, CI terminal authoritative);
ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree, real
Mac/iMessage account.
