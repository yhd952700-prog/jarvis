1. **Use the Qt 6 commands, not Qt 5.** `qt_add_executable`, `qt_add_library`, `qt_add_qml_module`,
   `qt_add_resources`, `qt_add_plugin`, `qt_add_translations`. Never `qt5_add_executable`,
   `qt5_add_resources`, `qt5_wrap_ui`, etc. The `qt6_*`-prefixed forms exist but the unprefixed
   `qt_*` versions resolve to the active major version and are preferred.
2. **Always call `qt_standard_project_setup()`** after the first `find_package(Qt6 ...)` in the
   top-level `CMakeLists.txt`. It enables `CMAKE_AUTOMOC` and `CMAKE_AUTOUIC`, includes
   `GNUInstallDirs`, and configures Windows runtime output and RPATH defaults. It does **not** set
   `CMAKE_AUTORCC` or the C++ standard — set those explicitly when needed. Do not manually set
   `CMAKE_AUTOMOC` / `CMAKE_AUTOUIC` when this is present.
3. **Require an explicit minimum Qt version.** Use `find_package(Qt6 6.8 REQUIRED COMPONENTS ...)`
   (or higher — many commands such as `qt_add_qml_module` have evolved across minor versions).
   Never `find_package(Qt6 REQUIRED)` with no minimum.
4. **Use `qt_add_qml_module()` for any QML.** Never list `.qml` files inside a raw
   `qt_add_resources` call or `.qrc` file. The QML module system is the only supported path for
   QML compilation, type registration, and the QML language server.
5. **Use TARGET <cmake-target> imports or project layout should mirror QML module URIs.**
   It is recommended that a QML module with `URI MyQmlModule.Controls` should
   live at `src/MyQmlModule/Controls/` (or `qml/MyQmlModule/Controls/`).
   If the source directory structure doesn't match the URI's target path
   (URI with dots replaced by forward slashes), imports may fail at runtime with
   "module not found" or "not a type" runtime error messages. To fix this:
   - According to `QTP0005` policy which is default from Qt 6.8, use the `TARGET <cmake-target>`
     versions of `qt_add_qml_module` command's `IMPORTS`, `DEPENDENCIES` and similar options.
     Specifying targets instead of URIs directly will extract import path and URI from metadata
     allowing any directory layout in your project.
   - On older Qt versions, move QML files into the correct folder or
     use the `OUTPUT_DIRECTORY` parameter of `qt_add_qml_module` to make sure that the output
     QML build artifacts across all targets will follow the recommended structure.
6. **Targets get explicit visibility.** Use `PRIVATE`/`PUBLIC`/`INTERFACE` intentionally on both
   `target_link_libraries` and `target_include_directories`:
   - `PRIVATE` — used only by the target's own compilation.
   - `PUBLIC` — used by the target *and* exposed to consumers (i.e. appears in public headers).
   - `INTERFACE` — exposed to consumers only; the target's own compilation does not use it.
     For `target_link_libraries`, this is mainly for header-only or alias targets. For
     `target_include_directories`, it is also normal on compiled libraries whose headers are
     consumed via paths the lib doesn't `#include` from itself.
7. **No qmake leftovers.** Do not emit `QT += quick`, `CONFIG += c++17`, `RESOURCES = ...`,
   or any other `.pro` syntax. Do not generate a `.pro` file even if the user asks
   "for both build systems" — instead ask which one they want.
8. **No hand-written `.qrc` for QML.** `qt_add_qml_module` produces the resource file itself.
   Hand-written `.qrc` is acceptable only for non-QML assets (images consumed by C++, raw shaders,
   JSON configs, etc.) and even then `qt_add_resources(target "name" FILES ...)`
   is preferred over editing `.qrc` directly.
9. **`set(CMAKE_CXX_STANDARD …)` and `set(CMAKE_CXX_STANDARD_REQUIRED ON)` belong before
   `find_package(Qt6 …)`**, not after. Qt 6 requires C++17 or newer; setting these early lets
   CMake emit a clear error if the compiler is too old. This matches the order shown in Qt's
   official getting-started template. (`qt_standard_project_setup()` does not manage this for you.)
10. **Generated headers and AUTOMOC outputs are not added manually.** Do not list `moc_*.cpp`,
    `ui_*.h`, or `qrc_*.cpp` files in any `qt_add_executable`/`qt_add_library` call.

### Documentation lookup

Many Qt CMake commands have evolved between minor 6.x releases. Before generating non-trivial CMake,
look up the command's current signature.

1. **Prefer the Qt docs MCP tool.** If a tool whose name contains `qt-docs`, `qt_docs` or similar is
   available in the current session, query it for the command name
   (`qt_add_qml_module`, `qt_add_executable`, etc.). This is the authoritative source.
<!-- Jarvis claim gate: UNVERIFIED — the line above describes a third-party/topic source, not a Jarvis audit-integrity claim. -->
2. **Fallback to web fetch** of `https://doc.qt.io/qt-6/cmake-manual.html` and the per-command
   reference pages (e.g. `https://doc.qt.io/qt-6/qt-add-qml-module.html`) if the MCP tool
   is not available and a web tool is.
3. **If neither is available**, follow the patterns in the references below and explicitly tell the
   user which command signature you assumed, so they can verify against their Qt version.

### Output style

- Generate a single `CMakeLists.txt` per directory, not split across helper files unless the
  user asks. CMake fragments belong in `cmake/` only when they are reused.
- Group commands in this order: `cmake_minimum_required` → `project()` →
  `set(CMAKE_CXX_STANDARD …)` → `find_package(Qt6 …)` → `qt_standard_project_setup()` →
  target declarations (`qt_add_executable`, `qt_add_library`, `qt_add_qml_module`) →
  `target_sources` / `target_link_libraries` / `target_include_directories` → install rules.
- Put one CMake argument per line indented for any call with more than two arguments.
  This matches the Qt project-template style emitted by Qt Creator.
- Comment only when the *why* is non-obvious — version-specific workarounds,
  deliberate deviations from the rules above, etc.

## Common-mistakes pre-flight

Before producing the final CMake output, mentally walk `references/common-mistakes.md`.
Every item in it is something mainstream LLMs emit by default. If the draft output trips any of
those items, fix it before responding.
