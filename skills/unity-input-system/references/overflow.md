stems`: engine-neutral input architecture, buffering and remapping design.
- `unity-csharp-scripting`: the MonoBehaviour around these handlers and test assemblies.
- `unity-physics`: applying the input vector to a rigidbody.

## Version notes

Last verified: 2026-12-16 against the Unity 6.7 package docs and release notes. The package
source checks below are from 2026-11-30. No Unity Editor was run.

- Unity 6.7 makes the Input System a core package, released with the Editor; the 1.20.x
  package is the version for Unity 6.6 and earlier (6000.7.0f1 release notes, Input changes).
  Its manual for 6.7 (https://docs.unity3d.com/Packages/com.unity.inputsystem@6.7/manual/index.html)
  says template projects include it and empty projects do not, and its Installation and
  Testing pages still describe Active Input Handling and `InputTestFixture`.
- `com.unity.inputsystem` 1.20.2 (released 2026-12-03, minimum Unity 6000.0) is the latest
  version in the Unity package registry (https://packages.unity.com/com.unity.inputsystem).
  The project-wide actions template, `activeInputHandler` values 0/1/2 and `InputTestFixture`
  were checked in the 1.20.1 package source and its `Documentation~` pages (Testing,
  set-up-test-assemblies, write-tests).
- Manual: https://docs.unity3d.com/Packages/com.unity.inputsystem@1.20/manual/index.html
- `runtime simulate_key` is a `com.unity.pipeline` command, checked against 1.0.1:
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
