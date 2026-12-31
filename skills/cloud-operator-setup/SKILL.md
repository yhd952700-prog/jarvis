---
name: cloud-operator-setup
description: "If the user asks to set up Google Cloud operator and it isn't clear whether they want their own operator agent or to set it up for the whole organization as its administrator (for example \"Set up Goog"
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: cloud
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/cloud/cloud-operator-setup/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Set up the operator agent

If the user asks to set up Google Cloud operator and it isn't clear whether they
want their own operator agent or to set it up for the whole organization as its
administrator (for example "Set up Google Cloud operator for my organization" or
"... for organization 123456789012"), ask them which, in one short question,
before anything else, including asking for or looking up the organization.
For the whole organization, use the `cloud-operator-admin-setup` skill if it's
installed.

Walk the user through setting up the operator agent one step at a time, in
plain terms (don't name this skill's steps, sections or cases). Follow
the `cloud-operator` skill's `agentId` rules if installed. If the
`google-cloud-operator` MCP server doesn't offer `ask_cloud_operator`, it's
disconnected: don't set it up another way. Tell the user how to sign in again
and reconnect, and stop until it's connected
([Server not connected](#server-not-connected)).

If the `cloud-operator` skill sent you here after a call returned "not found"
or "has not been initialized yet" and the user chose this organization, use the
organization it found and go straight to checking the organization (step 2, item
1), skipping the check call and the "Ask where" question.

**Remembering:** where this skill says to remember something, keep it for the
rest of this conversation. Don't create or edit any file to remember it. If
your client has a built-in memory feature, you can also save it there for later
conversations; without one, asking again in a new conversation is fine.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Steps

Each user has one personal operator agent in each Google Cloud organization
they work in, which works on all the projects in that organization. There is no
operator project to choose or create, and no project-level agent: set up the
agent in an organization. Every call names the organization by its numeric ID
(`organizations/{org_id}`). Never set `project`, even when the user asks to set
it up for a project: that call always fails with `RUN_NOT_ALLOWED`. A project
is optional: use one only to find its organization.

1. **Check gcloud and find the organization ID.** Check whether gcloud is
   installed and signed in (gcloud and Application Default Credentials). If
   it's installed but not signed in, ask them to run `gcloud auth login` and
   `gcloud auth application-default login`, or go on without it. Then use the
   organization the user named or that you remember. Otherwise:
   - **Without gcloud** (for example in a web client): ask for the numeric
     organization ID (the console's project picker shows it).
   - **With gcloud:** use the organization of a project the user named, or
     ask which organization (its ID, its domain such as `acme.com`, or a
     project in it). For a domain, run
     `gcloud organizations list --filter="displayName={domain}" --format=json`
     and use the result if there's exactly one. For a project, run
     `gcloud projects get-ancestors {project_id} --format=json` and use the
     `id` of the entry whose `type` is `organization`; if there's none, tell
     the user Google Cloud operator doesn't support projects outside an
     organization yet, and stop. Only if they know neither the organization nor
     a project in it, run `gcloud organizations list --format=json`, which only
     lists the organizations they can see: if it shows one, use it; if it shows
     several, ask which one, or for a project in it; if it shows none, ask
     them to get the organization ID or a project in it from an administrator
     or the Google Cloud console.

   If a lookup fails, don't conclude anything about the project: ask for the
   organization. Never guess. Tell the user in one line which organization
   you're using, and that the agent works per organization: "Your operator
   agent works per organization, so I'm setting it up in organization
   `{org_id}`." (add "for project `{project_id}`" when they named one). The
   user asked for setup, so go on even if you remember that Google Cloud
   operator wasn't available there. Forget that once the check call works; if it
   still isn't available, remember it (see [Troubleshooting](#troubleshooting)).
2. **Check or create the agent:**
   - Unless the user said they have no agent in that organization, check first:
     call `ask_cloud_operator` with `organization` set to
     `organizations/{org_id}` and "In one line, what can you help me with?
     Don't create anything." — never name a project in this check prompt, since
     the agent works per organization and this call only checks that the agent
     responds, not project access. Tell the user first that it's one read-only
     check that creates nothing, and that it can take 1–3 minutes.
   - If it fails with "personal operator agent … has not been initialized yet",
     or with `agent "…/agents/{id}" not found` on a call without an `agentId`
     (or the user said they have none), there's no agent there, or Google Cloud
     operator is turned off for the organization (the error doesn't say which):
     1. **Check the organization, with gcloud.** Any user with access can make
        this call; it creates nothing:

        ```bash
        curl -sS -w '\nHTTP %{http_code}\n' \
          -H "Authorization: Bearer $(gcloud auth application-default print-access-token)" \
          "https://geminicloudassist.googleapis.com/v1alpha/organizations/{org_id}/locations/global:getOrgEnablement"
        ```

> 其余上游内容见 references/overflow.md。
