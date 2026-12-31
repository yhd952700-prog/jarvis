-   Replace `-1` with `null` in `fetchMarginPercent`, `renderMarginPercent`, and
    `mobileScaling` directly at call sites instead of adding a runtime helper.

```js
// Before
googletag.pubads().enableLazyLoad({
  fetchMarginPercent: 300,
  renderMarginPercent: -1,
});
googletag.pubads().enableLazyLoad(config);

// After
googletag.setConfig({
  lazyLoad: {
    fetchMarginPercent: 300,
    renderMarginPercent: null,
  },
});
googletag.setConfig({ lazyLoad: config === undefined ? {} : config });
```

### Dynamic targeting

`setConfig` validates `targeting` as
`Record<string, string | string[] | null> | null`. It rejects empty or
whitespace keys, `undefined`, numbers, booleans, and nested arrays.

`null` also changes meaning. Legacy `setTargeting(key, null)` was ignored, but
`{ [key]: null }` deletes the key, and `String(null)` sends `'null'`.

When `slot.updateTargetingFromMap(map)` receives a map that already holds valid
`string`, `string[]`, or `null` values, pass it straight to
`slot.setConfig({ targeting: map })`. Don't wrap it in a sanitizer. Maps that
the caller builds and controls fit this case, such as header-bidding targeting
maps and `{ [key]: null }` maps that reset keys on purpose.

```js
// Before
slot.updateTargetingFromMap(bidTargeting);
slot.updateTargetingFromMap({ pos: null, section: null });

// After
slot.setConfig({ targeting: bidTargeting });
slot.setConfig({ targeting: { pos: null, section: null } });
```

Sanitize only when the source can hold numbers, booleans, `undefined`, or
nested arrays. That usually means `setTargeting()` calls with variable keys or
values, including loops over `Object.entries` or `Object.keys`. Build a clean
object instead of passing the source through:

```ts
// Before
for (const [key, value] of Object.entries(params)) {
  googletag.pubads().setTargeting(key, value);
}

// After
const targeting: Record<string, string | string[]> = {};
for (const [key, value] of Object.entries(params)) {
  if (!key.trim() || value == null) continue; // Skip, don't delete.
  if (Array.isArray(value)) {
    const values = value.flat(Infinity).filter((v) => v != null).map(String);
    if (values.length > 0) targeting[key] = values;
  } else {
    targeting[key] = String(value);
  }
}
if (Object.keys(targeting).length > 0) {
  googletag.setConfig({ targeting });
}
```

To clean an untyped `updateTargetingFromMap` map, use the same loop, but copy
explicit `null` values through unchanged instead of skipping them. That way,
intentional resets still delete their keys.

### Reading settings with getConfig

-   `googletag.getConfig()` supports `adsenseAttributes`, `disableInitialLoad`,
    and `targeting`. `slot.getConfig()` supports `adsenseAttributes`,
    `categoryExclusion`, and `targeting`. Every other setting is write-only.
-   `getConfig()` returns a deeply frozen object keyed by setting name, never a
    flat map, so don't mutate it. `getConfig('targeting')` returns
    `{ targeting: { ... } }`, which replaces loops over `getTargetingKeys()`
    and `getTargeting(key)`.
-   Legacy `getTargeting(key)` always returned `string[]`, or `[]` when unset.
    `getConfig('targeting').targeting?.[key]` is typed as
    `string | string[] | null | undefined`, so normalize it before calling array
    methods such as `.includes()`, `.map()`, or `.length`:

```ts
function toArray(value: string | string[] | null | undefined): string[] {
  if (Array.isArray(value)) return value;
  return value == null ? [] : [value];
}

const sections = toArray(slot.getConfig('targeting').targeting?.['section']);
```

### Slot null checks and existing config

-   `defineSlot()` and `defineOutOfPageSlot()` return `Slot | null`. Check the
    slot before calling `slot.setConfig()`.
-   Keep the keys of existing `setConfig()` calls when merging in new settings.
-   Rename deprecated `adYield` to `threadYield` if it appears in
    `googletag.setConfig()`.

## Page-level mapping

Use these tables to replace deprecated `googletag.pubads()` setters and getters
with `googletag.setConfig()` and `googletag.getConfig()`.

```ts
googletag.setConfig(config: googletag.config.PageSettingsConfig): void;
googletag.getConfig(keys: string | string[]): Readonly<
  Pick<
    googletag.config.PageSettingsConfig,
    'adsenseAttributes' | 'disableInitialLoad' | 'targeting'
  >
>;
```

### Page-level setters

