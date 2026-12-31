---
name: google-publisher-tag-migrate-to-setconfig
description: "Replace deprecated Google Publisher Tag (GPT) setters and getters on `googletag.pubads()` and `googletag.Slot` with `setConfig()` and `getConfig()` without changing ad request behavior. This skill is "
version: 1.0.0
author: Google
license: Apache-2.0
source_tier: third_party
category: ads
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "google/skills"
  upstream_snapshot: "2026-12-30"
  upstream_commit: "a1997c6750fd9130f05c22ec68b7e0afff743cf4"
  upstream_path: skills/ads/google-publisher-tag-migrate-to-setconfig/SKILL.md
  extraction: 'docs only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Migrate Google Publisher Tag configuration to setConfig and getConfig

Replace deprecated Google Publisher Tag (GPT) setters and getters on
`googletag.pubads()` and `googletag.Slot` with `setConfig()` and `getConfig()`
without changing ad request behavior. This skill is the complete reference for
GPT `setConfig` and `getConfig` mappings and validation rules, so you don't
need to search the web.

## Workflow

Batch edits per file and validate once at the end.

-   [ ] **1. Update TypeScript types in TypeScript projects.** Update
    `@types/google-publisher-tag` to the latest release in `package.json`, and
    update local `googletag` or `Slot` interfaces to declare `setConfig` and
    `getConfig`. Run a package-manager install only if `node_modules` already
    exists, because sandboxed environments are often offline.
