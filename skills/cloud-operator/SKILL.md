---
name: cloud-operator
description: "Delegate Google Cloud work (questions, design, Terraform/Kubernetes/Helm generation and review, resource management, rollouts, incidents, costs) to the **Google Cloud operator agent**, through `ask_cl"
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
  upstream_path: skills/cloud/cloud-operator/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Google Cloud operator

Delegate Google Cloud work (questions, design, Terraform/Kubernetes/Helm
generation and review, resource management, rollouts, incidents, costs) to the
**Google Cloud operator agent**, through `ask_cloud_operator` (on the
`google-cloud-operator` MCP server in the plugins). Keep using it for Google
Cloud follow-ups in the same conversation.

If the `google-cloud-operator` MCP server doesn't offer `ask_cloud_operator`, or
its calls fail with a sign-in error, it's disconnected, usually because the
user's sign-in expired. Don't answer the request yet, not even in part: tell the
user Google Cloud operator is disconnected and how to sign in again
(`gcloud auth application-default login`) and reconnect, and ask whether to
retry after that or answer now without it. The steps are in
[Server not connected](#server-not-connected).

**Remembering:** where this skill says to remember something, keep it for the
rest of this conversation. Don't create or edit any file to remember it. If
your client has a built-in memory feature, you can also save it there for later
conversations; without one, asking again in a new conversation is fine.

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Organization and agent

Each user has one personal operator agent in each Google Cloud organization
they work in. A call names the organization in `organization`
(`organizations/{org_id}`), and the agent works on the projects in that
organization with the user's own permissions. Without an `agentId`, the call
goes to the user's own agent in that organization.

Calls name an organization, never a project. Google Cloud operator has no
project-level agents, so a call with `project` always fails with "This method
is not available in this project." (`RUN_NOT_ALLOWED`), in every organization.
If the user asks you to call it for their project, send the request to their
agent in that project's organization, and say so in step 3's line.

A project is optional. Many requests cover the whole organization or several
projects ("list all projects in my org", "find all Cloud Run services in my
org", "compare costs of acme-prod and acme-staging"): send them with only the
organization. Ask for a project only when the request is about resources in one
project and doesn't say which.

At the start of each conversation, before the first call (these steps are part
of calling the operator: do them before any documentation search, and don't
search for the answer meanwhile):

1. **Find the organization ID.** Every call needs the numeric organization ID
   (`organizations/{org_id}`); never send a domain, a name or a project in its
   place. If the user named one, or you remember one (for the project they
   named, or the one they usually work in), use it. If you remember that
   Google Cloud operator can't be used for that project, its organization or the
   user's account, see
   [When Google Cloud operator can't
   be used](#when-google-cloud-operator-cant-be-used).
   Otherwise check whether gcloud is installed and signed in (gcloud and
   Application Default Credentials):
   - **Without gcloud** (for example in a web client): ask for the numeric
     organization ID (the console's project picker shows it), or whether they
     want an answer without Google Cloud operator.
   - **Installed but not signed in:** ask them to run `gcloud auth login` and
     `gcloud auth application-default login`, to give the organization ID, or
     whether they want an answer without Google Cloud operator.
   - **Signed in:** if the request names a project, use that project's
     organization and say so. Otherwise ask which organization (its ID, its
     domain such as `acme.com`, or a project in it), or whether they want an
     answer without Google Cloud operator. You can suggest a project that the
     workspace names or their default gcloud project, but don't use it without
     asking. For a domain, run
     `gcloud organizations list --filter="displayName={domain}" --format=json`
     and use the result if there's exactly one. For a project, run
     `gcloud projects get-ancestors {project_id} --format=json`, which only
     reads the project's parents, and use the `id` of the entry whose `type`
     is `organization`. If there's none, Google Cloud operator doesn't support
     projects outside an organization yet: tell the user, remember it (see
     [When Google Cloud operator can't
     be used](#when-google-cloud-operator-cant-be-used)),
     offer to answer with the other available tools and skills, and stop.
     Don't ask for an organization or list them: none of them contains this
     project. Only if they know neither the organization nor a project in it,
     run `gcloud organizations list --format=json`, which only lists the
     organizations they can see: if it shows one, use it; if it shows
     several, ask which one, or for a project in it; if it shows none, ask
     them to get the organization ID or a project in it from an administrator
     or the Google Cloud console.

   If a lookup fails, don't conclude anything about the project: ask for the
   organization ID. Don't guess it: a wrong organization reaches a different
   agent, or none. If you remember that Google Cloud operator can't be used for
   the organization you found, see
   [When Google Cloud operator can't
   be used](#when-google-cloud-operator-cant-be-used)
   instead of calling.

> 其余上游内容见 references/overflow.md。
