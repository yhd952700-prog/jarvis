# Patrol jmespath real-run 2026-12-29 (takeover21)

- Library: jmespath 1.1.0, MIT (LICENSE original read in wheel, Copyright (c) 2013 Amazon.com, Inc. or its affiliates)
- Single exit: `src/common/json_query.py` `query_json`, fail-closed None, expression cap, JSON-like document/result only
- Direction check: no jmespath direct dep/exit and no JMESPath evaluation in src before (transitive in uv.lock only); glom nested_extract stays nested-extraction authority, no dual authority; orjson/cachetools already authority rejected dual
- Real-run: isolated venv install 1.1.0, filter/projection/function queries verified, malformed expression raises upstream and is caught fail-closed
- Lock same-batch: uv.lock + requirements.txt regenerated, jmespath direct
- OWED half-finished not repaid: daily entry not wired, SBOM regen owed, CI terminal/full conftest/Windows/Hughes visual unverified
