# web-perimeter-owasp-2025-audit — overflow

Moved out of `SKILL.md` to stay inside the 8000-char injection budget:
the bounded cache-poisoning probe, the loopback staging fixture, crawler /
cookie / error / disclosure detail, and the remediation reference. The
Safety Contract in `SKILL.md` (authorization, isolation proof, bounded
timeouts, boolean-only secret detection) governs everything here.

## Bounded Unkeyed-Header Probe

Run only after query-key isolation is proven (clean `?__cb=${CB_A}` reaches
`HIT` within 3 bounded requests while `?__cb=${CB_B}` returns `MISS`) or on
an isolated staging host, inside a private temporary directory:

```bash
set -euo pipefail
CB_A="$(openssl rand -hex 8)"
CB_B="$(openssl rand -hex 8)"
if [[ ! "${CB_A}" =~ ^[0-9a-f]{16}$ ]] || [[ ! "${CB_B}" =~ ^[0-9a-f]{16}$ ]] || [[ "${CB_A}" == "${CB_B}" ]]; then
  echo "Fail closed: invalid cache-buster entropy" >&2
  exit 1
fi

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

TARGET_BASE="https://example.com/"
# Step 1: Prove query-key isolation (max 3 attempts for HIT on CB_A, then MISS on CB_B)
CACHE_HIT=0
for attempt in 1 2 3; do
  curl -sS --connect-timeout 3 --max-time 5 -D "${WORK_DIR}/iso_a_headers.txt" -o /dev/null "${TARGET_BASE}?__cb=${CB_A}"
  if grep -Eiq '^(cf-cache-status:\s*HIT|x-cache:\s*Hit|age:\s*[1-9])' "${WORK_DIR}/iso_a_headers.txt"; then
    CACHE_HIT=1
    break
  fi
done
curl -sS --connect-timeout 3 --max-time 5 -D "${WORK_DIR}/iso_b_headers.txt" -o /dev/null "${TARGET_BASE}?__cb=${CB_B}"
if [[ "${CACHE_HIT}" -ne 1 ]] || ! grep -Eiq '^(cf-cache-status:[[:space:]]*MISS([[:space:]]|$)|x-cache:[[:space:]]*Miss([[:space:]]|$))' "${WORK_DIR}/iso_b_headers.txt" || grep -Eiq '^(cf-cache-status:[[:space:]]*HIT|x-cache:[[:space:]]*Hit|age:[[:space:]]*[1-9])' "${WORK_DIR}/iso_b_headers.txt"; then
  echo "Aborting live probe: query-key cache isolation not proven; use isolated staging." >&2
  exit 1
fi

# Step 2: Isolated GET probe on a fresh cache-buster key
CB_PROBE="$(openssl rand -hex 8)"
[[ "${CB_PROBE}" =~ ^[0-9a-f]{16}$ && "${CB_PROBE}" != "${CB_A}" && "${CB_PROBE}" != "${CB_B}" ]] || exit 1
PROBE_URL="${TARGET_BASE}?__cb=${CB_PROBE}"

curl -sS --connect-timeout 3 --max-time 5 \
  -D "${WORK_DIR}/probe_headers.txt" -o "${WORK_DIR}/probe_body.txt" "${PROBE_URL}" \
  -H "X-Forwarded-Host: cache-probe.invalid" \
  -H "X-Forwarded-Scheme: nothttps"

# Step 3: Clean follow-up GET to the identical URL without probe headers
curl -sS --connect-timeout 3 --max-time 5 \
  -D "${WORK_DIR}/clean_headers.txt" -o "${WORK_DIR}/clean_body.txt" "${PROBE_URL}"
```

Flag **MEDIUM (Unkeyed Input Reflection)** if `cache-probe.invalid` appears
in the probe response headers (`Location`) or body on the first request
alone. Escalate to **HIGH (Confirmed Web Cache Poisoning)** only when the
clean follow-up is served from cache (`CF-Cache-Status: HIT`,
`X-Cache: Hit from cloudfront`, or `Age > 0`) **and** replays the injected
reflection or poisoned `4xx`/`5xx` status.

## Loopback Staging Fixture (Positive Replay vs. Negative Control)

Validate detection logic locally without touching external networks:

```bash
python3 - << 'EOF'
import http.server, threading, urllib.request

STORE = {}
class EdgeFixture(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        mode, _, query = self.path.partition("?")
        xfh = self.headers.get("X-Forwarded-Host", "clean.example")
        # /vulnerable caches by query only (unkeyed X-Forwarded-Host)
        # /safe includes X-Forwarded-Host in the cache key (negative control)
        key = (mode, query) if mode == "/vulnerable" else (mode, query, xfh)
        if key in STORE:
            body, hit = STORE[key], "HIT"
        else:
            body = f"<link href='https://{xfh}/app.js'>".encode()
            STORE[key], hit = body, "MISS"
        self.send_response(200)
        self.send_header("CF-Cache-Status", hit)
        self.end_headers()
        self.wfile.write(body)

srv = http.server.HTTPServer(("127.0.0.1", 0), EdgeFixture)
port = srv.server_port
threading.Thread(target=srv.serve_forever, daemon=True).start()

def check_path(path):
    url = f"http://127.0.0.1:{port}{path}?__cb=deadbeef01234567"
    req1 = urllib.request.Request(url, headers={"X-Forwarded-Host": "cache-probe.invalid"})
    urllib.request.urlopen(req1, timeout=3).read()
    resp2 = urllib.request.urlopen(url, timeout=3)
    body2 = resp2.read().decode()
    hit2 = resp2.headers.get("CF-Cache-Status")
    return hit2 == "HIT" and "cache-probe.invalid" in body2

assert check_path("/vulnerable") is True, "Expected positive replay detection on /vulnerable"
assert check_path("/safe") is False, "Expected negative control to stay clean on /safe"
srv.shutdown()
print("Staging fixture verified: positive replay detected and negative control clean.")
EOF
```

