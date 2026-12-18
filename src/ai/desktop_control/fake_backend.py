"""Fake/null backends: in-memory virtual screen + action log, for Linux CI end-to-end tests."""
from __future__ import annotations
import hashlib
from typing import Any, Dict, List


class FakeDesktopBackend:
    def __init__(self, width=1280, height=800):
        self.width, self.height = width, height
        self.pos = (0, 0)
        self.log: List[dict] = []
        self.typed = ""
        self.keys: List[list] = []
        self.fail_move = False  # test hook: simulate verification mismatch

    def screenshot(self) -> bytes:
        # Deterministic virtual frame: encodes cursor pos + typed text so hash changes with state.
        return f"FAKEFRAME {self.width}x{self.height} pos={self.pos} typed={self.typed!r}".encode()

    def screenshot_hash(self) -> str:
        return hashlib.sha256(self.screenshot()).hexdigest()

    def mouse_position(self):
        return self.pos

    def mouse_move(self, x, y):
        self.log.append({"op": "move", "x": x, "y": y})
        if not self.fail_move:
            self.pos = (int(x), int(y))

    def mouse_click(self, x, y, button="left"):
        self.pos = (int(x), int(y))
        self.log.append({"op": "click", "x": x, "y": y, "button": button})

    def mouse_scroll(self, dx, dy):
        self.log.append({"op": "scroll", "dx": dx, "dy": dy})

    def key_press(self, keys):
        self.keys.append(list(keys))
        self.log.append({"op": "key_press", "keys": list(keys)})

    def key_text(self, text):
        self.typed += text
        self.log.append({"op": "key_text", "text": text})


class FakeBrowserBackend:
    """In-memory page model for Linux CI; shadow counterpart of the Playwright backend."""

    def __init__(self, pages=None):
        self.pages = pages or {}
        self.url = "about:blank"
        self.title = ""
        self.text = ""
        self.elements: Dict[str, Dict[str, Any]] = {}
        self.log: List[dict] = []

    def navigate(self, url):
        self.log.append({"op": "navigate", "url": url})
        p = self.pages.get(url, {})
        self.url = url
        self.title = p.get("title", "")
        self.text = p.get("text", "")
        self.elements = {k: dict(v) for k, v in p.get("elements", {}).items()}

    def click(self, selector):
        self.log.append({"op": "click", "selector": selector})
        if selector not in self.elements:
            raise LookupError(f"no element {selector}")
        self.elements[selector]["clicked"] = True

    def type_text(self, selector, text):
        self.log.append({"op": "type", "selector": selector, "text": text})
        if selector not in self.elements:
            raise LookupError(f"no element {selector}")
        self.elements[selector]["value"] = text

    def state(self):
        return {"url": self.url, "title": self.title, "text": self.text,
                "elements": {k: dict(v) for k, v in self.elements.items()}}
