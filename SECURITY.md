# Security Policy

Jarvis is a local-first AI agent workbench. It runs on the owner's machine,
holds credentials in an encrypted vault, and can execute real actions under
an approval gate, so security reports are treated as first-class defects.

## Supported versions

Jarvis has not published a formal release yet. Only the latest `main`
branch is supported with security fixes; older snapshots, forks, and
pre-release packages do not receive backports. Once formal releases exist,
this section will list the supported release lines.

## Reporting a vulnerability

Please report vulnerabilities privately — do not open a public issue for a
suspected security problem.

- Preferred: GitHub private vulnerability reporting at
  <https://github.com/yhd952700-prog/jarvis/security/advisories/new>
- Email: <info@liuhaoglobal.com> with subject prefix `[jarvis-security]`

Include, where possible: the affected version or commit, the component
(gateway, workbench UI, sidecar, installer, a connector), reproduction
steps or a proof of concept, and the impact you believe it has (for
example credential disclosure, approval-gate bypass, Space isolation
escape, or remote code execution).

## What to expect

- Acknowledgement of the report, normally within 7 days.
- A severity assessment and, for confirmed issues, a fix on `main` with a
  regression test in the same change.
- Coordinated disclosure: please give us a reasonable window to ship a fix
  before publishing details. We will credit reporters who want credit once
  the fix is public.

## Scope

In scope: the code in this repository — the Python gateway, the
TypeScript/Go sidecars, the workbench frontend, the Windows installer
scripts, and the CI/release tooling.

Out of scope: vulnerabilities in third-party services Jarvis connects to
(report those to the service), issues that require an already-compromised
host or physical access to an unlocked machine, and social-engineering
reports against the maintainer.

## Safe harbor

Good-faith security research on your own installation is welcome. Do not
access, modify, or exfiltrate other people's data, and do not run
denial-of-service tests against infrastructure you do not own.

## Security practices in this repository

- CodeQL, OpenSSF Scorecard, Trivy, Semgrep, Bandit, pip-audit, and
  gitleaks run in CI; findings are triaged, and true defects are fixed
  rather than dismissed.
- Dependencies are pinned in lockfiles and updated through reviewed
  Dependabot pull requests.
- Secrets never belong in the repository: credentials live in the local
  encrypted vault or the operating system's credential store.
- The gateway binds to localhost by default, and outbound or destructive
  actions require explicit owner approval.
