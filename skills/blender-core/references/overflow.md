## Live calls and custom code

```python
import sys
scripts = r"<installed skills>/blender-asset-qa/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import qa_check
print(qa_check.run(objects=["Chair"], profile="game"))
```

Re-import in each bridge call. Keep calls small and check the returned state. `run()` edits the current session where applicable. Saving is separate. Use `bpy.ops.wm.save_as_mainfile(filepath=absolute_path, copy=True)` for a checkpoint. `batch_process` and `check_export` use disposable background processes because they replace the open file.

Prefer data APIs. In Edit Mode use `bmesh.from_edit_mesh` and `bmesh.update_edit_mesh`. For operators check `poll()`, context and `{'FINISHED'}`. After evaluation or ID removal, reacquire references. Use node types and enabled sockets instead of localized display names. Check scene unit scale before assuming meters.

For WSL and Git Bash, the runner translates known path flags. Nested JSON values and raw expressions still need Blender-visible paths. Use `--user-prefs` only when user preferences or additional add-ons are part of the task.

- [Working bpy examples](references/bpy-patterns.md) cover context overrides, evaluated meshes, arrays, actions, links and handlers.
- [API migration](references/api-changes-5x.md) covers version-sensitive properties and replacements.
