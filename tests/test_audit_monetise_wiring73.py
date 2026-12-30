"""Audit-monetise wiring73: distro-check (distro) entry.

distro (Apache-2.0) single exit src.common.os_distro landed
library-layer only, docstring says daily entry still owed. Paste
/etc/os-release text, get id/name/version/like/codename for support
diagnosis. Empty, unrecognisable or extra-options input fails closed
400; missing library is honest 503 upstream.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

UBUNTU = (
    'PRETTY_NAME="Ubuntu 24.04.1 LTS"\nNAME="Ubuntu"\n'
    'VERSION_ID="24.04"\nID=ubuntu\nID_LIKE=debian\n'
    'VERSION_CODENAME=noble\n'
)


def test_distro_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "distro-check" in tools
    tool = tools["distro-check"]
    assert tool["library"] == "distro"
    assert tool["licence"] == "Apache-2.0"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 90
    assert tool["frontend_entry"]["example_text"]


def test_distro_check_runs_blind_and_fails_closed():
    pytest.importorskip("distro")
    from src.common.os_distro import parse_os_release

    ok = run_tool("distro-check", TextToolRunRequest(
        text=UBUNTU, options={}))
    assert ok["result"]["id"] == "ubuntu"
    assert ok["result"]["name"] == "Ubuntu"
    assert ok["result"]["like"] == "debian"
    assert ok["result"]["codename"] == "noble"

    rng = random.Random(73)
    distros = [
        ("debian", "Debian GNU/Linux", "12", "", "bookworm"),
        ("fedora", "Fedora Linux", "41", "", ""),
        ("arch", "Arch Linux", "", "", ""),
        ("alpine", "Alpine Linux", "3.20.3", "", ""),
        ("opensuse-leap", "openSUSE Leap", "15.6", "suse opensuse", ""),
    ]
    for _ in range(50):
        did, name, ver, like, code = rng.choice(distros)
        text = f'NAME="{name}"\nID={did}\n'
        if ver:
            text += f'VERSION_ID="{ver}"\n'
        if like:
            text += f"ID_LIKE={like}\n"
        if code:
            text += f"VERSION_CODENAME={code}\n"
        got = run_tool("distro-check", TextToolRunRequest(
            text=text, options={}))["result"]
        want = parse_os_release(text)
        assert got == want
        assert got["id"] == want["id"]  # distro normalises some ids

    for bad_text, bad_options in [
        ("", {}),
        ("hello world, not os-release", {}),
        (UBUNTU, {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("distro-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
