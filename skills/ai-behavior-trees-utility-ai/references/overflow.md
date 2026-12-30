- **Guard not re-checked.** A memory `Sequence` resumes at its running child, so
  `[CanSeePlayer?, Chase]` chases forever after sight is lost. Use `ReactiveSequence`, or make
  the action fail when its Blackboard input disappears.
- **Priority never preempts.** A memory `Selector` at the root keeps resuming a running Patrol
  and never re-asks Attack. Top-level priority selectors are reactive, and they must `Reset()`
  the branch they abandon or its move or animation keeps running.
- **Timed actions finish instantly the second time.** `Wait`/`Repeat` accumulators were not
  cleared because the parent skipped `Reset()` on a terminal child.
- **Cooldown bypass.** A `Cooldown` that clears its ready-time in `Reset()` lets an agent attack
  every time it flickers between branches. Keep the deadline across resets.
- **`Parallel` restarts finished children.** Re-ticking a child that already succeeded restarts
  it, and `RequireAll` then never sees all children succeed on one tick. Store per-child results.
- **Cooldown inside a `Sequence` makes the agent step back to patrol** for a tick each time it is
  blocked. Wrap it in `ForceSuccess` when "wait for the cooldown" should hold the branch.
- **Mixed ranges.** One consideration in 0..100 next to others in 0..1 dominates and makes
  weights meaningless. Clamp every curve output to 0..1.
- **Plain products sink with more considerations.** Five factors of 0.8 give 0.33. Apply the
  compensation factor (`Curves.Compensate`), which keeps an exact 0 as a veto.
- **Inertia revives a vetoed action.** Add the hysteresis bonus only to positive raw scores.
- **Softmax overflows** at small temperatures (`exp(score / 0.01)` is infinity in float). Subtract
  the best score before `exp`.
- **GC spikes.** Build the tree once at spawn; `Tick` allocates nothing (no LINQ, no closures
  capturing locals, no boxing in hot Blackboards). Use a fields class instead of a
  `Dictionary<string, object>` for agents that tick often.
- **Cost lives in the leaves.** Raycasts and path queries inside conditions dominate CPU; let
  perception cache facts on the Blackboard and pathfind on a timer.

## References

- `references/behavior-tree-core.md`: read when writing or reviewing the runtime itself
  (Blackboard, base classes, every composite including the reactive ones, `Parallel`,
  decorators, `BehaviorTree`).
- `references/utility-ai-system.md`: read when building the scorer (curve library,
  compensation, `Consideration`, `UtilityAction`, argmax and softmax selection).
- `references/practical-examples.md`: read when you need a full agent to adapt (guard
  Patrol/Combat BT, needs-driven villager, hybrid `UtilitySelectorNode`).
- `references/best-practices-and-pitfalls.md`: read when scaling to many agents or debugging
  (time-slicing, AI LOD, event-driven aborts, debug overlays, reproducible randomness).

## Related skills

- `game-ai`: decision-model choice, FSMs, steering, pathfinding, perception.
- `unreal-behavior-trees`: Unreal's asset-based BT, Blackboard, EQS and StateTree.
- `unity-navmesh`: the `NavMeshAgent` that carries out "move to" intents.

## Version notes

Last verified: 2026-11-11.

- The C# compiles with no engine types. Example leaves use Unity 6 `Vector2` member names
  (`magnitude`, `normalized`, `sqrMagnitude`); Godot 4 C# uses `Length()`, `Normalized()`,
  `LengthSquared()`; `System.Numerics.Vector2` uses `Length()` and `Vector2.Normalize(v)`.
- The repository test `tests/test_ai_examples.py` compiles the published blocks with the .NET 10
  SDK and runs the lifecycle scenarios.
- BT plugins worth extending instead of replacing (latest releases at check): Unity Behavior
  `com.unity.behavior` 1.0.17, LimboAI 1.8.1 and Beehave 2.9.3 for Godot.
- Sources: compensation factor from Dave Mark and Mike Lewis, "Building a Better Centaur: AI at
  Massive Scale", GDC 2015 AI Summit (https://www.gdcvault.com/play/1021848); Unity package
  registry (https://packages.unity.com/com.unity.behavior); GitHub releases of
  limbonaut/limboai and bitbrain/beehave.
