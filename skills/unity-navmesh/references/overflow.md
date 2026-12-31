.agentTypeID` equals `surface.agentTypeID`, and
  query with a `NavMeshQueryFilter` that sets both `agentTypeID` and `areaMask`.
- **Everyone takes the door, or nobody avoids the water.** Mark the area with a
  `NavMeshModifier` or `NavMeshModifierVolume` and re-bake. Block it for one agent with
  `agent.areaMask &= ~(1 << NavMesh.GetAreaFromName("Door"))`, or make it less attractive with
  `agent.SetAreaCost(NavMesh.GetAreaFromName("Water"), 3f)` (at least 1). The lookup returns -1
  for an unknown name. A cost changes the route, not the speed, and disabling the agent resets it.
- **`OffMeshLink` in old scenes.** Deprecated in AI Navigation 2.0 and gone from the Add
  Component menu. Replace it with `NavMeshLink`, which adds Transform endpoints and an
  `activated` flag.
- **`SetDestination` every frame for many agents.** Wasted path queries; re-path on a timer
  (pattern 1) or when the target moved more than a threshold.
- **Agents jitter against each other.** Tune `avoidancePriority` and the obstacle avoidance
  quality, or use an obstacle for blockers that never move.

## References

- AI Navigation manual: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/index.html
  (read the `NavMeshSurface`, `NavMeshLink` and "Use NavMesh Agent with other components"
  pages when changing bake settings or mixing agents with physics).

## Related skills

- `game-ai`: engine-neutral decisions (FSM, steering, perception) that use this movement.
- `unity-csharp-scripting`: the MonoBehaviour around the agent, test assemblies and the
  `.meta` checker.
- `tower-defense`, `fps-shooter`: genres that combine pathfinding with gameplay.

## Version notes

Last verified: 2026-11-30. On 2026-12-16 the runtime API and package versions below were
checked again for Unity 6.7 against the 6000.7.0f1 source, release notes and upgrade guide.
No Unity Editor was run.

- AI Navigation 2.0.17 (released 2026-11-23) is the latest 2.0 package for Unity 6000.0 and
  later, per the Unity package registry (https://packages.unity.com/com.unity.ai.navigation),
  and the version Unity 6000.7.0f1 ships.
  `NavMeshSurface.m_NavMeshData`, `NavMeshLink` properties and `BuildNavMesh` were checked in
  the 2.0.17 package source.
- `OffMeshLink` deprecation: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/whats-new.html
- `navmesh bake_surfaces` is a stub that always fails in `com.unity.pipeline` 1.0.1 and
  1.1.0:
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.1/manual/commands/baking.html
- Runtime API checked in the Unity C# reference source at tags 6000.3.28f1 and 6000.7.0f1,
  `Modules/AI/` (`NavMesh.CalculateTriangulation`, `CalculatePath`, `SamplePosition`,
  `NavMeshAgent.isOnNavMesh`).
- Areas, costs and agent types were checked on 2026-12-27 against Unity's docs, not in an Editor:
  https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/AreasAndCosts.html
- Unity 6.7 makes the experimental jobs API `UnityEngine.Experimental.AI` (`NavMeshQuery`,
  `NavMeshWorld`) obsolete. Its replacement is `Unity.AI.Navigation.LowLevel` (`NavWorld`,
  `NavQueryBuffer`), with renamed types and no automatic upgrade; wrap version-specific code
  in `#if UNITY_6000_7_OR_NEWER`. This skill does not use either API. Source:
  [Upgrade to Unity 6.7](https://docs.unity.com/en-us/engine/6000.7/manual/upgrade-guides/upgrade-guide-unity67).
