- Read `references/client-server.md` when you need the replication timing details,
  `WaitForChild` behavior, Bindables, Attributes and CollectionService tags, or Studio test modes.

## Related skills

- `roblox-networking`: remote contracts, validation, rate limits, replication, Server Authority.
- `roblox-datastores`: persistence (server only).
- `roblox-studio-workflow`: editing an existing place, Studio MCP, and test evidence.
- `save-systems`, `input-systems`, `game-ai`: engine-neutral patterns to implement in Luau.

## Version notes

Roblox API notes verified 2026-11-30. Local tool versions checked 2026-12-14.

- Luau's New Type Solver reached general release in November 2025 for nocheck and non-strict
  scripts. Strict-mode places opt in with `Workspace.UseNewLuauTypeSolver = Enabled`;
  `Workspace.LuauTypeCheckMode` sets the default mode. The checker runs at edit time only.
- `SignalBehavior.Default` currently behaves as `Immediate`; Roblox states it will become
  `Deferred`.
- `Player:LoadCharacter()` is deprecated in favour of `LoadCharacterAsync()`.
- Tool versions checked: Rojo 7.7.1, selene 0.33.0, luau-lsp 1.71.0, Luau 0.750.
- [selene 0.33.0](https://github.com/Kampfkarren/selene/releases/tag/0.33.0) parses
  `while local` and `while const`. For a syntax error confined to lint, check the parser version.
- [luau-lsp 1.71.0](https://github.com/JohnnyMorganz/luau-lsp/releases/tag/1.71.0)
  switched `analyze` to the new solver by default. Check pinned CI and Studio settings
  before changing code to silence a new diagnostic. Compare with
  `--flag:LuauSolverV2=false` if reproducing an older solver's result.
- To re-check an API: append `.md` to its Creator Hub URL, or start from
  `https://create.roblox.com/docs/llms.txt`.

Sources: `https://create.roblox.com/docs/reference/engine/classes/Workspace`,
`https://create.roblox.com/docs/reference/engine/enums/SignalBehavior`,
`https://create.roblox.com/docs/scripting/events/deferred`,
`https://create.roblox.com/docs/reference/engine/classes/Player`,
`https://devforum.roblox.com/t/general-release-luau%E2%80%99s-new-type-solver/4084991`,
GitHub releases for rojo-rbx/rojo, Kampfkarren/selene, JohnnyMorganz/luau-lsp, luau-lang/luau.
