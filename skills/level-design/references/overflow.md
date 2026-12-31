# Overflow (moved from SKILL.md, 8000-char budget)

# must not be combined. Keys are never consumed and doors never re-lock; model
# consumable keys as counts and persistent door changes as additional state.
# States grow exponentially with distinct keys; fine for hand-built room graphs.
func goal_reachable(rooms: Dictionary, start: String, goal: String) -> bool:
    var pending: Array[Dictionary] = [{"room": start, "keys": {}}]
    var visited := {}                             # "room|sorted keys" -> true
    while not pending.is_empty():
        var state: Dictionary = pending.pop_back()
        var room: String = state["room"]
        var have: Dictionary = state["keys"].duplicate()
        var info: Dictionary = rooms.get(room, {})
        var grant = info.get("grants")
        if grant != null:
            have[grant] = true
        var names := PackedStringArray(have.keys())
        names.sort()
        var id := room + "|" + ",".join(names)
        if visited.has(id):
            continue                              # cycles stop only at an equivalent state
        visited[id] = true
        if room == goal:
            return true
        for exit in info.get("exits", []):
            var open: bool = not exit.has("needs") or have.has(exit["needs"])
            if open:
                pending.append({"room": exit["to"], "keys": have})
    return false
# goal_reachable(ROOMS, "entry", "boss") is FALSE for the table above: no room
# grants "red_key". That is exactly the soft-lock this check exists to catch.
```

Exits are one-way: write both directions for a normal door and one direction for a drop. Also
call `goal_reachable` from every room the player can reach back to the start or a save point if
the level must never trap them; a one-way drop into a dead end fails that call.

## Check it

1. **Reachability:** run `goal_reachable` for start to goal in a headless test (follow
   `godot-gdscript-headless-testing`), plus from each one-way drop's landing room back to a save
   or exit. Any `false` is a soft-lock to fix before anything else.
2. **Metrics:** run Pattern 1 after every movement change. List each required gap and ledge in
   the blockout and compare it to the measured reach; anything above about 0.7 of the reach on
   the critical path needs a reason.
3. **Pacing:** `pacing_problems(BEATS)` returns empty, or each remaining line is a deliberate
   choice you can explain to the user.
4. **Play the route cold.** Try reaching the goal without debug aids, then take a wrong
   turn and recover. Record the first confusing fork, repeated failures and time spent
   without a decision. Map the evidence to rooms and change the blockout. A recording
   or feedback from an uncoached player can reveal assumptions a self-test misses.

## Gotchas

- **Dressing before it plays.** Art on an unvalidated blockout is the most expensive work on the
  layout most likely to change.
- **Metrics from formulas only.** The ideal arc overstates or understates the real reach
  depending on the step, fall gravity and collider. Measure the real controller.
- **Validating connectivity but not order.** A flood fill says every room is connected while
  the key still sits behind its own door. Track held keys, as Pattern 3 does.
- **Two-way edges written as one-way** (or the reverse) make the check pass on a level that
  traps players, or fail on one that does not. Write each exit as the player can use it.
- **Flat pacing.** Wall-to-wall combat or wall-to-wall calm numbs players. Alternate, and put a
  rest and a save before the climax.
- **Testing a mechanic before teaching it.** The first meeting with a hazard should be safe.
- **Guidance by wall.** Lost players usually need a sightline, light or landmark, not a barrier.
- **One-way drops with no signposting** strand or surprise players. Telegraph irreversible moves.
- **Authored pacing expected from a generator.** Generation gives variety, not intent; use
  `procedural-gen` for variety and author the beats that need intent.

## References

- `references/pacing-and-flow.md`: read when shaping the tension curve, designing the
  introduce-develop-twist-test loop for a new mechanic, choosing gating tools, guiding players
  through 2D or 3D space, or running a blockout review.

## Related skills

- `platformer`: jump tuning that produces the metrics; re-measure after it changes.
- `procedural-gen`: generated layouts that complement authored structure.
- `godot-tilemap`, `unity-tilemap-2d`: painting the 2D grid.
- `game-ai`: enemies that navigate the space; `camera-systems`: what the player can see.

## Version notes

Last verified: 2026-11-11.

- Godot 4.7: `CSGShape3D` docs say CSG has a significant CPU cost and is meant for prototyping;
  `bake_static_mesh()` and `bake_collision_shape()` turn it into static resources
  (https://github.com/godotengine/godot/blob/4.7-stable/modules/csg/doc_classes/CSGShape3D.xml).
- The jump measurement, pacing check and reachability check were run on Godot 4.7.2 headless.
