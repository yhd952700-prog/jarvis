# Overflow (moved from SKILL.md, 8000-char budget)

    ok = ok and loaded.get("version") is int and loaded["player"]["hp"] == 4
    ok = ok and loaded["player"]["pos"] == [1.5, -2.0] and loaded["flags"] == second["flags"]
    var f := FileAccess.open(PATH, FileAccess.WRITE)   # simulate a truncated primary
    f.store_string("{\"version\": 3, \"pla")
    f.close()
    ok = ok and saver.load_save(PATH)["player"]["hp"] == 7          # fell back to .bak
    for p in [PATH, PATH + ".bak", PATH + ".tmp"]:
        DirAccess.remove_absolute(ProjectSettings.globalize_path(p))
    print("SAVE_ROUNDTRIP ", "ok" if ok else "FAIL")
    quit(0 if ok else 1)
```

Point `res://save.gd` at the game's own save script. The truncated file makes Godot print
`Parse JSON failed`; that line is expected here, and the test passes only if the `.bak` loads.

## Check it

1. Run the round-trip test: it must print `SAVE_ROUNDTRIP ok`.
2. Keep one real save per shipped version in a fixtures folder and load each through the
   migration chain in a test after every schema change.
3. Load a save stamped with a newer version and confirm it is refused with a message, not
   half-loaded.
4. Grep the save path for engine objects (`Node`, `Resource`, `var_to_str`, `store_var` with
   objects allowed); there should be none.
5. With a disposable profile, save mid-level, quit completely, relaunch and load.
   Compare position, inventory, flags and quest state. Test a second save. Keep this
   isolated from live cloud saves. Cross-device sync needs its own authorized test.

## Gotchas

- **No version field.** The first patch turns every existing save into guesswork.
- **Serializing engine objects or node paths** ties saves to scene structure; a rename breaks
  every old save.
- **In-place writes** corrupt saves on a crash or power loss. Write a temp file, keep a `.bak`.
- **Godot JSON turns every number into a float**: `version` 3 loads as `3.0`, so
  `MIGRATIONS.has(data["version"])` is false, whole-Dictionary `==` against the original fails,
  and integers above 2^53 (64-bit ids, big seeds) lose digits. Convert with `int()`, store big ids
  as strings, or wrap the state with `JSON.from_native()` / `JSON.to_native()`.
- **`JSON.parse_string` on a corrupt file** logs an engine error and returns `null`. Use a
  `JSON` instance and `parse()` when you need the error line and message for the player or log.
- **Loading objects from save files.** Godot `str_to_var` or `get_var` with objects allowed, a
  `ConfigFile` holding objects, or `ResourceLoader` on a `.tres` the player can swap will create
  an object whose script runs during the load. Saves get shared online; keep them plain data.
- **Floats and locale.** Hand-built text formats can write comma decimals in some locales. Use
  the engine's JSON or another locale-invariant serializer.
- **Autosave clobbering a manual save**, or firing mid-combat and saving an inconsistent state.
  Use a dedicated slot and safe boundaries.
- **Saving next to the executable**: often read-only, and replaced by updates. Use the engine's
  per-user folder (see the reference).
- **Trusting client saves online.** A local save is player-controlled; never use it as the
  authority for multiplayer or economy state.

## References

- `references/versioning-and-migration.md`: read when evolving a schema (additive, rename and
  removal migrations), keeping a save corpus, rotating backups, choosing JSON vs binary,
  writing load-time validation, finding where saves live per engine, or setting up Steam Cloud.

## Related skills

- `roblox-datastores`: cloud persistence, request limits, session locking.
- `godot-resources`, `unity-scriptableobjects`: the data model you serialize.
- `procedural-gen`: saving the seed and generator version instead of the world.
- `rpg`, `survival-crafting`, `visual-novel`: what each genre puts in the save.
- `steam-publish`: the Steamworks app admin pages where Steam Cloud is configured.

## Version notes

Last verified: 2026-11-11.

- Godot 4.7: `FileAccess.store_string` returns `bool`; `JSON.from_native`/`to_native` exist;
  Windows `DirAccess.rename` deletes the target before moving
  (`drivers/windows/dir_access_windows.cpp`). The round-trip test above ran on 4.7.2 headless.
- Steam Cloud: files sync after the game exits and before the next launch; byte and file quotas
  must be set before it works; Cross-Platform is the recommended OS setting for Auto-Cloud roots;
  Dynamic Cloud Sync can change files mid-session
  (https://partner.steamgames.com/doc/features/cloud).
