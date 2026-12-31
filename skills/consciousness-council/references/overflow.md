us council"** → Use neutral labels until synthesis. This is a presentation option; no bias-reduction effect is established for this skill.
- **"Devil's advocate mode"** → Stress-test the intuitive choice with plausible failure cases and label hypothetical premises. Retain facts that survive the challenge.
- **"Rounds mode"** → After initial positions, members respond to each other for a second round

See [advanced configurations](references/advanced-configurations.md) for domain mixes, optional editorial scoring, and bounded multi-round or synthesis-only output.

## What Makes a Good Council Question

The Council works best on questions where:

- There's genuine uncertainty or trade-offs
- Multiple valid perspectives exist
- The user is stuck or going in circles
- The stakes are high enough to warrant multi-angle thinking
- The user's own bias might be limiting their view

The Council adds less value on:

- Pure factual questions with clear answers
- Questions where the user has already decided and just wants validation
- Trivial choices with low stakes

If the question seems too simple for a full Council, say so — and offer a quick 2-perspective contrast instead.

## Tone and Quality

- Write each archetype's voice with enough distinctiveness that the user could identify them without labels.
- The Synthesis should feel like genuine integration, not just a list of what each member said.
- "Core Tension" is the most important part of the synthesis — it should name the real trade-off the user faces.
- "One Question to Sit With" should be genuinely thought-provoking, not generic.
- Preserve substantive trade-offs without staging conflict. Evidence-based agreement is useful too.

## Worked example: pilot or full study

**User:** "Quick council: should we run a pilot or begin the full experiment? We have ten weeks and 100 budget units. The pilot costs 20 units and takes two weeks; the full study costs 80 units and takes eight weeks. We don't know whether our assay is reproducible."

This is a fictional, manually worked illustration, not an experimentally validated outcome. The costs, durations, and uncertainty are given facts within the scenario. Assume sequential scheduling, no overlap, and that the pilot would assess the assay conditions needed for the study. Protecting interpretable results is a stated decision priority, not an empirical finding.

| Perspective | Position and basis | Risk and decision check |
| --- | --- | --- |
| Empiricist | Prefer the pilot because assay reproducibility is unknown. Define fit-for-purpose acceptance criteria before observing pilot results. | A pilot using different conditions may not answer the study's question. Change the position if relevant existing validation resolves that uncertainty. |
| Pragmatist | The pilot followed by the full study exactly uses 100 units and ten weeks under the stated assumptions. | There is no contingency for repeats or delays. Check whether the deadline and budget allow a staged decision. |
| Contrarian | Challenge whether this pilot can change the go/no-go decision; if it cannot, redesign it before spending 20 units. | A reassuring pilot could still leave the key uncertainty unresolved. Specify what result would stop or modify the full study. |

**Synthesis:** All three lenses support resolving the assay uncertainty; this agreement adds no independent evidence. The core tension is learning before commitment versus leaving no schedule or budget margin. The open question is whether the pilot's acceptance criteria can answer the reproducibility question under study conditions. Recommend defining those criteria and a stop rule before committing to either path. Confidence is medium in that next step and low in successful completion of the full study within the current limits. One question to resolve: "Which pilot result would actually change our decision?"

**Sensitivity check:** If the pilot costs 25 units, the sequential plan costs 105 and is infeasible without a scope or budget change. If relevant assay validation already exists, revisit whether a new pilot is needed. These changes should alter the recommendation even if every archetype initially agreed.

## Evidence and limits

This specific prompt workflow and its optional scoring have not been benchmarked for decision accuracy. Multi-agent studies do not directly validate several voices generated in one conversation. [Baltaji et al. (2024)](https://arxiv.org/abs/2405.03862) report persona inconsistency and conformity in their tested collaborations. A [September 2026 preprint by Ferreira et al.](https://arxiv.org/abs/2609.35875) reports that debate did not reliably beat budget-matched sampling in its small-model setting. These bounded findings motivate checking evidence and assumptions; they do not establish a universal benefit or failure of council exercises.

## Attribution

Originally created by [AHK Strategies](https://www.ahkstrategies.net/), with inspiration from [MindBook](https://themindbook.app/). The [current MindBook FAQ](https://themindbook.app/help), reviewed 2026-09-30, distinguishes its 12-archetype Council Chamber from a separate six-mind Mind Council. This repository's standalone exercise retains its own 3/4–6/6-perspective configurations; it is not a client for either hosted feature.
