---
name: cloud-operator-admin-setup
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
  upstream_path: skills/cloud/cloud-operator-admin-setup/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Set up Google Cloud operator for an organization

If the user asks to set up Google Cloud operator and it isn't clear whether they
want their own operator agent or to set it up for the whole organization as its
administrator (for example "Set up Google Cloud operator for my organization" or
"... for organization 123456789012"), ask them which, in one short question,
before anything else, including asking for or looking up the organization.
For their own agent, use the `cloud-operator-setup` skill if it's installed.

Go through the steps in order: show the current value, explain each option in
a sentence, and wait for their answer. Ask Steps 5–7 together, in one message:
they can keep all of them or name the ones to change. Every choice is the
administrator's: never recommend accepting the preview terms or any setting,
and change only what they chose. Their choice is the confirmation, and so is a
request that names the new value (for example "don't allow memory"); turning
Google Cloud operator on or back on, and granting a role, always need their
reply first (Step 4, Give a user access). Send a change once they choose it; for
Steps 5–7, send only the ones they changed, in one request. Talk to the user in
plain terms: don't name this skill's steps, sections or cases.

| They ask to | Do |
| --- | --- |
| Set up Google Cloud operator for the whole organization (as its administrator) | Steps 1–8 |
| Change one setting | Steps 1–3, that step (Step 4 first if it's off), Step 8 |
| Turn Google Cloud operator back on | Steps 1–4, then Step 8 |
| Turn Google Cloud operator off | [Turn it off](#turn-it-off) |
| Give someone access | [Give a user access](#give-a-user-access) |
| Their agent can't be created because it's turned off or they have no access (sent by another skill) | [Coming from setup](#coming-from-setup) |

## Usage Attribution

**MUST READ**: Before executing any `gcloud`, REST API, or MCP command, you
MUST read and follow the instructions in
[Usage Attribution](references/attribution.md).

## Step 1: gcloud

The calls below need gcloud signed in as an administrator of the organization,
with Application Default Credentials
(`gcloud auth application-default print-access-token` works); say which
account you'll use. Both sign-ins must be the same account: the API calls use
Application Default Credentials, while the role grant and
`gcloud config get-value account` use the gcloud sign-in. You can't see the
Application Default Credentials account directly, so ask them to confirm they
used the same account for both. Ask it in the same reply as Step 3's read;
you need their answer only before the first change. If it's installed but not
signed in, they run `gcloud auth login` and
`gcloud auth application-default login`. Otherwise, or if signing in fails,
use [the console](#without-gcloud-the-console), or they install gcloud
(https://docs.cloud.google.com/sdk/docs/install-sdk.md) first. Without
gcloud, don't reach the APIs another way (for example by reading credential
files or creating tokens).

## Step 2: Organization ID

Calls use the numeric ID. Take it from the user or the error they saw, or ask
for its ID, domain or a project in it: resolve a domain with
`gcloud organizations list --filter="displayName={domain}" --format=json`
(if several match, ask which), a project with
`gcloud projects get-ancestors {project_id} --format=json` (the `id` of the
entry whose `type` is `organization`; if there's none, Google Cloud operator
works only in organizations: stop). If a lookup fails or finds nothing, ask for
the ID; never guess. Before changing anything, say which organization and
account you're using, for example "Setting up Google Cloud operator for
organization {org_id} as {account}."

## Step 3: Read the settings

```bash
curl -sS -w '\nHTTP %{http_code}\n' \
  -H "Authorization: Bearer $(gcloud auth application-default print-access-token)" \
  "https://geminicloudassist.googleapis.com/v1alpha/organizations/{org_id}/locations/global/agentAdminSettings"
```

| Result | Do |
| --- | --- |
| 200 | Keep the `etag`. Show Gemini usage (`enablementState`), agent memory (`memoryDisabled`), agent actions (`effectiveMutationMode`) and data sharing (`effectiveDataSharingAvailability`) |
| 403 `IAM_PERMISSION_DENIED` | The account can't manage these settings (an Organization Administrator can). If they asked to set up Google Cloud operator without saying it's for the whole organization, they may only want their own agent: use `cloud-operator-setup` instead (it tells turned off from no access). If it may be the wrong account, they switch (Step 1); otherwise give them the [message for their administrator](#message-for-an-administrator) and stop |
| 401, or `ACCESS_TOKEN_TYPE_UNSUPPORTED` | Credentials: Step 1 once more, then the console |
| 400 "Consumer 'organizations/{id}' is invalid", or 404 | Wrong ID: ask for it; if they confirm it, stop |
| Anything else | Show the error and offer the console |

The response leaves out false fields: no `memoryDisabled` means memory is
allowed, no `writePreviewEnrolled` means not enrolled.

## Step 4: Gemini usage

| `enablementState` | Tell them | Choice | On yes, send |
| --- | --- | --- | --- |
| `ENABLED` | It's on, under the [preview terms](#preview-terms) | — | — |
| `EXCLUDED`, no `disableTime` | It isn't on. Name the `exclusionReasons` (for example VPC Service Controls, CMEK, Assured Workloads, data residency, a Business Associate Agreement, EU billing), or if there are none, that it isn't on by default. Then [what enabling doesn't change](#what-enabling-doesnt-change) and the [preview terms](#preview-terms) | **Enable** / **Not now** | `{"previewAcceptance": true, "agentsDisabled": false, "etag": "{etag}"}`, `updateMask=previewAcceptance,agentsDisabled` |
| `EXCLUDED` with `disableTime` | Google turned it off then, for those reasons; sessions can be exported until `disableTime` + 30 days, then everything is deleted. Then as above | **Restore** / **Not now** | Same |
| `DISABLED_BY_ADMIN` | An administrator turned it off on `disableTime`; agents and sessions are deleted 30 days later (give that date with its year: it can fall in the next year). Then the [preview terms](#preview-terms) | **Restore** / **Not now** | `{"agentsDisabled": false, "etag": "{etag}"}`, `updateMask=agentsDisabled` |

[Send it](#sending-a-change) only after an explicit **Enable** or **Restore**
in their reply, even when they asked to turn it on or back on (show the state
and the terms first), and check the response shows `ENABLED`. If a Restore
comes back `EXCLUDED`, continue with that row: name the `exclusionReasons`,
and send **Enable** (with `previewAcceptance`) only on their choice. Then read
the settings again (Step 3) and use that read for Steps 5–7: enabling can change
`writePreviewEnrolled`, `effectiveDataSharingAvailability` and the `etag`.
Then continue as routed. On **Not now**,
stop: the other settings can't change while it's off ([coming from
setup](#coming-from-setup), go back to the skill that sent them).

## Step 5: Agent memory

> 其余上游内容见 references/overflow.md。
