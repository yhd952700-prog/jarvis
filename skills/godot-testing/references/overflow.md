# Overflow

## Cheap Safety Checks (run these first)

```powershell
# Parse a script and exit: catches syntax errors without running the game.
# Caveat: autoloads are not registered here, so scripts that use an autoload name
# report "Identifier not found" even though the game runs fine. The boot check below
# is the authoritative compile test.
godot --headless --path . --check-only --script res://scripts/player.gd

# Boot the project, load the main scene, and quit after a few frames. Catches load-time errors.
godot --headless --path . --quit-after 5

# Rebuild the import cache (needed on a fresh CI checkout before tests can load assets).
godot --headless --path . --import
```

## CI Sketch

```yaml
# .github/workflows/tests.yml (outline only; pin versions you have tested)
steps:
  - uses: actions/checkout@v4
  - name: Install Godot            # use your preferred Godot setup action or a pinned download
    run: echo "install a pinned Godot build here"
  - name: Import assets
    run: godot --headless --path . --import
  - name: Run tests
    run: godot --headless --path . res://tests/verify_logic.tscn
```

Cache the `.godot/` import folder between runs to keep CI fast.

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| Tests pass locally, fail on CI | Missing import step. Run `--import` first. |
| Input simulation does nothing headless | Headless drops input events. Test the logic layer instead, or use a display. |
| Leaked nodes and orphan warnings | `auto_free` (gdUnit4) or `autofree` (GUT), or `free()` in the check scene. |
| Test depends on frame timing | `await` a signal or `simulate_frames`, never a fixed wall-clock sleep. |
| Tests share state through an autoload | Reset the autoload in `before_test()`, or inject the dependency. |
| One giant test | One behavior per test, named for the behavior. |
| Randomness makes tests flaky | Seed a `RandomNumberGenerator` (`rng.seed = 12345`) and pass it in. |

## Related

- Skill: `godot-patterns` for structuring code so layer 1 tests are possible
- Skill: `tdd-workflow` for the red-green-refactor loop
- Agent: `tdd-guide` for test-first guidance
- Agent: `gdscript-reviewer` for review checklists
