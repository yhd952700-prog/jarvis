
- **MCP tools**: discover a read-only topic-description or topic-config listing tool from the
  configured Confluent MCP server — preferred for discovery when available.
- **REST**: use the read-only topic-config listing operation in the current
  [Confluent Cloud Kafka REST v3 API reference](https://docs.confluent.io/cloud/current/api.md#tag/Cluster-(v3))
  or [Confluent Platform REST Proxy v3 API reference](https://docs.confluent.io/platform/current/kafka-rest/api.md#rest-proxy-v3),
  as appropriate. A Kafka bootstrap address is not an HTTP endpoint; use the cluster's advertised
  REST endpoint.

For a planned topic that does not exist, do not attempt to describe it. Record its topic config as
"not created", then inspect only the cluster defaults and capacity limits needed to size it. In
Step 5, present proposed initial values rather than a current → recommended diff for that topic.

For broker/cluster-level baselines (Platform only — Cloud does not expose these), use the CLI/REST
equivalent of `describeConfigs` against the **broker** resource. Capture the values you'll be
proposing to change, so Step 5 can be written as a clean current → recommended diff.

If a required client or broker baseline cannot be inspected or the user has not supplied it, do
not infer a remembered default and present it as current state. Ask for the missing effective
values, or limit the response to diagnostic directions and clearly labeled candidate changes until
the baseline is available.

Two rules govern every value the recommendation reports:

- **Source each claim.** Every current value, platform capability, and cluster-type behavior must
  trace to an inspected result, current documentation, or the user's own statement. If it traces to
  none of those, it is not a fact — raise it as an open question under Prerequisites instead of
  asserting it.
- **Respect read-only results.** When inspection reports a key as read-only (`is_read_only=true`),
  never propose changing, removing, or overriding it. Note that the platform manages it and move on.

## Step 4: Look up recommendations

Open [references/tuning-parameters.md](references/tuning-parameters.md) and read the row for
each config surface relevant to the workload (producer, consumer, topic/replication,
broker/cluster). It gives, per priority, the recommended value and the one-line reason. Do not
copy every row blindly — reconcile with the quantified target from Step 1. For example, an
"availability" priority with only 2 brokers available changes what `min.insync.replicas` can
safely be set to; say so explicitly rather than recommending a value the cluster can't sustain.

## Step 5: Present the recommendation

Produce a recommendation, not a request to act. **Do not ask "should I apply this?" and do not
apply anything** — the administrator owns execution. Use this format:

```
Tuning recommendation — priority: <latency|throughput|availability|durability>
Target: <the quantified goal from Step 1>
Platform: <Confluent Cloud | Confluent Platform>

Proposed changes (current → recommended):
  <config.key>            <current value>  →  <recommended value>   (why: <one line>)
  <config.key>            <current value>  →  <recommended value>   (why: <one line>)
  ...

For `replication.factor` changes, follow the topic-creation and reassignment guidance in
[references/tuning-parameters.md](references/tuning-parameters.md).
Never recommend deleting and recreating an existing topic solely to change its replication factor;
on Confluent Platform, preserve the topic and use an explicit replica reassignment after confirming
broker and rack capacity.

Expected impact: <what should measurably improve, tied to the Step 1 target>
Trade-off / risk: <what gets worse on another axis, stated plainly — e.g.
  "min.insync.replicas 3→2 improves availability during a single-broker outage but
  means a write can be acknowledged with one fewer copy durably stored">
Prerequisites: <anything that must be true/checked first — e.g. broker.rack configured,
  cluster tier supports multi-zone, enough brokers to sustain the new min.insync.replicas>

How to apply (for the administrator to run — this skill does not run these):
  1. <description>
     Command/tool: <operation and current documentation link; include exact syntax only after
       verifying it against the installed CLI, discovered MCP tool, or current API documentation>
  2. ...

Validation (Step 7) — how the administrator confirms it worked after applying:
  Server-side metric: <a metric name confirmed available on this platform — a Platform JMX MBean,
    or a Cloud metric returned by live descriptor discovery. When the target is Cloud and
    descriptors are unavailable, name no server-side metric here and emit exactly this line:
    Server-side metric validation: pending descriptor access>
  Client/application signal: <an accessible client metric or application-level SLI>
  Benchmark (optional, administrator-run): <the before/after measurement from Step 7>
```

Present the "How to apply" commands as reference material the administrator executes on their own
authority — never as something this skill will run, and never phrased as a request for permission
to run them. If the user pushes back or asks for a different balance, revise the recommendation and
re-present it.

## Step 6: Hand off for execution (the administrator applies, not this skill)

**This skill does not apply the change.** It stops at the recommendation. The administrator or
developer reviews it and applies it themselves, on their own authority, using whatever tooling they
already have. The "How to apply" block in Step 5 lists the exact operations *for them to run* — so
they can review and execute without guesswork — using one of:

- **MCP tools** — a discovered topic-config update tool, if their Confluent MCP server exposes one.
- **CLI** — the current documented topic-config update operation for the target platform and
  installed CLI version.
- **REST / Admin API** — use the current Confluent Platform documentation for broker-level changes;
  Cloud does not expose broker configuration.

When the change is disruptive (e.g. a broker restart, or a broker-level default that affects every
topic on the cluster), say so and recommend the administrator apply it one broker at a time and
confirm cluster health between brokers — as guidance in the recommendation, not as an action this
skill takes. Never run any of these operations yourself, and never say a change "has been applied";
at most, note what the administrator will observe once *they* apply it.

## Step 7: Give the administrator validation steps

Hand the administrator a way to confirm the change actually moved the target metric — don't let
them just trust that the config took effect. These are steps *they* run after applying; this skill
does not run them (a benchmark produces and consumes records, which is a write/mutation, and is out
of scope for an advisory-only skill).

Two parts to the validation you recommend:

1. **A metric to watch (and keep alerted).** Name the specific metric that proves the change worked,
   per priority, from [references/monitoring.md](references/monitoring.md) — e.g.
   `UnderReplicatedPartitions` for availability/durability, the request-latency breakdown for
   latency, `records-lag-max` for consumer throughput. On Confluent Platform these are JMX MBeans;
  on Confluent Cloud, use the available Metrics API equivalents and client metrics rather than
  assuming every broker JMX MBean is exposed. When giving Platform JMX names, label them as
  Platform-only and include this Cloud distinction explicitly, even if the current target is
  Platform. This is read-only and is the primary validation.

  **Cloud validation hard stops:** validation for Confluent Cloud must never include stopping,
  restarting, killing, isolating, or otherwise fault-injecting a managed broker — not as an
  administrator step, optional test, hypothetical procedure, or future recommendation. Do not
  describe such a procedure in the response. Validate only through the documented cluster-type
  guarantee, effective topic and producer configuration, accessible client/application signals,
  and server-side metrics confirmed by live Metrics API descriptor discovery. Never reuse a
  Platform JMX MBean name as a Cloud metric name unless discovery returns that exact name. If
  cluster-type metadata, Metrics API credentials, or descriptors are unavailable, explicitly mark
  those parts of validation pending; do not replace them with broker manipulation or inferred
  metric names.

2. **An optional before/after benchmark the administrator runs themselves.** If they want a
   measured before/after, recommend they run it with their own tooling — this skill ships nothing
   and runs nothing (benchmarking produces/consumes records, a write, which is the administrator's
   to do). Point them at whatever they already have:
   - `kafka-producer-perf-test` / `kafka-consumer-perf-test` (ship with Kafka/Confluent Platform).
   - or their existing load-test harness against a staging topic.

   Recommend running it once before applying and once after, comparing **p99 (tail) latency** (not
   just the average — SLAs are written against the tail) and achieved throughput, measuring
   end-to-end latency as producer `send()` → consumer `poll()`.

Frame the result against the Step 1 target and restate the trade-off from Step 5, so the
administrator knows what to expect to improve and what to expect to get worse. There is no one-size-fits-all config, so
**the administrator's own before/after measurement, not the recommendation table, is the proof.**

## Step 8: Iterate on the recommendation

If, after the administrator applies and validates a recommendation, the target still isn't met,
re-inspect the new baseline (Step 3) and refine the recommendation (Step 4). Common reasons a
single pass isn't enough: partition count is a bottleneck (throughput), client-side batching
settings weren't also changed to match the new broker/topic config, or the workload is bound by
something outside Kafka entirely (serialization cost, network path, downstream consumer processing
time) — say so rather than continuing to recommend Kafka knobs that won't help.

---

## Security and data handling

- **Never read `.env` file contents** with `cat`, `Read`, `head`, `grep`, or any other tool.
  Reference variables by name only (e.g. `$BOOTSTRAP_SERVERS`) and verify presence with
  `test -n "$VAR"`, never by printing the value.
- Add `.env` to `.gitignore` to avoid accidentally committing credentials.
- Eval prompts, fixtures, and any example data in this skill use synthetic values only —
  `example.com`/`.example` names, fabricated cluster/topic ids. Never substitute real customer
  identifiers, hostnames, or credentials when adapting this skill's examples.
- **Advisory-only, no writes.** This skill must never apply changes, run write/produce/alter
  operations, or mutate a broker, topic, or client — not even a "safe" or "dry-run then confirm"
  apply, and not even if the user says to proceed. It ships **no executable scripts**; its only
  actions are **read-only** config/metric inspection via the Confluent CLI, an MCP server, or the
  Kafka REST v3 / REST Proxy v3 API (topic-config reads) and the Cloud Metrics API / Platform JMX
  (metric reads). Any benchmarking produces/consumes
  records and is therefore the **administrator's** to run, never this skill. Recommend; never
  execute. Never request permission to apply, and never claim or imply a change was applied — if
  asked to make the change, restate that applying it is the administrator's responsibility and
  provide the exact operation for them to run.

## Reference files

- [references/confluent-cloud.md](references/confluent-cloud.md) — cluster tier trade-offs, what
  Confluent Cloud manages vs. exposes, quota mechanics, multi-zone, and Cluster Linking DR
  (RPO/RTO reality).
- [references/confluent-platform.md](references/confluent-platform.md) — broker-level configs,
  rack awareness, the hardware/OS/JVM baseline (heap, page cache, GC, disks, file descriptors),
  and multi-datacenter DR.
- [references/tuning-parameters.md](references/tuning-parameters.md) — the producer/consumer/
  topic/broker config matrix (one row per setting, one column per priority), partition sizing, and
  benchmarking/service-goal method.
- [references/monitoring.md](references/monitoring.md) — the JMX/Metrics-API metrics that prove a
  tuning change worked, grouped by priority, with the baseline set to always alert on.
