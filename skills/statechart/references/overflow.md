# statechart (continued)

### Read the TLA+ report

- A state gets `breaks` when every model state behind it breaks a rule, and `mayBreak` when only some do. The Legend lists broken rules per mark and merges multiple rules onto one mark, so state in the hand-off which state breaks which rule. In a regions chart, a state gets a mark when every combination of region states that includes it can break a rule. When a combination can break a rule and none of its states has a mark, every state in that combination gets a mark.
- TLC explores past broken states, so the chart includes post-bug states and an unbounded model can run forever. Keep constants small or add a `CONSTRAINT`.
- With `VIEW` or `SYMMETRY`, TLC collapses equivalent states into one representative. An arrow can point to that representative instead of the state the step reached, and `report.md` notes when it does.
- TLC checks rules on states past a `CONSTRAINT` or `ACTION_CONSTRAINT`, but does not explore them or check them for deadlock. The chart draws a past-bound state only when a shortest bug path ends there, and `report.md` gives that path. TLC also checks rules after steps excluded by `ACTION_CONSTRAINT`, even when another path reaches the next state. The chart draws an excluded step only when a shortest bug path ends with it.
- The command runs TLC with one worker on the config as written. When a rule breaks, it drops that rule and reruns TLC until no rule breaks. Reruns after the first break stop at 100,000 distinct states. If a rerun hits that cap or stops on an error, `report.md` lists skipped rules under "Rules not checked" and the chart leaves them unmarked. Those rules may hold or break. Remove broken rules from the config or shrink the model to check them. Because the cap module changes TLC's variable order, a `PROPERTY` rerun can return a different counterexample.
- `tlc.out` holds TLC's output on the config as written. When the chart omits a broken rule's bug path, `tlc-RULE.out` holds the output of the run that found it. When Java runs with `-XX:+UseParallelGC` and TLC repeats its first warning, `tlc.out` records that warning once because TLC omits the duplicate from `-tool` output.

## Lean 4 workflow

One run elaborates `FILE.lean` once and writes up to four files into `--out`:

- `lemmas.mmd` draws the theorem dependency `flowchart TD`, capped at 60 nodes. Each lemma leads with its docstring summary, clipped on word or clause boundaries, above its short name, and the legend notes `Arrows mean uses`. Solid edges cross compiler auxiliaries only. Dotted `via def` edges cross user definitions, opaques, or inductives. Thick edges trace shortest unproven paths.
- `proof.mmd` draws the proof tree `flowchart TD` when the theorem has tactic steps, capped at 40 blocks. Boxes omit type and binder preambles and strip repeated parent prefixes like `mp.` from nested splits. They translate the standard Lean case tags `mp`, `mpr`, `inl`, `inr`, `zero`, `succ`, `nil`, `cons`, `true`, and `false` into plain English. Without `--tactics`, boxes omit raw tactic scripts and show claims, new local assumptions, invoked lemmas, and outcomes: `Proven`, `Unproven gap (sorry)`, `Failing step`, `Open goal`, or `Depends on unproven gap`.
- `report.md` lists the audit verdict, shortest unproven paths, full axiom list, untruncated hypotheses, goals, and tactic scripts per block, lemma statements, and Lean diagnostics scoped to the target theorem.
- `facts.json` stores `format: 1` JSON from `scripts/lean/Extract.lean`.

### Write a Lean 4 view

Put plain-English titles, claim summaries, group names, and branch descriptions in a `--view FILE` module:

- `title` is a string or `{ lemmas?: string, proof?: string }`.
- `lemma(info)` returns a plain-English string, `{ label, group?, hide? }`, `null` to hide a clean supporting lemma, or `undefined`.
- `group(info)` returns a plain-English subgraph title to replace raw module names, `null`, or `undefined`.
- `branch(info)` returns a plain-English string or `{ label, detail? }` for a proof-tree node. `info` carries stable `id` values like `"root"` and `"root.0"`, plus `goal`, `newHyps`, `tactics`, `lemmas`, `status`, `caseTag`, `rawCaseTag`, `depth`, `isRoot`, `isLeaf`, and `times`. When `times > 1` folds branches with different goals, `info.goal` is `""` and `info.newHyps` is empty.
- `caseLabel(tag, info)` returns a plain-English edge label for a split branch, or `undefined`.

The compiler enforces three soundness rules:

- A view can never hide the target theorem, any node with `sorry` or a failing step, any custom axiom, any native computation node, or any lemma that depends on an unproven gap or axiom. If a view tries to hide one, the command exits 2.
- A view can never change trust classes or turn an unproven branch green. Status classes, red or amber shapes, thick edges, and trust badges always come from Lean facts.
- When a view hides a clean supporting lemma, the compiler bridges transitive dependency edges across it, preserves all axioms so `checkAxioms` still agrees with `Lean.collectAxioms`, and records the hidden count in the chart legend and `report.md`.

### Exit codes and trust boundary

- Exit `0` means a closed proof that uses at most `propext`, `Classical.choice`, and `Quot.sound`.
- Exit `1` means an audit finding: `sorry`, a failing step in the target theorem, an open goal, unchecked native code such as `native_decide` or `Lean.ofReduceBool`, or a custom axiom.
- Exit `2` means invalid arguments, a bad `--view` export or soundness violation, an unsupported Lean pin, a `module`-header file, a missing or ambiguous theorem, or a `checkAxioms` or `checkTree` invariant failure.
- Exit `130` or `143` means `SIGINT` or `SIGTERM` stopped the run, killed the worker process group, and wrote nothing.

Tactic extraction elaborates package code, so Lean charts explain proofs and do not replace a standalone build or axiom verification gate.

## Show the chart

Show `chart.mmd` for TLA+, or `lemmas.mmd` first with `proof.mmd` as an optional drill-down for Lean 4, as `mermaid` code blocks.

For TLA+, the chart budget is 500 states counted by TLC on the config as written. Above 500 states, the command draws only bug paths and writes no `chart.mmd` when no rule breaks. It still checks each rule, and `report.md` gives the state count and each bug path. Shrink the model to draw the whole graph.

Render charts with Pele per `references/render.md` when the operator asks for an image or a chart is too large to read as text. Do not use another renderer unless the operator asks for it.

## Hand off

Give the operator each chart, its Mermaid text, and the command to regenerate the files into a new `--out` folder.

- For TLA+, add one line per bug with the rule, the operator's sentence for that rule, and the numbered path from `report.md`. State what the model leaves out and any steps hidden by `--view`.
- For Lean 4, lead with the plain-English lemma chart `lemmas.mmd` and include `proof.mmd` as an optional drill-down. List each unproven path and the exit verdict from `report.md`, and note any supporting lemmas hidden by `--view`.

When a TLA+ model describes code, replay each bug path against the real code as a test or live repro, one step per action. If a bug does not occur, treat the model as wrong until you prove otherwise.
