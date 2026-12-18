"""Hard rules (S3 spec s.6/s.13): NO captcha bypass, NO platform-restriction evasion, NO approval bypass.
This module only *detects and stops*; it deliberately implements no solving/recognition/evasion."""
from __future__ import annotations
import re
from .models import BlockedError

_CAPTCHA_MARKERS = ("captcha", "recaptcha", "hcaptcha", "verify you are human",
                    "are you a robot", "challenge-platform", "/cdn-cgi/challenge")
_LOGIN_WALL_MARKERS = ("sign in to continue", "login required", "please log in to continue")
# Action kinds that always require approval (mirrors host_command 'big four' spirit for GUI):
APPROVAL_REQUIRED_KINDS = frozenset({"browser_navigate", "browser_click", "browser_type", "mouse_click"})


def check_page_state(state: dict) -> None:
    hay = " ".join(str(state.get(k, "")) for k in ("url", "title", "text")).lower()
    if any(m in hay for m in _CAPTCHA_MARKERS):
        raise BlockedError("captcha_detected", "stop and report to owner; bypass is forbidden")
    if any(m in hay for m in _LOGIN_WALL_MARKERS):
        raise BlockedError("login_wall", "stop and report to owner")


_FORBIDDEN_URL = re.compile(r"(captcha|recaptcha|challenge-platform)", re.I)


def check_url(url: str) -> None:
    if _FORBIDDEN_URL.search(url or ""):
        raise BlockedError("captcha_url", url)
