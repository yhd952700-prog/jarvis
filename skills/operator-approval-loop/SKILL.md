---
name: operator-approval-loop
description: "Operator approval contract with internal filing notices for agent-drafted outbound messages, hashed drafts, epoch-keyed decisions, durable delivery claims and receipts, and a pre-draft baseline gate. Use when an agent drafts messages to external counterparties and a human operator must approve, reject, or steer each send before it leaves."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: e742e243f7cd73ce93a1132b435853f3d35e076c
  upstream_path: skills/operator-approval-loop/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Operator Approval Loop

An agent that talks to external counterparties should never send on its own
judgment and should keep the operator informed internally. This skill defines
the contract: every outbound draft is filed as an obligation, an operator
decides on the exact text, and a delivery ledger proves what went out.

## When to Use

- An agent drafts replies to customers, suppliers, investors, or partners in
  a shared channel, email, or chat, and a human must approve before send.
- You need an audit trail that links each sent message to the exact draft
  text, the operator who approved it, and the decision time.
- You have seen a stale approval release a rewritten draft, or two workers
  deliver the same approved message twice.
- Drafts keep re-asking counterparties for facts the ledger already holds.

## How It Works

### Objects

| Object | Meaning |
| --- | --- |
| Obligation | One thing we owe a counterparty. Status moves `drafted`, then `approved` or `rejected`, then `sent`. Carries `direction`, `counterparty`, `channel`, and an `updated_at` epoch. |
| Draft | Sidecar row holding the exact draft text, a sha256 of that text, origin coordinates (platform, channel, thread, user), and priority (P0 to P3). One per obligation, replaced on re-file. |
| Decision | An operator's approve or reject, recorded with the operator id, a nonce, and the draft epoch it was made against. |
| Approval snapshot | Immutable text, hash, epoch and destination recorded by the already-authorized decision writer. Missing snapshots cannot grant dispatch. |
| Claim | Durable reservation with a random token and state; at most one active claim per obligation. |
| Delivery | Ledger row proving one send or notice for one (obligation, decision) pair. |

The reference schema is in [references/approval-ledger.sql](references/approval-ledger.sql).

### Filing a draft

1. Clean inputs. Strip control characters, collapse whitespace in single-line
   fields, and enforce length caps (draft, summary, context, counterparty).
   Empty or oversized fields are refused, not truncated silently.
2. Run the baseline gate (below). It may refuse the filing.
3. Hash the draft text with sha256. The hash prefix goes into the summary so
   the approval panel shows which text it is approving.
4. Upsert. If an open drafted obligation already exists for the same
   (counterparty, channel), replace the draft sidecar and advance the
   obligation's `updated_at`. That advance is the epoch rotation: any
   decision keyed to the old epoch can no longer release the new text.
   Otherwise insert a new obligation with status `drafted`.
5. Route the filing receipt only to a configured, verified internal ops
   destination. If the origin is that internal destination, acknowledge there.
   Never-silent means internal reporting, not an automatic external reply.
   Keep draft hashes, approval status, operator identity and workflow metadata
   out of counterparty-visible channels. Unknown or unclassified origins stay
   quiet; a direct message is not automatically internal.

If a verified internal destination is unavailable, retain the filing result
in the internal tool result or operator surface. Never fall back to an external
or unknown origin. A tool result exposed to outsiders is not an internal surface.

Filing a draft does not authorize an external response. Any policy-permitted
clarifying question or neutral response is a separate outbound decision, subject
to the existing mention, channel, draft-only, frozen and never constraints in
counterparty-channel-discipline. It must not disclose internal approval metadata.

### Baseline gate

Before any draft is filed, query the current baseline for the counterparty
(a temporal ledger, contract store, or CRM):

- Signed or delivered contract on record: refuse the filing with the evidence
  and a recommendation. Asking a counterparty about specs after signing is the
  exact failure this gate exists to stop.
- Operator override: `force_despite_signed_contract` lets the filing through
  and stamps `[BASELINE_OVERRIDE_SIGNED_CONTRACT]` into the draft context.
- Gate service unreachable: the filing proceeds and the context is stamped
  `[BASELINE_CHECK_UNAVAILABLE]`. The panel sees that the guard was off.
  Failures never silently disable the gate.
- When facts are available, attach the freshest few to the context as a
  `[BASELINE FACTS: ...]` digest so the draft lands with current truth.

### Deciding

The approval panel lists obligations with status `drafted` and direction
`we_owe_them`. Approve or reject writes a decision row carrying the draft
epoch (`draft_updated_ts`) and flips the obligation status in the same
transaction. A decision whose epoch does not match the current `updated_at`
is stale and must not release anything.

For an already-authorized approve decision, the same transaction inserts an
immutable `obligation_approval_snapshots` row: decision and obligation IDs,
current draft epoch, exact text and SHA-256, platform/channel/thread, and kind
`draft_sent`. The decision writer must establish authorization before writing;
the reference never authenticates an operator or manufactures a decision.
Automatic approval policy is not enabled or expanded by the reference.
Legacy decisions without snapshots require explicit reconciliation or a new
approval; never backfill permission from the current mutable draft.

### Delivering

The SQLite reference is [references/approval_claims.py](references/approval_claims.py).
It grants dispatch permission but never calls transport. Use an existing local
reference database initialized from the SQL fixture; the module does not apply
schema or production migrations. Only a trusted decision writer may populate
approval records. All writers must enable foreign keys and recursive triggers
and honor the schema guards; administrative database tampering is outside this model.

1. Discover bound approved drafts. Discovery is not permission. `claim()` opens
   its own `BEGIN IMMEDIATE` transaction, validates the current approved epoch,
   exact text, computed SHA-256 and full destination against the snapshot, and
   inserts a unique claim before returning its token. A conflict stops the worker
   before transport. Completed receipts cannot be claimed again.
2. `begin_dispatch()` revalidates the binding and atomically changes `claimed`
   to `dispatching` using the token. Only its winning caller receives
   the exact `draft_text` and destination after commit. Never regenerate text, reread a
   mutable sidecar for transport, or reuse the payload for another attem

> Continued in references/overflow.md (8000-char injection budget).
