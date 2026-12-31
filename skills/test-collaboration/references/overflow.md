# Overflow

## 4. Drive Cross-Boundary Tests from One Contract

When clients and providers develop independently, use the same contract as test input instead of maintaining separate field definitions:

1. Locate the machine-readable contract and record its path and verifiable version, commit, or hash. Do not copy its field table into the test registry.
2. Use one TEST-ID to connect four evidence layers:
   - contract: schema lint or format validation;
   - consumer: generated or contract-validated types, mocks, fixtures, and consumer tests;
   - provider: validate the actual serialized response/message, not only internal DTOs or types;
   - integration: at least one real cross-boundary path, or an explicit recorded gap.
3. Record the actual command, exit code, and evidence location for each layer. Generated types or mocks that are stale or inconsistent with the contract cannot be marked covered.
4. Change the single contract source first, then regenerate consumer assets and rerun provider and integration tests.
5. If no machine-verifiable contract exists, mark the boundary `missing` or `unverifiable` and state the current evidence. Separate green client and server tests do not prove compatibility.

Contract tests prove both sides obey one interface boundary. E2E proves the real business path works. Neither replaces the other.

## 5. Review Test Evidence

Before marking a TEST-ID `covered`, confirm:

1. the test file exists;
2. assertions verify behavior rather than only “called” or HTTP 200;
3. the command runs with exit code 0;
4. the test belongs to the standard runner or a clearly named specialized group;
5. the evidence matches the TEST-ID input, expected behavior, and boundary.
6. the evidence meets the target project's documented coverage and verification gates. Record the metric, measured scope and threshold where coverage is applicable; do not impose one percentage on unit, integration and E2E layers or substitute coverage for behavioral evidence. If a required gate is unmet or unmeasured, leave the TEST-ID `unverified`.

A registry assessment indexes verification evidence. It never grants canonical ECC Task, Completion or Integration authority, and never overrides the project's delivery policy.

Files, test counts, and green CI alone do not prove required rules are covered.

Delivery closeout also confirms active Specs/Issues have explicit success criteria; critical criteria link to TEST-IDs or reviewable manual exits; evidence checks the expected behavior; and significant standard or outcome changes were appended to project history.

## Test Design Discipline

- Prefer one discoverable standard test command; isolate slow, networked, and expensive E2E tests in clearly named groups.
- State which E2E components are real and which external systems are faked, including why.
- Use the actual incident input, path, and boundary in defect regression tests.
- Assert relationships and invariants rather than fragile snapshots, fixed enum counts, or version literals.
- Reuse existing fixtures and fakes for common boundaries.
- For critical rules, cover the normal case and a rejection/boundary case, especially permissions, security, configuration propagation, and file/network paths.
- Prefer real imports and temporary-directory integration evidence for parsers, configuration propagation, security boundaries, remote backends, and file/network I/O.
- Consumer types/mocks, provider verification, and integration tests must reference one contract source.
- Provider contract tests inspect the actual serialized shape: names, types, nullability, enums, errors, and large identifiers.
- Adopt the discipline, not another project's infrastructure scale.

## Output

When creating or updating a test-registry artifact, adapt `templates/TESTS.example.md` while preserving the repository's location and naming. Report:

1. standard test entry points and asset overview;
2. counts of required, missing, possibly duplicate, and possibly stale assets;
3. TEST-IDs added or changed;
4. commands actually run, exit codes, and unverified items;
5. only the highest-priority next test actions.

Inventory tasks modify governance documentation only by default. Do not change production code, delete tests, or silently implement missing behavior without separate authorization.
