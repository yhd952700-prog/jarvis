- Variadic rest parameters (`..._args`), used by the reference's timeout helper, exist
  since GDScript 4.5.
- The "already connected" and "Method expected N argument(s)" messages match 4.8's
  `object.cpp` and `variant.cpp`.

Sources: [object.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/core/object/object.cpp),
[variant.cpp @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/core/variant/variant.cpp),
[Signal @ 4.8-stable](https://github.com/godotengine/godot/blob/4.8-stable/doc/classes/Signal.xml),
[Using signals](https://docs.godotengine.org/en/stable/getting_started/step_by_step/signals.html).
