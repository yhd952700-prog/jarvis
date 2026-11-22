"""S3-2 real execution layer: desktop + browser GUI control (see controller.py)."""
from .controller import DesktopController
from .models import (ActionResult, BlockedError, DesktopPausedError,
                     LockBusyError, VerificationFailedError)
from .fake_backend import FakeBrowserBackend, FakeDesktopBackend

__all__ = ["DesktopController", "ActionResult", "BlockedError",
           "DesktopPausedError", "LockBusyError", "VerificationFailedError",
           "FakeBrowserBackend", "FakeDesktopBackend"]
