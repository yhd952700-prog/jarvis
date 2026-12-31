---
name: adobe-after-effects-scripting
description: "Automate Adobe After Effects and write, edit, debug or review its scripts and expressions. Covers ExtendScript (.jsx, .jsxbin) and its ECMAScript 3 limits, the object model (app, project, items, folde"
version: 1.0.0
author: GitHub, Inc.
license: MIT
source_tier: third_party
category: creation
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "github/awesome-copilot"
  upstream_commit: 1ce755abcc76d8139848ccb1b6a5f4674e8b09bc
  upstream_path: skills/adobe-after-effects-scripting/SKILL.md
  extraction: 'SKILL.md + references/*.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

> **Jarvis gate:** Draft/review only; external sends, publishing, spend and account/cloud changes Hughes-approved, keys via vault never printed, no invented data.

# Adobe After Effects Scripting

Write the scripts After Effects runs, and the expressions it evaluates, so they
work the first time on the version that is installed.

## Scope

| This skill | adobe-after-effects-integrations |
| --- | --- |
| ExtendScript `.jsx` and `.jsxbin` that After Effects runs | CEP and UXP panels, and how they call into After Effects |
| The object model: project, items, layers, properties, render queue | C++ effect, AEGP and AEIO plugins built on the SDK |
| ScriptUI panels in the `ScriptUI Panels` folder | MCP servers and other bridges that drive After Effects from another process |
| `AfterFX.exe -r` and `-s`, AppleScript `DoScriptFile`, `aerender` | Packaging, signing and installing extensions and plugins |
| Expressions, and scripts that write them | |

An MCP server's tools belong to the integrations skill. The ExtendScript those
tools send into After Effects belongs here.

## Before writing a script

1. **Know the version.** `app.version` is a string, so compare it with
   `parseFloat(app.version)`. Since After Effects 2022 the major version
   matches the year: 2026 is 26.x. Every attribute in the scripting guide
   lists the version that added it; check before using anything recent.
2. **Know how it will run.** By hand from `File > Scripts > Run Script File`,
   as a docked panel, at startup, or unattended from the command line. An
   unattended script must never open a dialog: a modal dialog blocks every
   script after it.
