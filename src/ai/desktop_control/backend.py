"""Backend protocols (platform seam). Controller depends only on these."""
from __future__ import annotations
from typing import Any, Dict, Protocol, runtime_checkable


@runtime_checkable
class DesktopBackend(Protocol):
    def screenshot(self) -> bytes:
        ...

    def mouse_position(self) -> tuple:
        ...

    def mouse_move(self, x: int, y: int) -> None:
        ...

    def mouse_click(self, x: int, y: int, button: str = "left") -> None:
        ...

    def mouse_scroll(self, dx: int, dy: int) -> None:
        ...

    def key_press(self, keys: list) -> None:
        ...

    def key_text(self, text: str) -> None:
        ...


@runtime_checkable
class BrowserBackend(Protocol):
    def navigate(self, url: str) -> None:
        ...

    def click(self, selector: str) -> None:
        ...

    def type_text(self, selector: str, text: str) -> None:
        ...

    def state(self) -> Dict[str, Any]:
        ...  # {url, title, text?, elements?}
