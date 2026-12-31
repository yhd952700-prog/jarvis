- Read `references/lifecycle-and-animation.md` when a system spans respawns, supports several
  rigs, or owns animation and tool resources: server binding, death vs removal, custom-character
  checklist, and the lifecycle stress matrix.

## Related skills

- `roblox-physics`: forces, constraints, assemblies, and network ownership.
- `roblox-networking`: validating character actions and rejecting stale requests.
- `input-systems`: action mapping and responsive movement intent.
- `camera-systems`: cameras that follow a replaceable character.

## Version notes

Last verified: 2026-11-30.

- `Player:LoadCharacter()`, `Humanoid:ApplyDescription()` and `Humanoid:PlayEmote()` are deprecated
  in favour of `LoadCharacterAsync()`, `ApplyDescriptionAsync()` and `PlayEmoteAsync()`.
- The Character Controller Library was announced as released for live experiences in April 2026;
  its docs page still carried a beta note on the verification date. Avatar Settings needs a saved
  or published place.
- `Workspace.PlayerCharacterDestroyBehavior`: since 2026-11-11 `Default` behaves as `Enabled`,
  which destroys the old character right after `CharacterRemoving` handlers run and the `Player`
  5 seconds after `PlayerRemoving` handlers run. `Disabled` is a temporary opt-out that Roblox
  plans to remove; copy what you need from a character before yielding in `CharacterRemoving`.
- To re-check an API: append `.md` to its Creator Hub URL, or start from
  `https://create.roblox.com/docs/llms.txt`.

Sources: `https://create.roblox.com/docs/characters`,
`https://create.roblox.com/docs/animation/using`,
`https://create.roblox.com/docs/characters/character-controller-library`,
`https://create.roblox.com/docs/reference/engine/classes/Player`,
`https://create.roblox.com/docs/reference/engine/classes/Humanoid`,
`https://create.roblox.com/docs/reference/engine/classes/Workspace`,
`https://create.roblox.com/docs/projects/server-authority`,
`https://create.roblox.com/docs/input/input-action-system`,
`https://devforum.roblox.com/t/4975616`,
`https://devforum.roblox.com/t/full-release-the-future-of-character-movement-character-controller-library/4565267`.
