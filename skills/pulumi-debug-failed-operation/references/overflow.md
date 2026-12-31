# Overflow (moved from SKILL.md, 8000-char budget)

  stack, or a `StackReference` reads an output that the other stack does not export.
  Set the key for this stack, or check what the other stack exports and in which
  code.
- **The workspace.** Dependencies are not installed, a local package is not built,
  a build step that makes a file the program reads did not run, or the language
  toolchain is missing or the wrong version. Run `pulumi install`, build the package
  or the file, or install the toolchain.
- **The state.** The code is correct, but the stored state and the real cloud
  resources disagree. Reconcile drift with `pulumi refresh`, and bring a resource
  that already exists outside the state under management with `pulumi import`
  rather than recreating it. Note that an operation which failed partway through
  applying may have already changed some resources, so check the current state
  before you decide.
- **The environment.** The problem is outside Pulumi: credentials, permissions,
  OIDC, a wrong cloud account, the key that encrypts the stack's secrets, or a quota.
  Fix the identity, the ESC environment, or the capacity. Change resource code only
  when the account cannot offer the value the program asks for, such as a machine
  size that is not available in the region.

When a resource failed to become ready and the message holds no rejection from the
API, read the error in the system the resource deployed to; see "Resources that do
not become ready" in the reference. If reaching it needs access you don't have (a
token, a run, a not-found), stop and tell the user what you're blocked on and the one
thing you need from them.

## Fix the cause

If the evidence does not settle the cause, say what you know, what you do not, and
the one check that would settle it. Do not act on a guess.

Make the smallest change that addresses the root cause. How you confirm the fix,
and how you deliver it, whether as a local edit or as a pull request, follow your
mode's workflow, not this skill.

Ask the user before an action that deletes or replaces a resource, deploys another
stack, deploys to production, or changes permissions. Never remove `protect`, delete
a resource from state, raise a timeout, or turn off a security control as the fix
unless you have found why that is correct and the user agrees. These changes make
the error go away without fixing its cause, and some of them destroy data.

## If the user didn't say which operation

When the user gives you nothing to go on, debug their most recent operation on the
stack. The update list does not record who ran each update, so find it through the
API:

1. Run `pulumi whoami` to get the current user's login.
2. Read the latest update and who requested it with
   `pulumi api /api/stacks/{orgName}/{projectName}/{stackName}/updates/latest`, and
   compare its `requestedBy.githubLogin` to the login from step 1.
3. If they match, that update is the one to debug. If they do not, walk back one
   version at a time with
   `pulumi api /api/stacks/{orgName}/{projectName}/{stackName}/updates/<n>` until
   `requestedBy.githubLogin` matches the user.

Tell the user which operation you landed on, its version, kind, and result, and
confirm it is the one they mean before going further.
