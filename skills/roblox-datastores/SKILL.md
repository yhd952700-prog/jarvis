---
name: roblox-datastores
description: "Roblox DataStoreService persistence: load on join, save on leave and BindToClose, UpdateAsync vs SetAsync, session locking and OrderedDataStore leaderboards. Use for lost player data, TeleportAsync between places or servers, items duplicating after teleport, or \"too many requests\" errors. Not for en"
version: 1.0.0
author: gamedev-skills contributors
license: Apache-2.0
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "gamedev-skills/awesome-gamedev-agent-skills"
  upstream_commit: 87a50afff22be42be0deb8f60c85fac1189794e4
  upstream_path: skills/other-engines/roblox-datastores/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Local game draft only; Jarvis workbench定版 and mascot locked, publish/spend Hughes-approved, verify by real playtest.

# Roblox DataStores

Persist data across sessions without losing or duplicating it. All DataStore calls are network
requests from server `Script`s; they can fail, be throttled, and race with another server writing
the same key.

## Workflow

1. **Find the existing persistence layer.** Search for `DataStoreService`, `GetDataStore`, and any
   profile or session library before writing new code. If the project already uses one, extend it;
   two systems writing the same key is the most common cause of rollbacks.
2. **Use a test place for Studio work.** Studio reads and writes the same live data as players.
   In a separate published test place, turn on File → Experience Settings → Security → *Enable
   Studio Access to API Services*; without it, requests fail with `StudioAccessToApisNotAllowed`.
3. **Key by `UserId`**, never by name: `"Player_" .. player.UserId`.
4. **Guard every call with `pcall`.** On a failed *load*, mark the session as not loaded and refuse
   to save, so defaults never overwrite real data.
5. **Load on `PlayerAdded`, save on `PlayerRemoving` and in `game:BindToClose`**, plus a periodic
   save (every 60-120 s), never on every value change.
6. **Write with `UpdateAsync` and session ownership.** `UpdateAsync` reads the latest value before
   writing; session ownership (in `references/sessions-and-limits.md`) stops a stale server from
   writing an old snapshot over newer progress.
7. **Use `OrderedDataStore` only for numeric rankings** (leaderboards).
8. **Check before reporting.** Run the static check below and fix every hit. Then, with the Studio
   MCP server connected, API access on in a test place, and the user's MCP Permissions → **Save &
   load data** scopes enabled for that game (`universe-datastores.objects:read`, plus `:update` for
   writes; the agent cannot turn these on), play, change a value, stop, play again, and read it
   back with an uncached read from `execute_luau` on the `Server` datamodel. A `502 … Access
   forbidden` error may mean the scope is off. Without access, check save and rejoin
   behavior with an isolated store double. Make the distinction between a simulated round
   trip and a verified test place clear. Check rate limiting in Team Create.

```bash
# Every DataStore call should sit inside pcall; this lists the lines to inspect by hand.
rg -n ":(GetAsync|SetAsync|UpdateAsync|IncrementAsync|RemoveAsync|GetSortedAsync)\(" src
rg -n "BindToClose" src        # expect at least one save-everyone handler
rg -n ":SetAsync\(" src        # each one on a player profile key needs a reason
```

## Patterns

### Load on join

```lua
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local store = DataStoreService:GetDataStore("PlayerData")

local DEFAULT = { Coins = 0, Level = 1 }

Players.PlayerAdded:Connect(function(player)
    local key = "Player_" .. player.UserId
    local ok, data = pcall(function()
        return store:GetAsync(key)
    end)
    if not ok then
        warn("Load failed for", player.UserId, data)  -- network failure, not a new player
        player:SetAttribute("DataLoaded", false)
        return
    end
    player:SetAttribute("DataLoaded", true)
    applyToLeaderstats(player, data or table.clone(DEFAULT))  -- nil means a genuinely new player
end)
```

### Save with UpdateAsync (session ownership still required)

This callback ignores `old`, so on its own it can overwrite newer progress from another server.
Before shipping, add the session check from `references/sessions-and-limits.md` inside the
callback, or use a vetted profile library.

```lua
local function savePlayer(player)
    -- `~= true` also covers a player who left while GetAsync was still in flight.
    if player:GetAttribute("DataLoaded") ~= true then return end
    local key = "Player_" .. player.UserId
    local newData = gatherDataFor(player)    -- plain, JSON-serializable table

    local ok, err = pcall(function()
        store:UpdateAsync(key, function(old)
            -- Must not yield and may run more than once. Return nil to cancel the write
            -- when this session no longer owns the key.
            return newData
        end)
    end)
    if not ok then warn("Save failed for", player.UserId, err) end
end
```

### Save on leave and on shutdown

```lua
Players.PlayerRemoving:Connect(savePlayer)

game:BindToClose(function()
    local players = Players:GetPlayers()
    local remaining = #players
    for _, player in players do
        task.spawn(function()
            savePlayer(player)
            remaining -= 1
        end)
    end
    while remaining > 0 do task.wait() end  -- the server waits at most 30 s in total
end)
```

### Retry only what is safe to repeat

```lua
local function withRetry(fn, attempts)
    attempts = attempts or 3
    for i = 1, attempts do
        local ok, result = pcall(fn)
        if ok then return true, result end
        if i < attempts then task.wait(2 ^ i + math.random()) end  -- jitter: servers don't retry in step
    end
    return false
end
```

A failed write does not prove the write did not happen; the server may only have missed the
response. Re-running an `UpdateAsync` that writes the full state is harmless; re-running
`IncrementAsync` can add twice. When the outcome matters, confirm with an uncached read
(`DataStoreGetOptions` with `UseCache = false`) before retrying.

### Teleports: keep the session open until the player leaves

Don't save and release before `TeleportAsync`. Let `PlayerRemoving` do the final save and unlock, and
let the destination wait for the lock when it loads. A teleport can throw, fire `TeleportInitFailed`
later, or fail without either. In all three cases the player is still here and earning, and an open
session needs no recovery.

- Handle one teleport per player at a time, with one attempt limit for thrown errors and events
  together. Give up after about a minute without an answer.
- For a private server set `TeleportOptions.ReservedServerId` to a GUID you generate. Servers that use
  the same ID send their players to the same server. `ReserveServerAsync` and access codes are
  deprecated.
- `TeleportAsync` runs in Studio's **Test** and **Team Test** modes, but not in Server & Clients.

### Leaderboard with OrderedDataStore

```lua
local board = DataStoreService:GetOrderedDataStore("Coins")
pcall(function() board:SetAsync("Player_" .. player.UserId, coins) end)  -- on change, throttled

local ok, pages = pcall(function()
    return board:GetSortedAsync(false, 10)   -- false = descending, highest first
end)
if ok then
    for rank, entry in pages:GetCurrentPage() do
        print(rank, entry.key, entry.value)
    end
end
```

Values must be integers. For a few specific players (friends, a party), `BatchGetAsync(keys)`
reads up to 100 keys in one request instead of paging the whole board.

## Gotchas

> Continued in references/overflow.md.
