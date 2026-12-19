# JARVIS frontend — workbench islands

Sole frontend component layer for the JARVIS 2.0 workbench. The old
standalone component library (duplicate chat/roster/task/settings
components, Tailwind style authority, unused hooks) was deleted under
Hughes's no-patch/no-overlap rule; it had no consumer and no backend
connection.

## Layout

- `src/workbench/islands.tsx` — employee roster + chat message list.
  Renders structured snapshots from the adapter/store bridge and emits
  intents; it holds no business state and no HTML-string channel.
- `src/workbench/create-island.tsx` — create-Bot form (name, one-line
  duty, mascot family), live through the backend creation-drafts
  contract via the bridge.
- `src/workbench/markdown-stream-blocks.ts`,
  `src/workbench/transcript-follow.ts` — OpenMausBot streaming/follow
  logic transplanted as source (Apache-2.0, attribution in file headers).
- `src/workbench/entry.ts` — bundle entry, exposes `JarvisIslandsBoot`.

Styling lives in the single `ui2-clean/index.html` stylesheet (JARVIS
tokens are the only visual authority). Components reuse existing classes
(`bot`, `msg`, `kindcard`, `avgrid`/`avopt`, `modal-foot`); there is no
component-local style block and no Tailwind.

## Build

```sh
npm run typecheck
npm run build:islands
```

`build:islands` bundles `src/workbench` with Vite and injects the bundle
between the `__JARVIS_ISLANDS_START__`/`__JARVIS_ISLANDS_END__` markers in
`ui2-clean/index.html`. Source of truth is `src/workbench`; never hand-edit
the injected bundle. After building, run
`python3 ../ui2-clean/sync-workbench.py` to sync the runtime copy.
