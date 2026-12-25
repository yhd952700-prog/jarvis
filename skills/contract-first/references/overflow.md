# contract-first (continued)

## Anti-Patterns

### FAIL: Provider-Owned Guesswork

```typescript
// Database shape leaks directly to consumers.
return database.query("select * from orders");
```

The storage model now controls the public interface, including accidental
renames and fields the consumer never requested.

### FAIL: Duplicate Sources of Truth

```text
wiki payload example
frontend interface
backend serializer
mock JSON
```

If each copy can change independently, none is authoritative.

### FAIL: Compile-Time Types as the Only Proof

A cast can hide incompatible runtime data:

```typescript
return databaseRow as unknown as OrderSummary;
```

Verify serialized responses, not only local type declarations.

### FAIL: Private Field Changes

Renaming `userName` to `user_name` in one implementation without changing and
reviewing the contract is a breaking change, even if that implementation's
tests remain green.

### FAIL: Contract After Implementation

Generating the contract only after both sides finish records what happened; it
does not coordinate parallel work or prevent drift.

## Best Practices

- Keep one canonical artifact per boundary.
- Design from consumer jobs, then map provider internals at the boundary.
- Make identifiers, nullability, enums, and errors explicit.
- Generate types and mocks where the ecosystem supports it.
- Test real serialized provider output, including alternate paths.
- Treat a contract diff as a cross-team change requiring affected-owner review.
- Prefer a small compatible addition over a speculative general schema.
- Delete handwritten copies once generated or derived versions exist.

## Completion Checklist

- [ ] Consumer and provider owners are known.
- [ ] One authoritative contract artifact is named.
- [ ] Required fields, nullability, enums, and errors are explicit.
- [ ] Consumer types or fixtures come from the contract.
- [ ] Provider responses are verified against the contract.
- [ ] Sandbox, error, and conditional paths are covered where applicable.
- [ ] Breaking changes have a migration or versioning plan.
- [ ] Both sides pass against the same contract before integration.
