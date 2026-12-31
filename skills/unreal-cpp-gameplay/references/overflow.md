 default).
  VS 2026 uses .NET 10. Linux uses Clang 20.1.8. On macOS use Xcode 16+,
  or 26.1.1 for Mac App Store builds. Check platform-specific requirements before
  updating an existing build machine.
- The `bNoStaticDestructors` build option requires LLVM 20.1 or newer. A Clang
  toolchain can meet the general minimum yet be rejected for this option.
- Since 5.8.4 the editor recognizes Visual Studio 2026 `.slnx` solutions and opens
  them in preference to a `.sln`.
- [UE 5.9 release notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-9-release-notes?application_version=5.9),
  [UE 5.8 release notes, Platform SDK Upgrades](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8),
  [5.8.4 hotfix announcement](https://forums.unrealengine.com/t/5-8-4-hotfix-released/2842775)
  and [5.8.4 summary](https://www.digitaldeveloper.io/releases/unreal-engine/5-8-4),
  [Write C++ Tests](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine).
