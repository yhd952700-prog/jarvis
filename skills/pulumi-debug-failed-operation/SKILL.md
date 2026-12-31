---
name: pulumi-debug-failed-operation
description: "Debug a Pulumi update or preview that failed: read the failure Pulumi already recorded, find what caused it, and fix it. Load this skill when the user asks to debug, diagnose, or fix a failed update or preview, or points at a failing `pulumi up` or `pulumi preview`. Don't load it for authoring new infrastructure, migrations, or provider upgrades; those have their own skills."
version: 1.0.0
author: Pulumi
license: Apache-2.0
source_tier: third_party
category: operations
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "pulumi/agent-skills"
  upstream_commit: fe195529bcd970fcb0da6c8714baa50f6761dda1
  upstream_path: pulumi/skills/pulumi-debug-failed-operation/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/agents/assets/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Debug from recorded failure read-only first; retry/up/destroy and live cloud changes Hughes-approved, secrets never printed.


# Debug a failed Pulumi operation

A Pulumi operation has failed. Find what caused it and fix it. The user usually
points you at it, so start by working out which operation to debug, and confirm it
with the user before doing anything else. Pulumi recorded the error when the
operation failed, so once you know which operation it is you can read the error from
that record without running anything again.

The commands below reach Pulumi Cloud with `pulumi api`, a subcommand of the Pulumi
CLI that you run in your shell. Each one targets a stack by the explicit
`{orgName}/{projectName}/{stackName}` path you pass it, so you do not need that
stack selected locally to read its record. Selecting the stack matters later, when
you go to apply a fix.

## Start from the operation the user gave you

The user usually supplies the operation as a set of fields: the org, project, stack,
and update version (or preview id), most often stated in prose, for example "debug
update 161 of vvm-dev". You need these to address the API: `{orgName}`,
`{projectName}`, `{stackName}`, and the version or preview id.

Fill any missing field from context. Take the org, project, or stack from the
currently selected stack (`pulumi stack --show-name`, `pulumi stack ls`) or
`Pulumi.yaml`. A missing version means the most recent update on that stack.

Briefly confirm which operation you landed on, its version or preview id and the
stack, before reading further. Keep it lightweight; they already told you.

## Read what failed

A failed update and a failed preview both record engine events. The error is in the
diagnostic events, and a policy violation is in the policy events. Using the fields
you settled on above, fetch the events and pull both kinds out.

For a failed update, use the `update` path with the version number:

```
pulumi api /api/stacks/{orgName}/{projectName}/{stackName}/update/<version>/events \
  | jq -r '.events[]
      | if .diagnosticEvent then "[\(.diagnosticEvent.severity)] \(.diagnosticEvent.message)"
        elif .policyEvent then "[policy \(.policyEvent.enforcementLevel)] \(.policyEvent.policyPackName)/\(.policyEvent.policyName): \(.policyEvent.message)"
        else empty end' \
  | sed 's/<{%reset%}>//g'
```

For a failed preview, use the `preview` path with the preview id and the same `jq`
filter:

```
pulumi api /api/stacks/{orgName}/{projectName}/{stackName}/preview/<preview-id>/events \
  | jq -r '<same filter as above>' | sed 's/<{%reset%}>//g'
```

Read every message, not only the ones tagged `severity == "error"`. A provider
error carries that `error` tag, but a program error, which is the common case when
a preview fails, arrives as a stderr diagnostic tagged `info#err`. A policy
violation with enforcement level `mandatory` fails the operation by itself, often
with no other error. The trailing `sed` strips terminal color codes that Pulumi
embeds in the text, which otherwise show up as `<{%reset%}>`.

Also read how the operation was run. The update record has an `environment` map
(`pulumi api /api/stacks/{orgName}/{projectName}/{stackName}/updates/<version>`).
A `pulumi.flag.target` key means the run used `--target`, and `git.head` and
`git.dirty` tell you which commit it ran.

## Find the first real error

One failure produces several messages, and most of them are consequences. Before
you trace anything, find the first error that names a resource, a function call, or
a line of the program. Treat these as symptoms of an earlier error, never as the
cause:

- `Resource monitor has terminated, shutting down`, `grpc: the client connection is
  closing`, `Channel has been shut down`, Python `_InactiveRpcError` tracebacks, and
  .NET `Grpc.Core.RpcException` traces. The engine stopped because something else
  failed first.
- A Python traceback that ends in `KeyboardInterrupt`, or `context canceled`. The
  run was stopped by a person, a CI timeout, or a cancel. Look for an earlier error.
- `expected resource operations for <urn> but none were seen` when another error is
  present. An update plan was cut short by that error.
- Node.js lines about promises that were still waiting (`PULUMI_DEBUG_PROMISE_LEAKS`),
  deprecation and experimental warnings, and credential-source warnings.
- `update failed` and `preview failed` on their own lines.

If no error remains after you set these aside, the record is too thin. For a run in
CI, the update record's `environment` map often has `ci.build.url`; read that log.
For a local run, run the same `pulumi preview` again with `--debug` and read its
output. Tell the user what you found and where.

An error from a function call (`invocation of aws:route53/getZone:getZone returned
an error`, `invoke of ... failed`) has no URN. Trace it to the call in the program
and to the inputs passed to that call. Check that the call ran against the account,
subscription, or project the stack is meant to use.

## Find the cause and where the fix belongs

An operation can fail with errors from more than one resource, so work through each
real error. Trace it back to the resource that raised it (its URN and type), to where
that resource is declared in the program, and to the inputs that feed it.

Before you edit code, compare this run with the last successful operation of the
same kind on the stack. If the commit is the same and the stack config is the same,
the code is very likely not the problem, and the fix is in the command, the config,
the workspace, the state, or the environment.

The error text tells you what kind of problem it is, and that points to where the
fix belongs. A Pulumi fix lands in one of six places. Name the right one before you
change anything; most wasted fixes edit code that was never the problem.

Search [references/common-failures.md](references/common-failures.md) for a
distinctive phrase from the first real error, for example
`grep -n -i 'not specified in --target' references/common-failures.md`, and read
the matching entry. Its contents list names every entry. If nothing matches, use
the six places below.

- **The program.** The code is wrong: a bad reference, a wrong type, an input the
  provider rejected, or a value used before it had resolved. Fix it by editing the
  code. One exception: when the program throws on purpose, because a guard checks
  the branch, account, region, an environment variable, or the state of something
  in the cloud, the guard is working. Satisfy the precondition, or tell the user what
  the guard asks for when only they can do it; never delete the check.
- **The command.** The code is correct, but the way it was run is wrong: a
  `--target` URN that does not match, a resource left out of a `--target` list, or
  a targeted run after a provider change. Fix the command, not the code.
- **The stack config and other stacks.** A required config key is not set for this

Continued in references/overflow.md.
