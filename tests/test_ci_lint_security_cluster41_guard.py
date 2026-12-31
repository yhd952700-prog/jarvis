"""The public nginx face actually carries the rate limit and headers.

docker-compose.prod.yml binds the api to loopback only and states the
public entry is nginx:80 with rate limiting and security headers at
that layer. nginx.conf/jarvis.conf had neither: no limit_req anywhere,
no add_header, server_tokens left at the image default (version in
every error page and Server header), and no client header/body
timeouts, so a slowloris held connections for the 60s defaults.
Pin the layer the compose file already claims exists: one
limit_req_zone applied to the API locations (health/ready probes stay
exempt), the three security headers with the same values as
src/security/platform20.py public_surface_headers, server_tokens off,
and bounded client/proxy-connect timeouts.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONF = ROOT / "nginx.conf" / "jarvis.conf"
PLATFORM = ROOT / "src" / "security" / "platform20.py"
PROD_COMPOSE = ROOT / "docker-compose.prod.yml"

HEADERS = ("X-Content-Type-Options", "X-Frame-Options",
           "Referrer-Policy")
LIMITED = ("= /v1/chat/stream", "/")
EXEMPT = ("= /v1/health", "= /v1/ready")


def _conf():
    return CONF.read_text(encoding="utf-8")


def _locations(conf):
    """Map location matcher -> block body (no nested blocks here)."""
    blocks = {}
    for match in re.finditer(
            r"^\s*location\s+([^{]+)\{([^{}]*)\}", conf, re.M):
        blocks[match.group(1).strip()] = match.group(2)
    return blocks


def test_rate_limit_zone_defined_and_applied():
    conf = _conf()
    zones = re.findall(
        r"limit_req_zone\s+\$binary_remote_addr\s+"
        r"zone=(\w+):\d+m\s+rate=\d+r/s;", conf)
    assert len(zones) == 1, zones
    blocks = _locations(conf)
    assert len(blocks) >= 4, blocks.keys()
    for matcher in LIMITED:
        assert matcher in blocks, matcher
        assert re.search(
            r"limit_req\s+zone=%s\s+burst=\d+\s+nodelay;" % zones[0],
            blocks[matcher]), matcher
    for matcher in EXEMPT:
        assert matcher in blocks, matcher
        assert "limit_req" not in blocks[matcher], matcher


def test_security_headers_match_platform_values():
    conf = _conf()
    platform = PLATFORM.read_text(encoding="utf-8")
    for header in HEADERS:
        expected = re.search(
            r'"%s":\s*"([^"]+)"' % re.escape(header), platform)
        assert expected, header
        assert re.search(
            r"add_header\s+%s\s+%s\s+always;"
            % (re.escape(header), re.escape(expected.group(1))),
            conf), header
    # Locations must not set their own add_header: nginx drops the
    # inherited server-level headers in any location that does.
    for matcher, body in _locations(conf).items():
        assert "add_header" not in body, matcher


def test_version_hidden_and_timeouts_bounded():
    conf = _conf()
    assert re.search(r"^\s*server_tokens\s+off;", conf, re.M)
    for directive in ("client_header_timeout", "client_body_timeout",
                      "proxy_connect_timeout"):
        assert re.search(r"^\s*%s\s+\d+s;" % directive, conf, re.M), \
            directive
    # The compose claim this guard backs: nginx is the public entry
    # and mounts this exact file as its site.
    prod = PROD_COMPOSE.read_text(encoding="utf-8")
    assert ("./nginx.conf/jarvis.conf:/etc/nginx/conf.d/default.conf"
            in prod)
    assert conf.count("proxy_pass http://$jarvis_api_upstream;") == 4
