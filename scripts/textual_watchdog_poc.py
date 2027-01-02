"""Batch 40 whole-official POC: textual + watchdog.

textual 8.2.8 (Textualize/textual, MIT verbatim wheel
licenses/LICENSE "MIT License" + "Copyright (c) 2021
Will McGugan" + "Permission is hereby granted"; py3
wheel sha256 pinned below): official package installed
hash-verified into a temp target and run whole headless
(App compose Label+Button, run_test pilot click,
reactive count + label render update). Division: shipped
定版 workbench stays sole shipped UI authority and
terminal_value stays sole terminal judgement authority
-- textual is a queue class-2 pinned preset only, not
bundled, no second TUI/UI authority, src zero import.

watchdog 7.1.1 (gorakhargosh/watchdog, Apache-2.0
verbatim wheel licenses/LICENSE "Apache License
Version 2.0, January 2004" + licenses/COPYING
"Copyright 2018-2026 Mickael Schoentgen & contributors"
+ "Licensed under the Apache License, Version 2.0";
manylinux2014 x86_64 wheel sha256 pinned below):
official package installed hash-verified and run whole
(PollingObserver schedule/start, created + modified
events on a temp file, stop/join clean). Division:
shipped watch_value stays sole watchdog/monitor shape
judgement authority and the preview adaptive-poll
watchdog stays sole shipped idle-watch authority --
watchdog is a queue class-2 pinned preset only, not
bundled, no filesystem watching of shipped paths,
src zero import.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

WHEELS = {
    "textual": (
        "8.2.8",
        "textual-8.2.8-py3-none-any.whl",
        "267375fd402dc8d981457212efa71f0e3365fd17bba144ba"
        "9bb3ed7563cb374a",
        ("MIT License", "Copyright (c) 2021 Will McGugan",
         "Permission is hereby granted"),
    ),
    "watchdog": (
        "7.1.1",
        "watchdog-7.1.1-py3-none-manylinux2014_x86_64.whl",
        "3bc20dfaf25567fff733f9108f74fda0a32925975ed9bc07"
        "118f153730ae5f6f",
        ("Apache License", "Version 2.0, January 2004"),
    ),
}

FIXTURE = r"""
import asyncio
import os
import tempfile
import time

from textual.app import App, ComposeResult
from textual.widgets import Button, Label


class Counter(App):
    count = 0

    def compose(self) -> ComposeResult:
        yield Label("count=0", id="lbl")
        yield Button("inc", id="inc")

    def on_button_pressed(self, event) -> None:
        self.count += 1
        self.query_one("#lbl", Label).update(
            f"count={self.count}")


async def run():
    app = Counter()
    async with app.run_test() as pilot:
        await pilot.click("#inc")
        await pilot.pause()
        assert app.count == 1, app.count
        rendered = str(
            app.query_one("#lbl", Label).render())
        assert "count=1" in rendered, rendered


asyncio.run(run())
print("TEXTUAL_POC version=8.2.8 app=counter "
      "click=inc count=1 label=count=1")

from watchdog.events import FileSystemEventHandler
from watchdog.observers.polling import PollingObserver

events = []


class Handler(FileSystemEventHandler):
    def on_created(self, event):
        events.append(
            ("created", os.path.basename(event.src_path)))

    def on_modified(self, event):
        events.append(
            ("modified", os.path.basename(event.src_path)))


with tempfile.TemporaryDirectory() as td:
    observer = PollingObserver(timeout=0.1)
    observer.schedule(Handler(), td, recursive=False)
    observer.start()
    try:
        path = os.path.join(td, "a.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x")
        deadline = time.time() + 15
        while (time.time() < deadline
               and ("created", "a.txt") not in events):
            time.sleep(0.1)
        assert ("created", "a.txt") in events, events
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("y")
        deadline = time.time() + 15
        while (time.time() < deadline
               and ("modified", "a.txt") not in events):
            time.sleep(0.1)
        assert ("modified", "a.txt") in events, events
    finally:
        observer.stop()
        observer.join(timeout=15)
    assert not observer.is_alive()
print("WATCHDOG_POC version=7.1.1 observer=polling "
      "created=a.txt modified=a.txt stop=clean")
"""


def _fetch_wheel(tmp: Path, name: str) -> Path:
    version, filename, sha256, licence_marks = WHEELS[name]
    with urllib.request.urlopen(
            f"https://pypi.org/pypi/{name}/{version}/json",
            timeout=60) as resp:
        meta = json.load(resp)
    urls = [u for u in meta["urls"]
            if u["filename"] == filename]
    assert len(urls) == 1, urls
    assert urls[0]["digests"]["sha256"] == sha256
    wheel = tmp / filename
    urllib.request.urlretrieve(urls[0]["url"], wheel)
    h = hashlib.sha256()
    with open(wheel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == sha256, digest
    with zipfile.ZipFile(wheel) as zf:
        licence_names = [n for n in zf.namelist()
                         if n.endswith("licenses/LICENSE")]
        assert len(licence_names) == 1, licence_names
        licence = zf.read(licence_names[0]).decode("utf-8")
        if name == "watchdog":
            copying = [n for n in zf.namelist()
                       if n.endswith("licenses/COPYING")]
            assert len(copying) == 1, copying
            licence += zf.read(copying[0]).decode("utf-8")
            assert "Licensed under the Apache License" \
                in licence
    for mark in licence_marks:
        assert mark in licence, (name, mark)
    return wheel


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wheels = [_fetch_wheel(tmp, name) for name in WHEELS]
        target = tmp / "pylib"
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q",
             "--target", str(target)]
            + [str(w) for w in wheels],
            check=True, timeout=900)
        fixture = tmp / "fixture.py"
        fixture.write_text(FIXTURE, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(target))
        out = subprocess.run(
            [sys.executable, str(fixture)], env=env,
            check=True, capture_output=True, text=True,
            timeout=180).stdout
        assert "TEXTUAL_POC version=8.2.8" in out, out
        assert "WATCHDOG_POC version=7.1.1" in out, out
        print(out.strip(), flush=True)
    print("BATCH40_POC_OK textual+watchdog", flush=True)


if __name__ == "__main__":
    main()