Feature                            | Legacy `googletag.pubads()` call                    | Replacement
:--------------------------------- | :-------------------------------------------------- | :----------
AdSense attributes                 | `set(key, value)`                                   | `googletag.setConfig({ adsenseAttributes: { [key]: value } })`
Category exclusion (add)           | `setCategoryExclusion(label)`                       | `googletag.setConfig({ categoryExclusion: [label] })`
Category exclusion (clear)         | `clearCategoryExclusions()`                         | `googletag.setConfig({ categoryExclusion: null })`
Centering                          | `setCentering(isCentered)`                          | `googletag.setConfig({ centering: isCentered })`
Collapse empty divs (on no fill)   | `collapseEmptyDivs()` or `collapseEmptyDivs(false)` | `googletag.setConfig({ collapseDiv: 'ON_NO_FILL' })`
Collapse empty divs (before fetch) | `collapseEmptyDivs(true)`                           | `googletag.setConfig({ collapseDiv: 'BEFORE_FETCH' })`
Initial load                       | `disableInitialLoad()`                              | `googletag.setConfig({ disableInitialLoad: true })`
Single Request Architecture        | `enableSingleRequest()`                             | `googletag.setConfig({ singleRequest: true })`
Lazy loading (defaults)            | `enableLazyLoad()`                                  | `googletag.setConfig({ lazyLoad: {} })`
Lazy loading (custom)              | `enableLazyLoad(config)`                            | `googletag.setConfig({ lazyLoad: config === undefined ? {} : config })`
Geographic location                | `setLocation(address)`                              | `googletag.setConfig({ location: address })`
SafeFrame (force)                  | `setForceSafeFrame(force)`                          | `googletag.setConfig({ safeFrame: { forceSafeFrame: force } })`
SafeFrame (config)                 | `setSafeFrameConfig(config)`                        | `googletag.setConfig({ safeFrame: config })`
Targeting (set)                    | `setTargeting(key, value)`                          | `googletag.setConfig({ targeting: { [key]: value } })`
Targeting (clear one key)          | `clearTargeting(key)`                               | `googletag.setConfig({ targeting: { [key]: null } })`
Targeting (clear all)              | `clearTargeting()`                                  | `googletag.setConfig({ targeting: null })`
Video ads (enable)                 | `enableVideoAds()`                                  | `googletag.setConfig({ videoAds: { enableVideoAds: true } })`
Video ads (content)                | `setVideoContent(contentId, cmsId)`                 | `googletag.setConfig({ videoAds: { enableVideoAds: true, videoContentId: contentId, videoCmsId: cmsId } })`

### Page-level getters

