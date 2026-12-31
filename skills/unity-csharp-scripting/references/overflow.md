ottleneck.
- **The first `Update` can run in the same frame as `Start`.** Guard fields that other objects
  set later.

## References

- Read `references/agent-checks.md` before compiling or testing a project from the command
  line: Unity CLI commands, batch-mode commands, test assembly files, log locations and how to
  read NUnit results.
- Read `references/lifecycle-and-coroutines.md` when ordering matters across callbacks, or
  for coroutine yield instructions, `CustomYieldInstruction` and the `Awaitable` equivalents
  of coroutine waits.
- `scripts/check_unity_project.py`: run it (step 5); treat it as a black box and use `--help`
  instead of reading the source.

## Related skills

- `unity-physics`: `Rigidbody`, collisions and `FixedUpdate` motion.
- `unity-input-system`: reading player input into these scripts.
- `unity-scriptableobjects`: sharing data between scripts without singletons.

## Version notes

The C# guidance was checked against Unity 6000.3.29f1 on 2026-11-30. On 2026-12-16 the
APIs it names were checked against the 6000.7.0f1 C# reference source, the
[Unity 6.7 upgrade guide](https://docs.unity.com/en-us/engine/6000.7/manual/upgrade-guides/upgrade-guide-unity67)
and the [6000.7.0f1 release notes](https://unity.com/releases/editor/whats-new/6000.7.0f1);
only the `Find*` and Play mode changes below differ from 6.3. On 2026-12-14 the CLI
workflow was reviewed against [Unity’s official skills](https://github.com/Unity-Technologies/skills).
The XML helper was tested with fixtures. These checks did not run a Unity Editor, so an
Editor run is still needed for project behavior.

- [6000.3.30f1](https://unity.com/releases/editor/whats-new/6000.3.30f1) fixes a
  serialization issue with file-based namespaces. Before resaving affected assets or
  changing GUIDs, reproduce on a copy with the matching editor and check patch notes.
- `FindObjectsOfType` is obsolete in 6.3; `FindFirstObjectByType` and
  `FindObjectsByType(FindObjectsSortMode)` become obsolete in 6.4 and still are in 6.7.
  Source: Unity C# reference source, `Runtime/Export/Scripting/UnityEngineObject.bindings.cs`
  at tags 6000.3.29f1, 6000.4.12f1 and 6000.7.0f1
  (https://github.com/Unity-Technologies/UnityCsReference).
- Play mode without a domain reload is the default for new projects from 6.6. The 6000.7.0f1
  release notes extend it to projects made with `-createProject`, from script code, or with no
  `ProjectSettings/EditorSettings.asset`; existing projects are unaffected. Manual:
  [Enter Play mode without domain reload](https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/code-reload-serialization/code-reload/code-reloading-editor/domain-reloading).
- `?.`/`??` caveat: Scripting API `Object` page
  (https://docs.unity.com/en-us/engine/6000.3/script-reference/unityengine/object).
- Event order: https://docs.unity.com/en-us/engine/6000.3/manual/scripting/managing-update-order/execution-order
- Unity CLI 1.1.0 and `com.unity.pipeline` 1.0.1. Exit codes:
  https://docs.unity.com/en-us/unity-cli/reference/output-formats. Commands:
  https://docs.unity3d.com/Packages/com.unity.pipeline@1.0/manual/index.html
- Test runner command line (`-runTests` does not support `-quit`):
  https://docs.unity.com/en-us/engine/6000.3/manual/programming-environment/test-framework-introduction/reference-command-line
