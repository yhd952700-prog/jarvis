# Keycloak audit (2026-12-29, queue 95)

Object: keycloak/keycloak, 38,806 stars, 120 releases (GitHub page
crawled 2026-12-29). Licence Apache-2.0 (LICENSE.txt + README License
section verified on the repo page); direct code use permitted with
attribution. This batch learned design only, copied no code, installed
and ran nothing, touched no real account. Trade is one job Jarvis
does, not singled out as core.

## Three piles
- Already stronger: no owner login wall (localhost + approval gates,
  Hughes ruling) vs Keycloak login pages for every app; Space
  isolation; approval gate / outbound always asks; spend caps;
  telemetry default off; PKCE judgement (Authlib design); permission
  is not approval.
- Missing and worth learning (landed): step-up authentication
  judgement `auth_value.judged_step_up/step_up_may_proceed` sole
  authority. Routine rides the local session; sensitive needs a
  fresh strong factor (OTP/WebAuthn/passkey/hardware key, age
  <=300s); critical (keys, spending, permission open-all) needs
  age <=120s plus explicit owner confirmation; password alone never
  satisfies step-up; revoked session refused; session never crosses
  Space (realm binding); garbage reads None, never proceeds.
- Not learning: whole Java/Quarkus IAM server as second identity
  authority; owner login wall / registration; LDAP/AD federation and
  SAML brokering as core (trigger only if Hughes ever connects an
  enterprise IdP); admin console shape replacing the locked console.
- Registered triggers: brute-force lockout judgement, required-action
  (verify email / set up OTP) judgement, single-logout propagation
  judgement, identity-brokering admission judgement; all wait for a
  real external-IdP wiring need.

## Mockery (60 methods, every completion, incl. work style)
Method 2: their step-up MFA runs in production for real users;
Jarvis landed the judgement, real WebAuthn/passkey wiring in Hughes
daily use is still owed. Method 1: 38,806 stars, 120 releases,
download-and-run vs CI red / real backend not connected / Windows
unverified / no formal package / Release zero, old four all owed.
Work style: audit line adds one more judgement brick to the pile of
~90 journals; judgement is not connection, counted honestly.
Method 23: they ship a distribution, Jarvis download point is air.
Method 29: identity step-up and booking flights / chatting are the
same level, trade not singled out, none truly connected yet.

## Verification
Guard red first (ImportError) then green 5 passed
(`--noconftest` labelled, terminal state is CI). Unverified: CI
terminal, full conftest, real WebAuthn/passkey/OTP wiring, their
runtime, Windows real machine, Hughes visual check.