`toArray()` is defined in
[Reading settings with getConfig](#reading-settings-with-getconfig).

Legacy `googletag.pubads()` call | Replacement
:------------------------------- | :----------
`get(key)`                       | `googletag.getConfig('adsenseAttributes').adsenseAttributes?.[key] ?? null`
`getAttributeKeys()`             | `Object.keys(googletag.getConfig('adsenseAttributes').adsenseAttributes ?? {})`
`isInitialLoadDisabled()`        | `Boolean(googletag.getConfig('disableInitialLoad').disableInitialLoad)`
`getTargeting(key)`              | `toArray(googletag.getConfig('targeting').targeting?.[key])`
`getTargetingKeys()`             | `Object.keys(googletag.getConfig('targeting').targeting ?? {})`

## Slot-level mapping

Use these tables to replace deprecated `googletag.Slot` setters and getters with
`slot.setConfig()` and `slot.getConfig()`.

```ts
slot.setConfig(config: googletag.config.SlotSettingsConfig): googletag.Slot;
slot.getConfig(keys: string | string[]): Readonly<
  Pick<
    googletag.config.SlotSettingsConfig,
    'adsenseAttributes' | 'categoryExclusion' | 'targeting'
  >
>;
```

### Slot-level setters

Feature                           | Legacy `Slot` call                                                           | Replacement
:-------------------------------- | :--------------------------------------------------------------------------- | :----------
AdSense attributes                | `slot.set(key, value)`                                                       | `slot.setConfig({ adsenseAttributes: { [key]: value } })`
Category exclusion (add)          | `slot.setCategoryExclusion(label)`                                           | `slot.setConfig({ categoryExclusion: [label] })`
Category exclusion (clear)        | `slot.clearCategoryExclusions()`                                             | `slot.setConfig({ categoryExclusion: null })`
Click URL (non-SRA only)          | `slot.setClickUrl(url)`                                                      | `slot.setConfig({ clickUrl: url })`
Collapse empty div (disabled)     | `slot.setCollapseEmptyDiv(false)` or `slot.setCollapseEmptyDiv(false, true)` | `slot.setConfig({ collapseDiv: 'DISABLED' })`
Collapse empty div (on no fill)   | `slot.setCollapseEmptyDiv(true)` or `slot.setCollapseEmptyDiv(true, false)`  | `slot.setConfig({ collapseDiv: 'ON_NO_FILL' })`
Collapse empty div (before fetch) | `slot.setCollapseEmptyDiv(true, true)`                                       | `slot.setConfig({ collapseDiv: 'BEFORE_FETCH' })`
SafeFrame (force)                 | `slot.setForceSafeFrame(force)`                                              | `slot.setConfig({ safeFrame: { forceSafeFrame: force } })`
SafeFrame (config)                | `slot.setSafeFrameConfig(config)`                                            | `slot.setConfig({ safeFrame: config })`
Targeting (set)                   | `slot.setTargeting(key, value)`                                              | `slot.setConfig({ targeting: { [key]: value } })`
Targeting (bulk map)              | `slot.updateTargetingFromMap(map)`                                           | `slot.setConfig({ targeting: map })`
Targeting (clear one key)         | `slot.clearTargeting(key)`                                                   | `slot.setConfig({ targeting: { [key]: null } })`
Targeting (clear all)             | `slot.clearTargeting()`                                                      | `slot.setConfig({ targeting: null })`

### Slot-level getters

Legacy `Slot` call             | Replacement
:----------------------------- | :----------
`slot.get(key)`                | `slot.getConfig('adsenseAttributes').adsenseAttributes?.[key] ?? null`
`slot.getAttributeKeys()`      | `Object.keys(slot.getConfig('adsenseAttributes').adsenseAttributes ?? {})`
`slot.getCategoryExclusions()` | `slot.getConfig('categoryExclusion').categoryExclusion ?? []`
`slot.getTargeting(key)`       | `toArray(slot.getConfig('targeting').targeting?.[key])`
`slot.getTargetingKeys()`      | `Object.keys(slot.getConfig('targeting').targeting ?? {})`
`slot.getTargetingMap()`       | `slot.getConfig('targeting').targeting ?? {}`

## Privacy and removed APIs

Move legacy privacy setters to `googletag.pubads().setPrivacySettings()`, never
to `setConfig()`. Delete calls that GPT has removed.

Legacy `googletag.pubads()` call            | Replacement
:------------------------------------------ | :----------
`setRequestNonPersonalizedAds(0 \| 1)`      | `googletag.pubads().setPrivacySettings({ nonPersonalizedAds: true \| false })`
`setTagForChildDirectedTreatment(0 \| 1)`   | `googletag.pubads().setPrivacySettings({ childDirectedTreatment: true \| false })`
`clearTagForChildDirectedTreatment()`       | `googletag.pubads().setPrivacySettings({ childDirectedTreatment: null })`
`setTagForUnderAgeOfConsent(0 \| 1 \| -1)`  | `googletag.pubads().setPrivacySettings({ underAgeOfConsent: true \| false \| null })`
`setCookieOptions(options)`                 | Removed from GPT. Delete the call without setting `cookieOptions` in `setConfig` or `setPrivacySettings`.
`setLocation(latitude, longitude, radius?)` | Removed from GPT. Delete the call. `location` accepts only an address string, such as `'10001,US'`, or `null`.

Numeric flags map `1` to `true`, `0` to `false`, and `-1` or a missing value to
`null`. `nonPersonalizedAds` accepts only a boolean, so use `Boolean(value)`.
For wrappers that forward a numeric flag:

```js
function toPrivacyFlag(value) {
  if (value === 1) return true;
  if (value === 0) return false;
  return null; // -1 or omitted
}

// Before: googletag.pubads().setTagForUnderAgeOfConsent(value);
googletag.pubads().setPrivacySettings({
  underAgeOfConsent: toPrivacyFlag(value),
});
```

## APIs to keep unchanged

Migrate only the deprecated methods listed in the mapping tables above. Leave
all other GPT and third-party calls unchanged, especially these common
look-alikes:

-   `googletag.pubads().setPrivacySettings(...)`: Keep on `googletag.pubads()`.
    `googletag.setConfig({ privacyTreatments })` doesn't replace it.
-   `googletag.pubads().setPublisherProvidedId(ppid)`: Keep on
    `googletag.pubads()`. Don't move it to `googletag.setConfig()`.
-   `googletag.setAdIframeTitle(title)`: Keep on `googletag`.
-   Third-party header bidding and non-GPT helpers: Leave calls such as
    `pbjs.setConfig()` and `apstag.fetchBids()` untouched, even when called
    through an alias.
