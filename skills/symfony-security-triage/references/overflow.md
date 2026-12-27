# Overflow (continued from SKILL.md)

- **Vulnerability**: prepare the fix in the private repository, following the
  AGENTS.md of the project. Run the `security-variant-analysis` skill on the
  fix before it's approved, then follow the `security-advisory` skill.
- **Hardening**: prepare the fix privately like a vulnerability, and keep it
  there until the diagnosis is confirmed. The reporter may bring facts that
  make it a vulnerability. Then fix it in public. The PR describes the change
  and why it's useful. It doesn't mention the report, since reports are
  private. Hold the public PR until the release only if a reader could find an
  embargoed vulnerability from it. That covers the same flaw elsewhere, the
  trigger of the flaw, and a test that exercises the flaw.
  Sharing a file or a component is no reason to wait.
- **Flaw in a service that we host**, like SymfonyInsight or SymfonyConnect:
  fix it in the repository of the service. It gets no advisory and no CVE ID,
  since our fix leaves nothing for others to update. The acknowledgment must
  not ask about CVE IDs.
- **Not a security issue**: close the issue with its label and the reason.
- **Not a report**: ask a member of the team to close it, for example for spam
  or for a notice that needs no answer.

Draft each reply to a reporter as a plain comment on their issue, and let a
member of the team send it. Never start a comment with a command like `/send`:
only people do. Never mention a report under embargo in public. That
means no public PR, branch name, commit message or comment before the release.