-   [ ] **2. Inventory GPT calls in a single pass.** Read named files directly.
    For a directory, search for `googletag` to find entry points, then follow
    where `Slot` and `PubAdsService` objects are passed. Sort what you find into
    deprecated setters and getters, existing `setConfig` calls whose keys must
    be preserved, [privacy and removed APIs](#privacy-and-removed-apis), and
    [APIs to keep unchanged](#apis-to-keep-unchanged).
-   [ ] **3. Migrate page-level setters.** Use the
    [page-level setters](#page-level-setters) and
    [privacy and removed APIs](#privacy-and-removed-apis) tables with the
    [migration rules](#migration-rules).
-   [ ] **4. Migrate slot-level setters.** Use the
    [slot-level setters](#slot-level-setters) table with the
    [migration rules](#migration-rules).
-   [ ] **5. Migrate getters and feature checks.** Use the
    [page-level getters](#page-level-getters) and
    [slot-level getters](#slot-level-getters) tables. Remove legacy fallback
    branches and change feature checks to test for `getConfig`.
-   [ ] **6. Validate.**
    -   If `node_modules` exists, run the project's existing checks. For
        standalone files without a test suite, run `node --check {file_path}`
        and review your diff instead of writing ad-hoc test scripts.
    -   When browser or E2E tests run live `gpt.js`, read the console output.
        Invalid `setConfig` and `getConfig` properties don't throw. GPT logs a
        warning and ignores them.
    -   If a check fails or logs GPT console warnings, fix the code and run it
        again.

## Migration rules

### Page settings: one call on googletag

Page-level `setConfig` and `getConfig` exist only on `googletag`.
`PubAdsService` has no `setConfig`, so `googletag.pubads().setConfig()` throws a
`TypeError`, including through an alias such as
`const pubadsService = googletag.pubads()`.

-   Merge page settings from the same `googletag.cmd.push` callback or function
    into one `googletag.setConfig()` call before `googletag.enableServices()`,
    even when other calls such as `defineSlot` sit between them.
-   Don't merge across separate `<script>` tags, or across `cmd.push` blocks
    split by async header-bidding calls. They run at different times.
-   Replace detached method references too, such as
    `const clear = pubads.clearTargeting` or
    `labels.forEach(pubads.setCategoryExclusion)`.

```js
// Before
googletag.cmd.push(() => {
  const pubads = googletag.pubads();
  pubads.enableSingleRequest();
  googletag.defineSlot('/1234/banner', [728, 90], 'banner')
      ?.addService(pubads);
  pubads.collapseEmptyDivs();
  ['politics', 'gambling'].forEach(pubads.setCategoryExclusion);
  googletag.enableServices();
});

// After
googletag.cmd.push(() => {
  googletag.setConfig({
    singleRequest: true,
    collapseDiv: 'ON_NO_FILL',
    categoryExclusion: ['politics', 'gambling'],
  });
  googletag.defineSlot('/1234/banner', [728, 90], 'banner')
      ?.addService(googletag.pubads());
  googletag.enableServices();
});
```

### Merging and clearing collections

Separate `setConfig` calls update collection settings instead of replacing them:

Setting                          | Separate calls                                  | Clear one entry   | Clear everything
:------------------------------- | :---------------------------------------------- | :---------------- | :---------------
`targeting`, `adsenseAttributes` | Merge keys                                      | `{ [key]: null }` | `null`
`categoryExclusion`              | Append unique non-empty labels; `[]` is a no-op | Not supported     | `null`

-   Merge adjacent `setCategoryExclusion` calls or loops into one array.
-   When legacy code clears and then re-adds, clear with `null` in its own call
    first. Otherwise stale keys and labels survive. This applies to
    `clearTargeting()` followed by `setTargeting()` or
    `updateTargetingFromMap()`, and to `clearCategoryExclusions()` followed by
    `setCategoryExclusion()`.

```js
// Before
slot.clearTargeting();
slot.updateTargetingFromMap({ pos: 'top', section: 'news' });
slot.clearCategoryExclusions();
labels.forEach((label) => slot.setCategoryExclusion(label));

// After
slot.setConfig({ targeting: null });
slot.setConfig({ targeting: { pos: 'top', section: 'news' } });
slot.setConfig({ categoryExclusion: null });
if (labels.length > 0) {
  slot.setConfig({ categoryExclusion: labels });
}
```

### SafeFrame and video ads

Merge related legacy calls on the same page or slot into one sub-object.

-   `setForceSafeFrame()` and `setSafeFrameConfig()` become one `safeFrame`
    object. Drop `useUniqueDomain`, which GPT ignores. Drop `sandbox: false`,
    because `sandbox` accepts only `true` or `null`.
-   `enableVideoAds()` and `setVideoContent()` become one `videoAds` object.
    Always include `enableVideoAds: true`, even for a standalone
    `setVideoContent()` call, because `VideoAdsConfig` requires it.

```js
// Before
pubads.setForceSafeFrame(true);
pubads.setSafeFrameConfig({
  allowOverlayExpansion: false,
  useUniqueDomain: true,
  sandbox: false,
});
pubads.setVideoContent('content-id', 'cms-id');

// After
googletag.setConfig({
  safeFrame: { forceSafeFrame: true, allowOverlayExpansion: false },
  videoAds: {
    enableVideoAds: true,
    videoContentId: 'content-id',
    videoCmsId: 'cms-id',
  },
});
```

### Collapsing empty divs

The legacy boolean means different things at page and slot level:

-   Page-level `collapseEmptyDivs(false)` still collapses on no fill, so it maps
    to `'ON_NO_FILL'`, never `'DISABLED'`.
-   Slot-level `setCollapseEmptyDiv(false)` turns collapsing off, so it maps to
    `'DISABLED'`.

The setter tables list every form. When a slot call is conditional, keep the
condition and don't add an `else` branch that sets `'DISABLED'`. The slot then
inherits the page setting:

```js
// Before
if (collapseBeforeFetch) slot.setCollapseEmptyDiv(true, true);

// After: no 'DISABLED' fallback branch
if (collapseBeforeFetch) slot.setConfig({ collapseDiv: 'BEFORE_FETCH' });
```

### Lazy loading

`setConfig` rejects top-level properties set to `undefined`, and legacy
lazy-load configs used `-1` to mean "unset".

-   In wrappers where `config` may be `undefined`, default it to `{}`.
-   In wrappers where `config` is `null`, keep it `null` to clear the lazy-load
    setting.
