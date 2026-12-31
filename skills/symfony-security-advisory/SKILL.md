---
name: symfony-security-advisory
description: "Take a Symfony vulnerability from its private issue to a published advisory and CVE Record. Covers counting the CVE IDs, drafting the GitHub security advisory, reserving the CVE ID as Symfony's CNA, and publishing the CVE Record with scripts/ghsa-to-cve.php. Use when a finding is triaged as a vulnerability. Also use it to count the CVEs of a report, draft an advisory, reserve or reject a CVE ID, or publish a CVE Reco"
license: MIT
source_tier: third_party
category: security
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "symfony/skills"
  upstream_commit: 1105a9725f97f236c5915def7a36dbf2c206c9db
  upstream_path: skills/security-advisory/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** 改名防泛名，Draft advisory first; publishing GHSA/CVE/outbound Hughes-approved; scripts not extracted.

# Symfony Security Advisories and CVE Records

Symfony assigns CVE IDs as a CNA, under the CVE Program's CNA Operational
Rules. Our scope covers the projects hosted in the `symfony`, `symfony-cli`,
`symfony-tools`, `twigphp` and `symfonycorp` GitHub organizations. A project
hosted elsewhere is out of scope, even when members of the team maintain it,
like php-runtime. Rule numbers below refer to version 4.2.1 of these rules. The
`security-triage` skill decides first whether a finding is a vulnerability at
all; this skill takes over once it is one.

This is the one process for all these projects. When a project needs
something else, improve this skill instead of writing a skill of its own.

Each step keeps the process we already use, with a private issue and a
private fix PR. The draft advisory goes to the GitHub repository where the
affected package is developed, like symfony/symfony, symfony/ux or
twigphp/twig. The CNA part adds the counting of CVE IDs, their reservation,
and the CVE Record that we publish after the advisory.

Every advisory gets a post in the [Security Advisories](https://symfony.com/blog/category/security-advisories)
category of the Symfony blog, our distribution point (4.5.2.2). Whatever the
project, https://symfony.com/cve-YYYY-NNNNN leads to that post.

Lists below are examples drawn from past cases. They are starting points, not
limits. The commands write `<skill>` for the directory of this file.

## Get access to CVE Services

Reserving an ID and publishing a record need a personal account on CVE
Services. Ask an admin of our CNA to create yours. `cve org users` lists the
accounts and their roles.

```bash
cve user create -u you@example.com --name-first Jane --name-last Doe
```

The command prints the API key of the new account, once. The admin sends it
over a private channel, and can renew it with `cve user reset-key -u`. An
account can't be deleted, only disabled.

Install cvelib, for example with `pipx install cvelib`. Keep your credentials
in a file that only you can read, like `~/.config/cve-services/prod.env`:

```bash
CVE_USER=you@example.com
CVE_ORG=Symfony
CVE_API_KEY=...
CVE_ENVIRONMENT=prod
```

Load the file with `set -a; . ~/.config/cve-services/prod.env; set +a`. Then
check your access with `cve ping`, `cve org` and `cve quota`. Never commit an
API key, and never paste one in an issue or in a prompt.

The test instance of CVE Services has its own accounts, API keys and
organization ID. Keep them in a second file, with `CVE_ENVIRONMENT=test`, to
try a command there first. Anyone can read a test record at
https://cveawg-test.mitre.org/api/cve/CVE-YYYY-NNNNN.

Red Hat is our Root CNA. Write to rootcna-coordination@redhat.com for questions
about the program or about our account.

## 1. Count the CVE IDs

One CVE ID per Independently Fixable vulnerability (4.2.11), which means one
draft advisory per CVE ID, and one fix PR per advisory on each branch. For
example:

- two flaws fixed by the same commit get two IDs and two PRs when each could
  be fixed alone;
- a flaw that only matters through another one gets the same ID as that other
  one (4.1.10, 4.2.15). Two flaws that each have an impact alone get two IDs,
  even when an attack uses both;
- the same flaw in several packages that use the same vulnerable code gets one
  ID, which lists every affected package (4.2.13);
- when unsure whether two issues are independently fixable, assign one ID
  (4.2.12);
- the residue of an incomplete fix can get a new ID (4.2.8), like the
  "Incomplete Fix for CVE-..." advisories;
- a vulnerability in a dependency keeps the CVE ID of that dependency, and
  updating it in Symfony isn't a new vulnerability (4.1.11). If the dependency
  belongs to another CNA, it assigns first (4.2.16.6);
- a flaw in symfony.com or in a service that we host, like SymfonyInsight or
  SymfonyConnect, gets no ID, since our fix leaves nothing for others to
  update.

A vulnerability that also affects versions out of maintenance gets the same ID,
with those versions listed as affected (4.2.17.8). One that only affects such
versions gets the `unsupported-when-assigned` tag (4.2.17.1).

Ask the reporter whether they requested a CVE ID elsewhere, like from MITRE or
from a research CNA (4.2.16.8). If they did, agree on who assigns before
reserving one. Our acknowledgment asks this question and how the reporter
wants to be credited, so look for the answers in the issue first.

## 2. Draft the advisory

Each advisory gets its own fix PR, so that the merge commit of the fix can
mention the CVE ID.

Create the draft with `gh api -X POST repos/OWNER/REPO/security-advisories
--input draft.json`, using a published advisory of the same project as
template. Then add the teams with a PATCH of `collaborating_teams`, since the
POST rejects this field: `mergers` and `security` on symfony/symfony, `ux` on
symfony/ux, `ai` on symfony/ai. Read the current description from the API
before you change it, since someone else may have edited it. Write a draft as
if it were final, without notes like "to be confirmed".

To let someone outside the team read a fix, like a reporter, add them as
collaborator of the draft. Then create the temporary private fork of the
draft, and push the fix there:
`gh api -X POST repos/OWNER/REPO/security-advisories/GHSA-xxxx-xxxx-xxxx/forks`.
Never add them to a team, since the `security` team can read every report.

Each field of the draft becomes a field of the CVE Record, so fill them all:

> Continued in `references/overflow.md` (extracted overflow beyond the 8000-char budget).
