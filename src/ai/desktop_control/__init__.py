"""S3-2 real execution layer: desktop + browser GUI control (see controller.py).

S3-4 product wiring: DesktopSessionService (service.py) is the
owner-callable surface shared by the gateway router and chat tools;
DesktopCrossProcessLock (cross_process_lock.py) lands the cross-process
serial ruling on top of the in-process lock.
"""
from .controller import DesktopController
from .cross_process_lock import DesktopCrossProcessLock
from .models import (ActionResult, BlockedError, DesktopPausedError,
                     LockBusyError, VerificationFailedError)
from .fake_backend import FakeBrowserBackend, FakeDesktopBackend
from .playwright_backend import PlaywrightBrowserBackend, PlaywrightBrowserError
from .service import DesktopSessionService

__all__ = ["DesktopController", "DesktopCrossProcessLock", "DesktopSessionService",
           "ActionResult", "BlockedError", "DesktopPausedError",
           "LockBusyError", "VerificationFailedError",
           "FakeBrowserBackend", "FakeDesktopBackend",
           "PlaywrightBrowserBackend", "PlaywrightBrowserError"]
