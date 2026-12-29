"""V3-V10 closeout shard C differential tests.

1. Origin convergence: main canonical_origin/_origin_hostname/
   loopback_origin_allowed/HostGuard same-origin and auth
   local_session all parse through the yarl sole authority
   (src/common/url_parse); userinfo fake Origins, ftp same-host,
   path/query/fragment, bad ports fail closed.
2. Ecosystem dead surface: plugins/dependencies deleted (marketplace
   already deleted, skill_share sole authority), zero production
   references remain.
3. Multimodal frontend: mic reflects STT tier, wake/voiceprint
   consumed on the single adapter channel into the existing
   multimodal health surface.
"""
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
AUTHOR = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
    HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]


# ---------------------------------------------------------------- Origin
def test_canonical_origin_yarl_authority():
    from src.gateway.main import canonical_origin, _origin_hostname

    assert canonical_origin("http://127.0.0.1:8080") == "http://127.0.0.1:8080"
    assert canonical_origin("https://Example.COM") == "https://example.com:443"
    assert canonical_origin("http://localhost:5173/") == "http://localhost:5173"
    assert canonical_origin("http://[::1]:8080") == "http://[::1]:8080"
    assert _origin_hostname("http://localhost:3000") == "localhost"
    # IDN normalizes to the A-label browsers actually send.
    assert _origin_hostname("https://münchen.example") == "xn--mnchen-3ya.example"
    assert canonical_origin("https://münchen.example.") == \
        "https://xn--mnchen-3ya.example:443"


def test_canonical_origin_fail_closed_negatives():
    from src.gateway.main import canonical_origin, _origin_hostname

    for bad in (
        "http://127.0.0.1@evil.example",        # userinfo fake origin
        "http://user:pass@127.0.0.1:8080",      # userinfo with password
        "ftp://127.0.0.1:8080",                 # ftp same host
        "ws://127.0.0.1:8080",
        "http://127.0.0.1:8080/path",
        "http://127.0.0.1:8080?x=1",
        "http://127.0.0.1:8080#frag",
        "http://127.0.0.1:99999",               # bad port
        "http://127.0.0.1:abc",
        "http://127.1:8080",                    # non-canonical IP
        "http://2130706433:8080",
        "null", "", "127.0.0.1:8080", "//127.0.0.1:8080",
        "http://exa mple.com",
    ):
        assert canonical_origin(bad) == "", bad
        assert _origin_hostname(bad) == "", bad


def test_loopback_and_same_origin_port_negatives():
    from src.gateway.main import HostGuardMiddleware, loopback_origin_allowed

    assert loopback_origin_allowed("http://127.0.0.1:8080", 8080, "127.0.0.1")
    assert loopback_origin_allowed("http://localhost", 80, "::1")
    assert not loopback_origin_allowed("http://127.0.0.1:9999", 8080, "127.0.0.1")
    assert not loopback_origin_allowed("http://127.0.0.1", 8080, "127.0.0.1")
    assert not loopback_origin_allowed(
        "http://127.0.0.1@evil.example:8080", 8080, "127.0.0.1")
    assert not loopback_origin_allowed("ftp://127.0.0.1:8080", 8080, "127.0.0.1")
    assert not loopback_origin_allowed(
        "https://127.0.0.1:8080", 8080, "127.0.0.1")
    assert not loopback_origin_allowed(
        "http://127.0.0.1:8080", 8080, "192.168.1.9")

    guard = HostGuardMiddleware.__new__(HostGuardMiddleware)
    same = guard._same_origin_loopback_allowed
    assert same("http://127.0.0.1:8080", "127.0.0.1:8080", "127.0.0.1")
    assert same("http://[::1]:8080", "[::1]:8080", "::1")
    assert not same("http://127.0.0.1:9999", "127.0.0.1:8080", "127.0.0.1")
    assert not same("http://127.0.0.1", "127.0.0.1:8080", "127.0.0.1")
    assert not same("ftp://127.0.0.1:8080", "127.0.0.1:8080", "127.0.0.1")
    assert not same(
        "http://127.0.0.1@evil.example:8080", "127.0.0.1:8080", "127.0.0.1")
    assert not same("http://127.0.0.1:8080", "127.0.0.1@evil.example:8080",
                    "127.0.0.1")
    assert not same("http://127.0.0.1:8080", "127.0.0.1:abc", "127.0.0.1")


