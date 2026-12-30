- `physics-tuning`: timestep, jitter, tunnelling, mass ratios, and feel.
- `roblox-characters`: Humanoid and custom movement across respawns.
- `roblox-networking`: authoritative validation of client-requested physical actions.
- `roblox-studio-workflow`: visualization, Output, and multi-client verification.

## Version notes

Last verified: 2026-11-30.

- Collision groups are registered on `Workspace` or a `WorldModel` (`WorldRoot` methods), as the
  Collisions guide does. The older `PhysicsService` methods (`CreateCollisionGroup`,
  `SetPartCollisionGroup`, `GetCollisionGroupId` and similar) are deprecated; its name-based
  `RegisterCollisionGroup()` family is not. A `WorldModel` keeps its own matrix unless
  `UseWorkspaceCollisionGroups` is on.
- BodyMovers (`BodyPosition`, `BodyVelocity`, `BodyGyro` and others) are deprecated in favour of
  the constraint-based movers.
- Server Authority reached full release in July 2026; see `roblox-networking` for its rules.
- To re-check an API: append `.md` to its Creator Hub URL, or start from
  `https://create.roblox.com/docs/llms.txt`.

Sources: `https://create.roblox.com/docs/physics/assemblies`,
`https://create.roblox.com/docs/physics/network-ownership`,
`https://create.roblox.com/docs/workspace/raycasting`,
`https://create.roblox.com/docs/workspace/collisions`,
`https://create.roblox.com/docs/projects/server-authority`,
`https://create.roblox.com/docs/reference/engine/deprecated`,
`https://create.roblox.com/docs/physics/mover-constraints`.
