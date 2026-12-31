from src.common.semver_compare import compare_semver, parse_semver


def test_parse_and_compare():
    out = parse_semver("1.2.3-alpha.1+build.5")
    assert out == {
        "major": 1,
        "minor": 2,
        "patch": 3,
        "prerelease": "alpha.1",
        "build": "build.5",
    }
    assert compare_semver("1.0.0-alpha", "1.0.0") == -1
    assert compare_semver("2.0.0", "1.9.9") == 1
    assert compare_semver("1.0.0+build1", "1.0.0+build2") == 0


def test_garbage_fail_closed():
    for bad in ("v1.2.3", "1.2", "01.2.3", "", "latest", None, 123, "1.2.3 "):
        assert parse_semver(bad) is None
    assert compare_semver("1.2.3", "garbage") is None
    assert compare_semver(None, "1.2.3") is None
