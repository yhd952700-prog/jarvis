"""beauty6-b65 guards: connect-model provider-card acts must not double-fire.

Provider card buttons (edit/add-model/toggle-model/remove-model/test/
discover/toggle/remove/set-global/set-fallback/ownership/oauth-refresh)
had no disabled state in the island and no in-flight check in the host,
so a double-click re-fired the mutation: duplicate models, double
delete, flip-flop toggle races, repeated default switches. Host is the
sole authority: mhOnce drops re-entry per act+target, releases on
settle. Provider delete also had no confirm, unlike model delete.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _body(src, sig, span=900):
    start = src.index(sig)
    return src[start:start + span]


def test_mh_once_helper_drops_reentry_and_releases():
    body = _body(_host(), "beauty6-b65: provider-card", 1000)
    assert "beauty6-b65" in body
    assert "上一条模型操作还在处理" in body
    assert body.index("if(mhInFlight[key])") < body.index("mhInFlight[key]=1;")
    # settle both paths release
    assert body.count("delete mhInFlight[key]") >= 3


def test_bridge_card_acts_guarded_before_adapter():
    src = _host()
    for sig, key, call in [
        ("onEditProvider(id,form){", '"edit:"+id', "JarvisAdapter.patchProvider"),
        ("onAddModel(id,modelId){", '"addmodel:"+id+":"+modelId',
         "JarvisAdapter.createModel"),
        ("onToggleModel(id,pk,enabled){", '"togglemodel:"+pk',
         "JarvisAdapter.patchModel"),
        ("onRemoveModel(id,pk){", '"removemodel:"+pk',
         "JarvisAdapter.deleteModel"),
    ]:
        body = _body(src, sig)
        assert "beauty6-b65" in body, sig
        assert body.index("mhOnce(" + key) < body.index(call), sig
    # remove-model checks busy before confirm, no double confirm
    body = _body(src, "onRemoveModel(id,pk){")
    assert body.index('mhBusy("removemodel:"+pk)') < body.index("confirm(")


def test_provider_acts_guarded_before_adapter():
    src = _host()
    for sig, key, call in [
        ("function testProvider(id){", '"test:"+id',
         "JarvisAdapter.testConnection"),
        ("function toggleProvider(id){", '"toggle:"+id',
         "JarvisAdapter.patchProvider"),
        ("function removeProvider(id){", '"remove:"+id',
         "JarvisAdapter.deleteProvider"),
        ("function mhDiscoverSaved(id){", '"discover:"+id',
         "JarvisAdapter.discoverModels"),
        ("function mhSetGlobal(id,pk){", '"mhdefault"',
         "JarvisAdapter.setGlobalDefault"),
        ("function mhSetFallback(id,pk){", '"mhdefault"',
         "JarvisAdapter.setGlobalDefault"),
    ]:
        body = _body(src, sig, 1100)
        assert "beauty6-b65" in body, sig
        assert body.index("mhOnce(" + key) < body.index(call), sig
    # provider delete asks first, like model delete
    body = _body(src, "function removeProvider(id){", 700)
    assert "删除这个供应商" in body
    assert body.index("confirm(") < body.index("JarvisAdapter.deleteProvider")


def test_ownership_and_oauth_refresh_guarded():
    src = _host()
    body = _body(src, "async function liveSetProviderOwnership(pid,spaceId){", 800)
    assert "beauty6-b65" in body
    assert body.index('mhBusy("own:"+pid)') < body.index("confirm(")
    assert body.index('mhOnce("own:"+pid') < body.index(
        "JarvisAdapter.setProviderOwnership")
    body = _body(src, "async function liveRefreshOAuth(providerId){", 500)
    assert "beauty6-b65" in body
    assert body.index('mhOnce("oauth-refresh:"+providerId') < body.index(
        "JarvisAdapter.refreshOAuth")


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