## Crawler Boundary & Session Cookie Leads (A06 / A07:2025)

1. **AI Crawler & Agentic Boundary Governance:**
   - Verify whether `robots.txt` explicitly defines rules for AI crawlers (`GPTBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `CCBot`). Record the presence of `/llms.txt` or `/.well-known/agent.json` as informational only: `llms.txt` is a community proposal for LLM-friendly content, not a usage or access policy, and neither file is enforced by crawlers.
   - Because attackers routinely spoof crawler `User-Agent` strings to bypass naive WAF rules, never trust `User-Agent` alone: verify crawlers using **Forward-Confirmed Reverse DNS (FCrDNS)** (`PTR` lookup on the client IP followed by a forward `A`/`AAAA` lookup confirming the IP matches the official domain), official published IP CIDR lists, or cryptographic HTTP message signatures (`RFC 9421` Web Bot Auth).
2. **Session Cookie Hardening (Perimeter Surface):**
   - Every `Set-Cookie` header carrying an authentication or session identifier must include `HttpOnly` and `Secure`.
   - Evaluate `SameSite` and lifetime against the application's architecture:
     - Default to `SameSite=Lax` (or `Strict`) for first-party flows; only permit `SameSite=None; Secure` when intentional cross-site embedding/federation is required. Whatever the `SameSite` value, every cookie-authenticated state-changing operation must enforce a CSRF defense (a sibling subdomain is same-site, so `Lax` does not stop its requests; SameSite is defense in depth): anti-CSRF tokens (synchronizer or signed, session-bound double-submit), or Fetch Metadata (`Sec-Fetch-Site`) checks with the mandatory `Origin`/`Referer` fallback. Flag a Fetch Metadata check that rejects only `cross-site`: sibling subdomains arrive as `same-site`, so it must accept only `same-origin` (and `none` for user-initiated navigations), and `same-site` only if every sibling subdomain is trusted. Endpoints that must accept intentional cross-site requests (embedding/federation) need a session-bound token instead, since that Fetch Metadata policy rejects them.
     - Ephemeral browser-session cookies may intentionally omit `Max-Age` and `Expires` so they clear on browser close; persistent cookies must set a bounded `Max-Age` or `Expires` appropriate to the session risk tier.

## Error Surface & Disclosure Policy Leads (A09 / A10:2025)

1. **Fail-Closed Error Handling (No Stack Trace Leaks):** request a
   non-existent route (`/api/__probe_404_<random>`) with
   `--connect-timeout 3 --max-time 5` and verify a clean, minimal JSON or
   HTML error without stack traces (`java.sql.SQLException`,
   `PrismaClientKnownRequestError`, `Traceback`, `at Object.<anonymous>`,
   `/var/task/`, `node_modules/`).
2. **Vulnerability Disclosure Policy (`/.well-known/security.txt`):** verify
   RFC 9116 compliance (`Contact:` and non-expired `Expires:` fields).

## Optional External Verification (Explicit Opt-In Only)

By default, perform all checks locally with the `curl` workflows above so
private or staging hostnames never leave the local environment. Third-party
scanning of a public domain happens only with explicit user authorization
for both the external service and the hostname disclosure; pin the exact
tool version before any execution, and never install packages as part of a
default audit.

## Remediation Reference (Next.js Headers + Path Denial Middleware)

`next.config.ts` `headers()` attaches response headers only — it does
**not** block access to sensitive paths. Pair it with `middleware.ts`
(renamed `proxy.ts`, exporting `proxy` on the Node.js runtime, from
Next.js 16; check the project's version) or upstream Nginx/CDN rules to deny
hidden repository metadata and lockfiles while preserving intentional public
discovery endpoints:

```typescript
// 1) next.config.ts — baseline perimeter response headers & source map hardening
import type { NextConfig } from "next";

// Add "; includeSubDomains" only after confirming every subdomain supports HTTPS.
// Add "; preload" only as an explicit decision per HSTS preload requirements.
const HSTS_POLICY =
  process.env.HSTS_ENABLE_PRELOAD === "true"
    ? "max-age=63072000; includeSubDomains; preload"
    : process.env.HSTS_INCLUDE_SUBDOMAINS === "true"
      ? "max-age=31536000; includeSubDomains"
      : "max-age=31536000";

const securityHeaders = [
  { key: "Strict-Transport-Security", value: HSTS_POLICY },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  { key: "Vary", value: "Accept-Encoding, Origin" },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  productionBrowserSourceMaps: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
```

```typescript
// 2) middleware.ts — deny dotfiles, git metadata, registry configs, and lockfiles while preserving public /.well-known endpoints
import { NextResponse, type NextRequest } from "next/server";

const PUBLIC_WELL_KNOWN_PATHS = new Set([
  "/.well-known/security.txt",
  "/.well-known/agent.json",
]);

const BLOCKED_PATH_PREFIXES = [
  "/.git",
  "/.npmrc",
  "/.yarnrc.yml",
  "/package.json",
  "/package-lock.json",
  "/pnpm-lock.yaml",
  "/yarn.lock",
];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  if (
    (pathname.startsWith("/.") && !PUBLIC_WELL_KNOWN_PATHS.has(pathname)) ||
    BLOCKED_PATH_PREFIXES.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`))
  ) {
    return new NextResponse(null, { status: 404 });
  }
  return NextResponse.next();
}
```
