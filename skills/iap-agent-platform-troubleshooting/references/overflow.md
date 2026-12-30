authorization policies, and its authorization extension.

-   If no authorization policy with `policyProfile: REQUEST_AUTHZ` lists the
    gateway in `target.resources`, the extension isn't executed and no IAP
    entry exists. That's the root cause.
-   Read the extension that the policy names, not the one you expect. Its
    `service` must be `iap.googleapis.com`. Record `metadata.iapPolicyVersion`,
    `metadata.iamEnforcementMode`, and `failOpen`, because they decide which
    policies IAP evaluates, whether it blocks, and whether a request passes
    when the call to IAP fails or times out.

## Step 3: Check policies and bindings

Load [policy-model.md](references/policy-model.md), and use the section for the
version from Step 2.

-   **V2 (Access policies):** read every policy bound to the project or the
    gateway, because a deny rule in any of them wins and a policy without a
    binding isn't enforced.
-   **V1 (IAP allow policies):** look for `roles/iap.egressor` granted to the
    agent's principal, or to a principal set that contains it, in the
    registry-wide policy and in the destination's own policy. A resource
    inherits the registry-wide grants, so a grant at either level applies.
-   **Allowed but still denied:** check principal access boundary policies
    (needs `{org_id}`) and principal set membership (see
    [topology-agent-gateway.md](references/topology-agent-gateway.md)).

## Step 4: Check the rule match

Load [cel-attributes.md](references/cel-attributes.md) and
[agent-registry.md](references/agent-registry.md).

1.  **Principal:** the rule lists the agent's exact `principal://` identifier,
    or a `principalSet://` that contains the agent: same trust domain, and the
    agent's project number or platform attribute, as listed in the principal set
    table of [topology-agent-gateway.md](references/topology-agent-gateway.md).
    If `principalSubject` holds a SPIFFE ID, build the identifier as described
    there. A project ID in place of the project number, in either form, or a URN
    identifier, never matches.
2.  **Destination:** resolve the URL in Agent Registry.
    -   Registered: the condition names the registry resource with `==` or
        `in`, exactly as the audit entry's `resource_id` or the Agent Registry
        list output shows it.
    -   Unregistered, Access policies (V2) only: the condition matches the
        host, the path, and the method (see
        [cel-attributes.md](references/cel-attributes.md)). IAP allow policies
        (V1) can't allow an unregistered destination: register it, and grant
        `roles/iap.egressor` only if no registry-wide grant covers the agent.
3.  **Condition:** for V2, use the CEL evaluation details from the audit entry
    to find the clause that failed. If the entry has no evaluation details,
    compare the entry's `resource_id` or `unregistered` values with each
    literal in the condition yourself.

## Report

Load only the remediation reference for the root cause:

| Root cause | Load |
| :--- | :--- |
| Data Access audit logs are off, or an API is disabled | [remediation-setup.md](references/remediation-setup.md) |
| The authorization policy doesn't target the gateway, or calls the wrong extension | [remediation-gateway.md](references/remediation-gateway.md) |
| An Access policy (V2) rule doesn't match or a DENY rule matches, a binding is missing, or the organization policy constraint blocks the binding | [remediation-access-policies.md](references/remediation-access-policies.md) |
| An IAP allow policy (V1) grant is missing, the destination or a hostname variant isn't registered, or an MCP tool is missing from the server's tool spec | [remediation-registry.md](references/remediation-registry.md) |

Use this template:

```markdown
## Root cause
{root_cause_quoting_the_mismatched_value}

## Fix (you run this)
{why_smallest_change}
{filled_in_template}
Required role: {role}

## Wait time
{wait_time}

## Verify
- [ ] Reproduce the request.
- [ ] A new IAP audit entry shows granted: true for {principal} and {destination_url}.
- [ ] {read_command_that_confirms_the_change}
```

In dry run, IAP blocks nothing yet. Say so in the root cause, and say that its
logged denials are the requests that enforcement would block, because users
run dry run to find these requests before they enforce. If the user needs the
request to succeed and the policies wouldn't allow it once enforced, print
that fix under "Before you turn on enforcement". Verify it with a read
command, because a dry-run entry's `granted` value doesn't show whether a
policy allows the request.

If the evidence doesn't prove one root cause, list what you checked, what's
still unknown, and the next read command. Don't print a fix.

## Validation loop

Before you send the report, check every item. If one fails, fix the report
and check again.

-   [ ] No command or MCP tool call that you made changed a resource. Every
    fix is printed for the user.
-   [ ] The fix is additive. It keeps existing bindings, rules, and clauses.
-   [ ] If a DENY rule causes the denial, the report says that the block might
    be deliberate and offers any change to that rule only as an option for
    the rule's owner to approve.
-   [ ] The principal is the agent's exact `principal://` identifier, in the
    Agent Runtime format.
-   [ ] Registry resource names in conditions use the project ID, copied from
    the audit entry's `resource_id` or from Agent Registry list output.
-   [ ] A binding fix targets the project that contains Agent Gateway.
-   [ ] Hostnames match exactly, every variant is covered, and methods are in
    the request's case, such as `'GET'`.
-   [ ] The fix allows only the hosts, paths, and methods that the logs show
    the agent calling, and keeps restrictions that the rule already has, such
    as a method limit, because they're often deliberate. If the user asks to
    loosen a rule, say whether the logs show that it's needed. Never print a
    rule that's looser than the logs require.
-   [ ] V1 fixes use `roles/iap.egressor`, never
    `roles/iap.tunnelResourceAccessor`, which grants IAP TCP forwarding, not
    egress.
-   [ ] No fix turns off IAP or switches enforcement to dry run, because that
    removes egress protection for every agent behind the gateway.
-   [ ] Every placeholder is filled in from command output.
-   [ ] Commands printed for the user don't include
    `CLOUDSDK_METRICS_REQUEST_ATTRIBUTION` or the attribution `User-Agent`
    string, because the tag is only for commands you run yourself (see
    [attribution.md](references/attribution.md)).
