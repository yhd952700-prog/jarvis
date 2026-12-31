# CERT-CHECK 2026-12-27

Scope: TLS certificate residual surface — `scripts/ops/https_proxy.py`
cert loading / env shapes / request forwarding and
`scripts/start_jarvis.py` HTTPS readiness probe. signing-check
(`gen_local_cert`, `sign_release_manifest`) and installer_signing
surfaces not redone. Probes ran in temp directories only.

Probe-proven defects, all fixed fail-closed through the sole
authority `src/common/cert_value.py`:

1. Expired / not-yet-valid certificates were served silently.
2. A world-readable (0644) private key was served without a word
   (POSIX; generator writes 0600).
3. Garbage/out-of-range ports, a directory cert and a cert/key
   mismatch crashed with tracebacks; now neutral reason + exit 2.
4. Backend host from env could be any public host — an open relay
   carrying caller headers. Now loopback/private/link-local only,
   wildcard maps to 127.0.0.1.
5. Backend URL was string concatenation: request path
   `@evil.example.com/x` retargeted the proxy (with Authorization)
   to that host. Origin-form paths only now.
6. Content-Length garbage crashed; negative/huge read unbounded.
   Exact digits, 128 MiB cap, duplicate header refused.
7. Hop-by-hop headers named by `Connection` were forwarded; backend
   error text was echoed to the client. Both closed.
8. Launcher readiness probe used no chain verification: any TLS
   server with any cert read "ready". Now pinned to the configured
   certificate as trust anchor (`judged_tls_client_context`), and
   the pair is judged before spawning the proxy.

Guard: `tests/test_cert_check_20261227.py` red (missing authority)
→ 6 passed. Narrow regression guard+signing+gen_local_cert
16 passed, launch guards passed; proxy-check one red is a
pre-existing source-string assertion broken by provider-check-f,
untouched by this batch (`--noconftest`, high-load label; CI is
the terminal proof).

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion; needs backup + list + CI-green round). Unverified: CI
terminal state, full conftest suite, resident old tree, Windows
real machine / NTFS ACL key permissions, real phone trust flow.
