## Version notes

Last verified 2026-12-14. Built the player, health and spawner patterns with .NET 10 and
Godot.NET.Sdk 4.8.0. Tested scene placement and signal re-entry in the 4.8 .NET editor
headlessly. Platform exports and the interop fragment were not exercised.

Godot 4.8 requires .NET 10. Godot 4.7 generated `net8.0` by default and `net9.0` on
Android. Both older runtimes reached end of support on 2026-11-10. For an upgrade, review
[Godot’s 4.8 migration guide](https://docs.godotengine.org/en/4.8/tutorials/migrating/upgrading_to_godot_4.8.html).

- Web export: not supported for C# in Godot 4. Android and iOS: experimental since 4.2.
- Sources: [C# basics](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_basics.html),
  [.NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core),
  [C# signals](https://docs.godotengine.org/en/stable/tutorials/scripting/c_sharp/c_sharp_signals.html),
  [Cross-language scripting](https://docs.godotengine.org/en/stable/tutorials/scripting/cross_language_scripting.html),
  [ProjectGenerator.cs @ 4.8](https://github.com/godotengine/godot/blob/4.8-stable/modules/mono/editor/GodotTools/GodotTools.ProjectEditor/ProjectGenerator.cs),
  [ExceptionUtils.cs @ 4.7.2](https://github.com/godotengine/godot/blob/4.7.2-stable/modules/mono/glue/GodotSharp/GodotSharp/Core/NativeInterop/ExceptionUtils.cs),
  [Godot releases](https://github.com/godotengine/godot/releases).
