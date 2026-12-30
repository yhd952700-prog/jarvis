from src.common.os_distro import os_distro_info, parse_os_release


def test_current_os_info():
    info = os_distro_info()
    assert info is not None
    assert set(info) == {"id", "name", "version", "like", "codename"}
    assert all(isinstance(v, str) for v in info.values())


def test_parse_os_release_text():
    text = 'NAME="Ubuntu"\nVERSION_ID="24.04"\nID=ubuntu\nID_LIKE=debian\nVERSION_CODENAME=noble\n'
    info = parse_os_release(text)
    assert info == {"id": "ubuntu", "name": "Ubuntu", "version": "24.04",
                    "like": "debian", "codename": "noble"}


def test_fail_closed():
    assert parse_os_release(None) is None
    assert parse_os_release(123) is None
    assert parse_os_release("") is None
    assert parse_os_release("not os release at all") is None
    assert parse_os_release("x" * 200_000) is None
