# Prompt Caching Strategy — Overflow

## Examples

These are hypothetical prices and counts, not provider quotes or measured hits.
Ten calls each contain a 10,000-token stable prefix, 2,000-token changing suffix
and 2,000 output tokens. Assume one prefix write and nine full prefix reads.

| Category | Tokens | Example rate per million | Cost |
| --- | ---: | ---: | ---: |
| Ordinary input | 20,000 | $3.00 | $0.0600 |
| Cache write | 10,000 | $3.75 | $0.0375 |
| Cache read | 90,000 | $0.30 | $0.0270 |
| Output | 20,000 | $15.00 | $0.3000 |
| Storage | 0 token-hours | $0.00 | $0.0000 |

Baseline: 120,000 input tokens at $3 plus the same output = **$0.6600**.
With caching: **$0.4245**, savings **$0.2355**. The write premium is included;
the $0.3000 output bill remains unchanged. An output-heavy workload has the same
absolute input savings under these assumptions, a smaller fraction of total cost.

If an explicit cache retains 10,000 tokens for two hours at a hypothetical
$1 per million-token-hour, add **$0.0200** storage. Actual cost becomes
**$0.4445**. Use the selected Gemini endpoint's prices for a real estimate.

For a one-off call, that prefix write costs $0.0375 rather than $0.0300 ordinary
input: **$0.0075 more**, with no read savings. For a 500-token prefix below a
selected model's documented minimum, treat the request as uncached; claiming
future hits without counters would overstate savings. Repeated expiry or changing
prefixes can also turn expected savings into higher cost.

## Verification Workflow

1. Capture eligible prefix size and model/platform requirements from current docs.
2. Run the offline calculator example and edge cases locally (no provider
   calls, no credentials) and check the arithmetic by hand.
3. If provider traffic is authorized, compare matched requests and aggregate
   actual cached-token counts, all input categories, output, storage, latency and
   realized cost by approved user/workspace. Record misses and rewrites too.
4. Report cached reads divided by total input tokens as a token hit rate; report
   request hit rate separately. Keep denominators and sampling period explicit.
5. If no traffic was measured, label hit rate, latency improvement and realized
   savings unmeasured. Offline arithmetic establishes no runtime cache behavior.

## Relationship to Other Skills

- **prompt-optimizer** improves prompt quality before optimizing reuse.
- **context-budget** identifies unnecessary context; caching still consumes it.
- **cost-aware-llm-pipeline** compares caching with routing, retries and other costs.
