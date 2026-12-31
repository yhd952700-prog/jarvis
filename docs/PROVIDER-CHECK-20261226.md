# PROVIDER-CHECK 20261226

Scope: model-provider identity/config/capability/health/failover/
registration/adapter shapes. Provider-id canonicalization stays in
`provider_normalization`; pricing judgement stays in
`price_value`/`Pricing`; research-provider selection stays in
`research_value`; catalogue/visibility stays in `catalog_value`.

New sole shape authority: `src/common/provider_value.py`.

Defects fixed (probe-proven):
1. `provider_mode_for(["openai"])` read "real" (repr honesty);
   non-string type now reads "mock". Capability `"false"` rode as
   a truthy capability and garbage counts rode raw, in both
   `src/ai/providers.py` and the gateway adapter; now true-True
   flags and bounded counts with honest defaults.
2. `BaseProvider` list name/model rode raw, list api_key became
   the repr `"['sk-x']"` in the Authorization header, timeout
   NaN/negative rode and `"abc"` crashed, `max_retries=True` read
   1. Now identity/key/endpoint/timeout judged; garbage timeout
   reads not-configured, explicit small timeouts still honoured.
3. `provider_from_config` non-dict crashed AttributeError, list
   name rode, garbage timeout crashed or NaN rode. Now mapping
   required, fields judged, garbage timeout reads default.
4. Health registry: string/negative failure threshold rode, list
   key crashed unhashable, list hints crashed, list reason rode
   into snapshot/logs, state unbounded. Now threshold/key/reason/
   hints judged (`"false"` hints read False), states capped 1000.
   Circuit listeners accepted non-callables unbounded; now
   callable-only, capped. `set_provider("nope")` installed garbage
   as the global provider; now BaseProvider-only.
5. `FailoverProvider("abc")` split per character and crashed on
   char capabilities; non-provider items crashed later; bare-string
   labels split per character. Now list/tuple of BaseProvider
   capped 64, labels judged or derived, garbage health registry
   falls back to the process registry.
6. Registration fields unjudged: list model/credential rode into
   public views (`has_credential=True` for a list),
   `javascript:` base_url rode, garbage pricing crashed
   `public_dict`. Now garbage drops to None (unpriced/no
   credential/no endpoint). `estimate_cost` negative tokens read
   negative cost, string crashed, bool read 1; now strict
   non-negative int tokens, non-Pricing reads unpriced.
   `restore_registration` could restore another provider/Space's
   registration into a slot (cross-Space leak); now slot identity
   must match.
7. Adapter: list model_name rode, `set_health("false")` read
   healthy, MockAdapter bare-string messages crashed per
   character, list content crashed, `validate_request` accepted
   bare-string messages. Now judged throughout.

Residuals: stored bad config rows are read-judged, not rewritten.
(Unknown string provider types were tightened to "mock" by the
parallel vocabulary-check batch; this batch keeps that version.)
Unverified: CI terminal,
full conftest, resident old tree, real provider network.

## B residual (20261226, second dispatch)
Original batch already merged (5788bc787); residual sweep of
model_discovery/model_config found repr-riding: parse_models
returned "['x']"/"123" model names, _auth_headers put repr key in
Authorization, fetch crashed on list api_key/base_url and str
timeout, vendor_for returned "['openai']", normalize_api_key
returned repr key, mask_secret masked a list. All now judged via
provider_value (model_or_none/api_key_or_empty/base_url_or_none/
timeout_or_none) or refused; outdated adapter guard updated to
mock_value's stricter ValueError contract. Guards: 6 red -> 11
passed with original guards (--noconftest, CI terminal pending).

## C residual (20261226, third dispatch)

A (5788bc787) + B (3b743c2ef) already merged; residual sweep of
provider metrics / local provider config / voice provider selection.
Probe-proven defects, all judged via `provider_value` (extended:
provider/timestamp/latency/database-url-display):

1. Metrics record: container provider/model/timestamp crashed sqlite
   binding, empty/CRLF provider stored, NaN latency became SQL NULL
   (IntegrityError), inf/negative/text/bool latency stored and read
   back raw, non-metric crashed AttributeError. Now human ValueError,
   nothing stored. `list_recent(limit=-1)` read as SQLite unlimited,
   container/float/huge limits crashed; now limit_value clamp
   [0,1000], garbage reads default. Stored bad rows (repr provider,
   text latency, success_rate 7.5, inf latency) echoed raw; now
   skipped. Container/int database_url crashed AttributeError and
   scheme errors could echo garbage; now ValueError with scheme
   label only. Metrics app health/ready echoed database_url with
   query secrets; now display-redacted. App record_metric float()
   coercion crashed TypeError / read bool as 1; repository judges.
   persist_sample leaked its connection; now closed.
2. `ProviderConfig` list name/api_key rode raw (key repr could reach
   a header); `ProviderNotConfiguredError` container message/provider
   rode as repr. Now judged via provider_value.
3. Voice: `configured_provider(container)` crashed .upper(), unknown
   kinds now fail closed to local; `estimate_tts_cost_usd(container
   model)` crashed .strip() and garbage model must not read as the
   cheaper tts-1 (unknown + conservative fallback price);
   `_normalize_space_id(container)` rode as a repr spend bucket and
   garbage must not merge into the global ledger (ValueError).

Guards: 6 red -> 6 green, with A+B guards 17 passed
(--noconftest, CI terminal pending).
Residuals: stored bad metric rows skipped on read, not rewritten
(deleting data needs Hughes approval). Unverified: CI terminal,
full conftest, resident old tree, real provider/account.
