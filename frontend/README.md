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
- `src/workbench/form-island.tsx` — mature form components sole
  authority (fe-suggest-a 片3): FormSelect / searchable select /
  FormSwitch / FormSegmented / FormDateTime / FormField on Radix UI
  Select+Switch+Tabs+Popover and cmdk (all MIT, direct dependencies).
  All 42 native `<select>` and hand-rolled switch/tablist surfaces were
  replaced and deleted; triggers keep caller classes/id/aria-label and
  the existing bridge single channel. Bundle size register: islands
  bundle 354,790 -> 490,175 bytes injected (+135,385, gzip
  113.64 -> 159.14 kB) for the Radix/cmdk core.
- `src/workbench/entry.ts` — bundle entry, exposes `JarvisIslandsBoot`.

Styling lives in the single `ui2-clean/index.html` stylesheet (JARVIS
tokens are the only visual authority). Components reuse existing classes
(`bot`, `msg`, `kindcard`, `avgrid`/`avopt`, `modal-foot`); there is no
component-local style block and no Tailwind.

## Build

```sh
npm run typecheck
npm run build:islands
npm run build:sw
```

`build:islands` bundles `src/workbench` with Vite and injects the bundle
between the `__JARVIS_ISLANDS_START__`/`__JARVIS_ISLANDS_END__` markers in
`ui2-clean/index.html`. Source of truth is `src/workbench`; never hand-edit
the injected bundle. After building, run
`python3 ../ui2-clean/sync-workbench.py` to sync the runtime copy.

`build:sw` bundles `src/sw.ts` (Workbox 7.4.1, MIT — sole PWA
caching/routing authority) into `../ui2-workbench/sw.js`, served at
`/ui2/sw.js` scope `/ui2/` and registered by the author source.
Precache revisions are shell content hashes; /v1 is NetworkOnly.
Never hand-edit the built `sw.js`. Re-run after editing
`ui2-clean/index.html` (the guard test fails on a stale revision).
