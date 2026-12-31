"""Lint/Security cluster9 guard: plugin fetches of caller-supplied
URLs must go through the SSRF guard.

plugins/rss and plugins/web_scraper fetched arbitrary URLs with
bare requests/feedparser (loopback/private targets reachable,
redirects unjudged) while src RSS/web-research already judged
every hop via net_guard.  The single guarded entry is
plugins.plugin_base.guarded_http_request; weather's geo lookup
must not send its API key over plain http.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FETCHERS = {"get", "head", "post", "put", "delete", "patch", "request"}


def _tree(rel):
    return ast.parse((ROOT / rel).read_text(encoding="utf-8"))


def test_plugins_no_bare_requests_fetch():
    offenders = []
    for path in sorted((ROOT / "plugins").rglob("*.py")):
        if path.name == "plugin_base.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in FETCHERS
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "requests"):
                offenders.append(
                    f"{path.relative_to(ROOT)}:{node.lineno} "
                    f"requests.{node.func.attr}")
    assert offenders == [], offenders


def test_guard_is_the_single_requests_caller_and_judges_hops():
    tree = _tree("plugins/plugin_base.py")
    funcs = [n for n in tree.body
             if isinstance(n, ast.FunctionDef)
             and n.name == "guarded_http_request"]
    assert len(funcs) == 1
    src = ast.get_source_segment(
        (ROOT / "plugins/plugin_base.py").read_text(encoding="utf-8"),
        funcs[0])
    for needle in ("assert_safe_runtime_target", "literal_ip_address",
                   "classify_address", "check_redirect",
                   "allow_redirects=False"):
        assert needle in src, needle
    for rel in ("plugins/rss/rss_plugin.py",
                "plugins/web_scraper/web_scraper_plugin.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "guarded_http_request" in text, rel
    rss = (ROOT / "plugins/rss/rss_plugin.py").read_text(encoding="utf-8")
    assert "feedparser.parse(feed_url)" not in rss
    assert "feedparser.parse(response.content)" in rss


def test_weather_api_key_never_plain_http():
    text = (ROOT / "plugins/weather/weather_plugin.py").read_text(
        encoding="utf-8")
    assert "http://api.openweathermap.org" not in text
    assert "https://api.openweathermap.org/geo/1.0/direct" in text