3. **Know what it touches.** Writing, renaming or removing files, creating
   folders, and using `Socket` need the preference **Allow Scripts To Write
   Files And Access Network** (see [Running scripts](#running-scripts));
   reading a file does not. Without it those calls throw, but `open("w")`
   still empties the file: [check it first](references/object-model.md#file-and-folder).
4. **Write ES3**, or compile down to it (see [The language](#the-language)).

## The language

ExtendScript implements ECMAScript 3 plus E4X. It is not the JavaScript engine
expressions use.

- **Not available:** `let`, `const`, arrow functions, template literals,
  classes, default parameters, destructuring, `Array.prototype.forEach`,
  `map`, `filter` and `indexOf`, `Object.keys`, `String.prototype.trim`.
  Write `var` and plain `for` loops.
- **No `JSON` object.** ExtendScript has never had one natively. A `JSON` you
  happen to find was polyfilled by something else (the Libraries panel does
  this) and can vanish. Bring `json2.js` with `#include` or `$.evalFile`, or
  use `extendscript-es5-shim`.
- **One global namespace** is shared by every script for the whole session.
  Wrap each script in a function, and give any global you mean to keep a
  name nothing else will use.
- **Files** are UTF-8 `.jsx`. `#include "lib.jsxinc"` (or `//@include`) and
  `#includepath` pull in other files; a missing include is a run-time error.
  `$.evalFile(path[, timeout])` runs another file. `.jsxbin` is a compiled
  form that "may not be usable with all of the scripting integration
  features".
- `$.os` names the operating system; `system.osName` is blank on Windows.
- Use `generateRandomNumber()` rather than `Math.random()` for values a
  script sets.

## The object model

```text
app
 └ project                       always present; project.file is null until saved
    ├ item(i), numItems          1-based: CompItem, FootageItem, FolderItem
    ├ activeItem                 the item selected in the Project panel, or null
    ├ rootFolder
    └ renderQueue                item(i) → RenderQueueItem → outputModule(i)
CompItem
 ├ layer(i), numLayers           1-based; layer(1) is the top of the stack
 └ width, height, duration, frameRate, frameDuration, workAreaStart, workAreaDuration
Layer, AVLayer, TextLayer, ...
 └ property(matchName)           PropertyGroup → ... → Property
```

- **Collections start at 1.** `RenderQueue.item` is documented as
  `[0..numItems]`; treat it as 1-based like every other collection. Remove
  items while counting down, not up.
- **`instanceof` matches only the most specific class.** A text layer is
  `instanceof TextLayer` but not `instanceof AVLayer`. `item instanceof
  CompItem` is the usual test before treating `activeItem` as a comp.
- **Reach properties by match name**, never by display name, which changes
  with the language After Effects runs in:
  `layer.property("ADBE Transform Group").property("ADBE Position")`.
- **Time is in seconds.** A frame is `frame * comp.frameDuration`.
- **Units:** Position and Anchor Point in pixels, `[x, y]` on a 2D layer and
  `[x, y, z]` on a 3D one; Scale in percent per axis; Rotation in degrees;
  Opacity 0 to 100; colours from 0 to 1.
- **Colours:** a colour property (`PropertyValueType.COLOR`: shape fills and
  strokes, Color Control, effect colours) holds `[r, g, b, a]`. `setValue`
  also accepts `[r, g, b]` there (alpha becomes 1), but an expression on it
  must return four values ("expression result must be of dimension 4, not
  3"). `addSolid` and `TextDocument.fillColor` take `[r, g, b]`.
- **`setValue` throws on a property that has keyframes.** Use
  `setValueAtTime` or `setValuesAtTimes` there.
- **Adding to an indexed group invalidates references into it.** After
  `addProperty` on `"ADBE Effect Parade"`, every effect or parameter you
  already held is stale. Keep `propertyIndex` values and fetch again.

Signatures, ranges and match names are in
[references/object-model.md](references/object-model.md).

## Patterns

All examples are ES3 and use placeholder names.

### Undo group and errors

```jsx
(function acmeBuildDemo() {
    app.beginUndoGroup("Acme: Build Demo");
    try {
        buildDemo();
    } catch (err) {
        alert("Build Demo failed on line " + err.line + ": " + err.message);
    } finally {
        app.endUndoGroup();
    }
})();
```

`endUndoGroup()` without a matching `beginUndoGroup()` is an error, so keep
the pair in `try` and `finally`. An unattended script logs instead of calling
`alert`.

### Find or create

```jsx
function findItem(name, type) {
    for (var i = 1; i <= app.project.numItems; i++) {
        var item = app.project.item(i);
        if (item.name === name && (!type || item instanceof type)) {
            return item;
        }
    }
    return null;
}

function findOrCreateFolder(name) {
    return findItem(name, FolderItem) || app.project.items.addFolder(name);
}
```

### Build a composition from footage

```jsx
function buildDemo() {
    var file = new File("~/Desktop/sample-clip.mov");
    if (!file.exists) {
        throw new Error("Footage not found: " + file.fsName);
    }
    var footage = app.project.importFile(new ImportOptions(file));
    footage.parentFolder = findOrCreateFolder("Source Footage");

    /* name, width, height, pixel aspect, duration (s), frame rate */
    var comp = app.project.items.addComp("Demo Comp", 1080, 1080, 1, 10, 30);
    var layer = comp.layers.add(footage);
    centerLayer(comp, layer);
    return comp;
}
```

### Center or align a layer

```jsx
/* Set x and y on the pre-expression value at `time`, so a 3D layer keeps its z. */
function setXY(prop, x, y, time) {
    var value = prop.valueAtTime(time, true);
    value[0] = x;
    value[1] = y;
    prop.setValue(value);
}

/* setValue throws on a keyframed property, and on Position once its
   dimensions are separated; a parented layer's Position is in its parent's
   space, and an enabled expression overrides the value set. The helpers
   leave all of these layers alone. */
function canSetTransform(layer) {
    var transform = layer.property("ADBE Transform Group");
    var position = transform.property("ADBE Position");
    return !layer.parent && transform.property("ADBE Anchor Point").numKeys === 0 &&
        !transform.property("ADBE Anchor Point").expressionEnabled &&
        position.numKeys === 0 && !position.expressionEnabled && !position.dimensionsSeparated;
}

/* Centers the anchor on the layer's bounds at `time` and 

> Continued in references/overflow.md.
