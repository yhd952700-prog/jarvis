Last verified: 2026-12-16 on Godot 4.8-stable: the blend-space pattern and
`assets/test_animation_states.gd` pass the repo's headless tests, its GDScript snippets
were compile-checked on a 4.8 headless binary, with errors only for names your project supplies (API cheat sheets were
checked name by name against the 4.8 class reference), and the notes below match the 4.8 class
reference.

- New in 4.7: `Tween.tween_await()` with `AwaitTweener.set_timeout()`, and the Control
  `offset_transform_*` properties.
- `Control.pivot_offset_ratio` (Pattern 4) exists since 4.6; before that, set
  `pivot_offset = size / 2` after layout.
- Sources: [Godot releases](https://github.com/godotengine/godot/releases),
  [Godot 4.7 release page](https://godotengine.org/releases/4.7),
  [AnimationTree](https://docs.godotengine.org/en/stable/classes/class_animationtree.html),
  [Tween](https://docs.godotengine.org/en/stable/classes/class_tween.html).