def _req(origin, host="127.0.0.1:8080", peer="127.0.0.1"):
    headers = {"host": host}
    if origin is not None:
        headers["origin"] = origin
    return SimpleNamespace(
        client=SimpleNamespace(host=peer), headers=headers)


def test_local_session_origin_yarl_fail_closed():
    from src.gateway.auth import local_session_allowed

    assert local_session_allowed(_req("http://127.0.0.1:8080"))
    assert local_session_allowed(_req(None))
    assert local_session_allowed(_req("http://localhost:8080"))
    # userinfo fake Origin: hostname is evil, loopback is the userinfo.
    assert not local_session_allowed(_req("http://127.0.0.1@evil.example:8080"))
    assert not local_session_allowed(_req("http://user@127.0.0.1:8080"))
    # ftp same host.
    assert not local_session_allowed(_req("ftp://127.0.0.1:8080"))
    # port mismatch, incl. implicit default port vs explicit Host port.
    assert not local_session_allowed(_req("http://127.0.0.1:9999"))
    assert not local_session_allowed(_req("http://127.0.0.1"))
    assert not local_session_allowed(_req("https://127.0.0.1"))
    assert not local_session_allowed(_req("http://127.0.0.1:8080/path"))
    assert not local_session_allowed(_req("http://127.1:8080"))


def test_no_handwritten_urlsplit_left_in_main_auth():
    for rel in ("src/gateway/main.py", "src/gateway/auth.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "from urllib.parse import urlsplit" not in src, rel
        assert "urlsplit(" not in src, rel
    # origin-check converged main onto origin_value; auth keeps the
    # url_parse (yarl) authority. Neither hand-writes urlsplit.
    main = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    auth = (ROOT / "src/gateway/auth.py").read_text(encoding="utf-8")
    assert "origin_value" in main
    assert "url_parse" in auth


# ------------------------------------------------------- ecosystem dead
def test_plugin_dependencies_dead_surface_deleted():
    assert not (ROOT / "src/plugins/dependencies").exists()
    assert not (ROOT / "src/plugins/marketplace").exists()
    for rel in ("scripts/verify_p08_hash_chain_sig_alg.py",
                "tests/test_backend_five14_deadcode.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "plugins.dependencies" not in src, rel
        assert "PluginDependenciesStore" not in src, rel
    # No production module imports the deleted package.
    import re as _re
    offenders = []
    for path in (ROOT / "src").rglob("*.py"):
        src = path.read_text(encoding="utf-8", errors="ignore")
        # 只查真 import（历史注释提及已删包名不算活面）
        if _re.search(r"(?m)^\s*(?:from|import)\s+[\w.]*plugins\.dependencies\b",
                      src):
            offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


# ---------------------------------------------------- multimodal front
def test_mic_reflects_stt_tier_and_wake_voiceprint_single_channel():
    # Single adapter channel: one definition, one export, one host call.
    assert AUTHOR.count('request("/v1/voice/voiceprint/status")') == 1
    assert AUTHOR.count("voiceprintStatus: voiceprintStatus") == 1
    assert AUTHOR.count("JarvisAdapter.voiceprintStatus()") == 1
    assert AUTHOR.count('request("/v1/voice/status")') == 1
    assert AUTHOR.count("JarvisAdapter.voiceStatus()") == 1
    for term in ("function wakeTierLabel()", "function voiceprintTierLabel()",
                 "function sttTier()", "voice.wake", "kws_model_present===false",
                 "唤醒模型未下载", "声纹模型未下载", "尚未注册声纹",
                 "当前未开启监听", "model_pending", "sttTier:st.tier",
                 "语音输入未接通：", "wakeLabel:", "voiceprintLabel:"):
        assert term in AUTHOR, term
    voice = (ROOT / "frontend/src/workbench/voice-island.tsx").read_text(
        encoding="utf-8")
    for term in ("SttTier", "sttTier", "sttLabel", "model_pending",
                 "unavailable", "语音输入未接通：",
                 "模型未下载，首次使用需联网下载一次",
                 "aria-disabled", "data-stt-tier", "jc-mic"):
        assert term in voice, term
    for term in ("fetch(", "dangerouslySetInnerHTML", "localStorage"):
        assert term not in voice, term
    notify = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(
        encoding="utf-8")
    for term in ("wakeLabel", "voiceprintLabel", "唤醒词：", "声纹认人："):
        assert term in notify, term
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 4 !important exact-locked,
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 107
    assert AUTHOR.count("data-act") == 0
