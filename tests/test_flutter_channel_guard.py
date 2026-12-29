"""Flutter audit guard: platform channel + build mode judgement."""
from src.common.desktop_value import (
    build_may_ship,
    channel_may_call,
    judged_build_mode,
    judged_platform_channel,
)

ALLOWED = ["com.jarvis.app/battery", "com.jarvis.app/device"]
RELEASE = {
    "hot_reload": False,
    "debug_banner": False,
    "assertions": False,
    "obfuscate": True,
    "split_debug_info": True,
}
DEBUG = {
    "hot_reload": True,
    "debug_banner": True,
    "assertions": True,
    "obfuscate": False,
    "split_debug_info": False,
}


def test_registered_namespaced_channel_calls():
    assert judged_platform_channel(
        "com.jarvis.app/battery", "getLevel", ALLOWED) == "allow_channel_call"
    assert channel_may_call(
        "com.jarvis.app/device", "getModel", ALLOWED) is True


def test_unregistered_and_unnamespaced_refused_by_name():
    assert judged_platform_channel(
        "com.evil.app/battery", "getLevel", ALLOWED) == \
        "refuse_unregistered_channel"
    assert channel_may_call(
        "com.evil.app/battery", "getLevel", ALLOWED) is False
    for channel in ("battery", "battery/level", "/battery"):
        assert judged_platform_channel(channel, "getLevel", ALLOWED) == \
            "refuse_unnamespaced_channel"


def test_debug_and_release_builds_allowed():
    assert judged_build_mode("debug", DEBUG) == "allow_build"
    assert build_may_ship("debug", DEBUG) is True
    assert judged_build_mode("release", RELEASE) == "allow_build"
    assert build_may_ship("release", RELEASE) is True
    profile = dict(RELEASE, obfuscate=False, split_debug_info=False)
    assert judged_build_mode("profile", profile) == "allow_build"


def test_build_mode_violations_refused_by_name():
    cases = [
        ("release", dict(RELEASE, hot_reload=True),
         "refuse_hot_reload_non_debug"),
        ("profile", dict(RELEASE, hot_reload=True),
         "refuse_hot_reload_non_debug"),
        ("release", dict(RELEASE, debug_banner=True),
         "refuse_debug_banner_release"),
        ("release", dict(RELEASE, assertions=True),
         "refuse_assertions_non_debug"),
        ("profile", dict(RELEASE, assertions=True),
         "refuse_assertions_non_debug"),
        ("release", dict(RELEASE, split_debug_info=False),
         "refuse_obfuscate_without_split_debug_info"),
    ]
    for mode, features, verdict in cases:
        assert judged_build_mode(mode, features) == verdict
        assert build_may_ship(mode, features) is False


def test_unstated_build_features_never_ship():
    for key in RELEASE:
        features = {k: v for k, v in RELEASE.items() if k != key}
        assert judged_build_mode("release", features) == \
            "refuse_unstated_build_features"
        assert build_may_ship("release", features) is False


def test_garbage_reads_none_never_calls_or_ships():
    for channel, method, allowed in [
            (None, "getLevel", ALLOWED),
            ("com.jarvis.app/battery", "", ALLOWED),
            ("com.jarvis.app/battery", "get level", ALLOWED),
            ("com.jarvis.app/battery", "getLevel", None),
            ("com.jarvis.app/battery", "getLevel", []),
            ("com.jarvis.app/battery", "getLevel", ["*"]),
            ("com.jarvis.app/battery", "getLevel", [123])]:
        assert judged_platform_channel(channel, method, allowed) is None
        assert channel_may_call(channel, method, allowed) is False
    for mode, features in [
            (None, RELEASE), ("ship", RELEASE), ("release", None),
            ("release", dict(RELEASE, obfuscate=1)),
            ("release", dict(RELEASE, extra=True))]:
        assert judged_build_mode(mode, features) is None
        assert build_may_ship(mode, features) is False
