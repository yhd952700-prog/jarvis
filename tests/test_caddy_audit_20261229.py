from src.common.proxy_value import (
    https_site_may_serve, judged_https_site_exposure)

GOOD = dict(space="space-a", hostname="jarvis.example.com",
            backend_host="127.0.0.1", tls_mode="acme_public",
            owner_approved_exposure=True,
            admin_loopback_only=True,
            http_redirect_to_https=True,
            on_demand_tls=False, on_demand_allowlist=False,
            renewal_managed=True)


def test_good_site_serves():
    assert judged_https_site_exposure(**GOOD) == "serve_https_site"
    assert https_site_may_serve(**GOOD) is True


def test_wildcard_and_plaintext_refused():
    assert judged_https_site_exposure(**{**GOOD, "space": "*"}) == \
        "refuse_wildcard_space"
    assert judged_https_site_exposure(
        **{**GOOD, "hostname": "*.example.com"}) == \
        "refuse_wildcard_hostname"
    assert judged_https_site_exposure(
        **{**GOOD, "tls_mode": "plaintext"}) == \
        "refuse_plaintext_site"
    assert judged_https_site_exposure(
        **{**GOOD, "hostname": ""}) is None


def test_unapproved_exposure_and_admin_refused():
    assert judged_https_site_exposure(
        **{**GOOD, "owner_approved_exposure": False}) == \
        "refuse_exposure_not_approved"
    # Caddy's admin API can rewrite the whole config: it must
    # never ride along on a public listener.
    assert judged_https_site_exposure(
        **{**GOOD, "admin_loopback_only": False}) == \
        "refuse_admin_exposed"


def test_backend_redirect_ondemand_renewal_refused():
    assert judged_https_site_exposure(
        **{**GOOD, "backend_host": "203.0.113.9"}) == \
        "refuse_nonlocal_backend"
    assert judged_https_site_exposure(
        **{**GOOD, "http_redirect_to_https": False}) == \
        "refuse_no_https_redirect"
    assert judged_https_site_exposure(
        **{**GOOD, "on_demand_tls": True}) == \
        "refuse_on_demand_without_allowlist"
    assert judged_https_site_exposure(
        **{**GOOD, "on_demand_tls": True,
           "on_demand_allowlist": True}) == "serve_https_site"
    assert judged_https_site_exposure(
        **{**GOOD, "renewal_managed": False}) == \
        "refuse_unmanaged_renewal"


def test_garbage_never_serves():
    for bad in ({"owner_approved_exposure": 1},
                {"admin_loopback_only": "yes"},
                {"hostname": None}, {"space": 7},
                {"backend_host": ["127.0.0.1"]}):
        assert judged_https_site_exposure(**{**GOOD, **bad}) is None
        assert https_site_may_serve(**{**GOOD, **bad}) is False
