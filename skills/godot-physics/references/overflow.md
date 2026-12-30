- **`face_index` is always `-1`** in `intersect_ray()` / `RayCast3D` results. Set
  `physics/jolt_physics_3d/queries/enable_ray_cast_face_index=true` in `project.godot` if
  you need it (roughly 25% more memory for `ConcavePolygonShape3D`).
- **A joint with only one body gets inverted limits after switching engines.** Jolt treats
  the lone body as `node_b` with `node_a` as the world; GodotPhysics3D treats it as
  `node_a`. Move the body to the slot Jolt expects, or set
  `physics/jolt_physics_3d/joints/world_node` for compatibility with an older project.
- **Joint soft-limit properties do nothing** under Jolt: `bias`/`damping`/`impulse_clamp` on
  `PinJoint3D`; `bias`/`softness`/`relaxation` on `HingeJoint3D` and `ConeTwistJoint3D`;
  `angular_*` and limit softness/restitution/damping on `SliderJoint3D`; limit
  softness/restitution/damping/erp on `Generic6DOFJoint3D`. Godot warns when they are set
  to non-default values.
- **A frozen kinematic `RigidBody3D` reports no contacts** with static or kinematic bodies,
  even with `max_contacts_reported > 0`. Enable
  `physics/jolt_physics_3d/simulation/generate_all_kinematic_contacts` if gameplay needs them.
- **Shape `margin` shrinks the shape instead of padding it**, so sizes stay true but shape
  queries can return odd normals on small shapes; the effective margin comes from
  `physics/jolt_physics_3d/collisions/collision_margin_fraction`.
- **`Area3D` fires `body_entered` for `SoftBody3D`** under Jolt. Filter soft bodies with
  layers/masks if the old behavior is expected.
- **A `WorldBoundaryShape3D` floor sits at the wrong height after upgrading to 4.7** →
  under Jolt, 4.7 reads `plane.d` with Godot's sign convention, the opposite of 4.6; flip
  the sign of `d` in projects tuned on 4.6. Jolt also caps the plane's effective size
  (`physics/jolt_physics_3d/limits/world_boundary_shape_size`), so bodies far from the
  origin can fall off an "infinite" floor.

## References

- Read `references/bodies-and-queries.md` when you need the body-type table, the full
  RigidBody control API, shape queries (`intersect_shape`, `cast_motion`), RayCast node
  options, joints, one-way collision, or Area gravity/damping overrides.
- Read the Godot docs page [Using Jolt Physics](https://docs.godotengine.org/en/stable/tutorials/physics/using_jolt_physics.html)
  when a Jolt difference is not in the list above.

## Related skills

- `godot-2d-movement` for `CharacterBody2D` controllers.
- `godot-tilemap` for tile collision shapes and their layers.
- `physics-tuning` for engine-neutral feel: timestep, mass, drag, CCD, jitter.
- `godot-3d-essentials` for the 3D scene these bodies live in.
- `godot-gdscript-headless-testing` to keep Pattern 3 tests in CI.

## Version notes

Last verified: 2026-12-16 against Godot 4.8-stable: the settings and notes below match the 4.8
class reference, and its GDScript snippets were compile-checked on a 4.8 headless binary,
with errors only for names your project supplies (API cheat sheets were checked name by name against the 4.8 class
reference).

- Jolt Physics is the default 3D engine for projects created in 4.6 or later; older
  projects keep GodotPhysics3D until someone switches them.
- 4.7 flipped how Jolt reads `WorldBoundaryShape3D` `plane.d` and added
  `one_way_collision_direction` on 2D collision shapes.
- The `physics/jolt_physics_3d/*` settings named above exist in 4.8.

Sources: [Godot 4.6 release](https://godotengine.org/releases/4.6),
[Upgrading from 4.6 to 4.7](https://docs.godotengine.org/en/stable/tutorials/migrating/upgrading_to_godot_4.7.html),
[ProjectSettings @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/ProjectSettings.xml),
[Area2D @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/Area2D.xml).
