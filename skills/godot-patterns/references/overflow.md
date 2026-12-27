# Overflow

## Process Callbacks and Timing

| Callback | Use for |
|----------|---------|
| `_physics_process(delta)` | Movement, physics, anything tied to the physics tick |
| `_process(delta)` | Visuals, UI, interpolation |
| `_input(event)` / `_unhandled_input(event)` | Discrete input events; prefer `_unhandled_input` for gameplay so UI can consume events first |

```gdscript
func _physics_process(delta: float) -> void:
	# Input.get_vector reads four named actions and returns a normalised 2D direction.
	var direction: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	velocity = direction * speed          # speed is units per second, so no delta needed here
	move_and_slide()                      # move_and_slide() applies delta internally
```

- Scale by `delta` for anything you add per frame (`position += velocity * delta`) but not for `move_and_slide()`.
- Define input as InputMap actions in Project Settings, never as hard-coded keys, so rebinding and gamepads work.
- Use `await get_tree().create_timer(1.0).timeout` for short delays. Use a `Timer` node when you need to stop or restart it.
- Turn off processing on idle nodes with `set_process(false)`.

## Lifecycle Safety

```gdscript
# BAD: the enemy may be freed before the timer fires.
await get_tree().create_timer(2.0).timeout
enemy.take_damage(5)

# GOOD: check the reference is still valid after every await.
await get_tree().create_timer(2.0).timeout
if is_instance_valid(enemy):
	enemy.take_damage(5)
```

- Use `queue_free()` instead of `free()` so the node is removed at a safe point in the frame.
- `@onready` variables are only valid after the node enters the tree. Never read them in `_init`.
- A node removed with `remove_child()` is not freed. Free it yourself or it leaks.
- `get_node()` on a missing path errors at runtime. Use `get_node_or_null()` when absence is legitimate.

## Anti-Patterns

| Anti-pattern | Why it hurts | Instead |
|--------------|--------------|---------|
| Untyped everything | Bugs surface at runtime, weak autocomplete | Annotate types |
| One 2,000-line `main.gd` | Untestable, merge conflicts | Split into components and `RefCounted` logic classes |
| Child calls `get_parent().foo()` | Hidden coupling, breaks when reused | Emit a signal |
| Deep `get_node("../../..")` paths | Breaks on any tree change | `%Unique` names, exports, groups |
| Magic numbers in scripts | Needs a code change to tune | `@export` or a `Resource` |
| Mutating a shared Resource | Changes every instance | `duplicate()` first |
| Gameplay in autoloads | Leaks state across restarts | Scene-owned nodes, reset on load |
| Hard-coded `KEY_*` checks | No rebinding or gamepad | InputMap actions |

## Related

- Skill: `godot-testing` for headless tests of the patterns above
- Agent: `gdscript-reviewer` for review checklists
- Skill: `python-patterns` for the closest typed, snake_case idioms if you are coming from Python
