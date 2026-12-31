ce landing page is absent.

## Configuration

```bash
export PZ_API_URL="https://paperzilla.ai"
```

The default already points to Paperzilla; change it only for a trusted service
or a local test server. Authenticated requests send session credentials there.
`PZ_TOKENS_PATH` optionally selects a session file; by default the CLI uses
`~/.paperzilla/tokens.json`. Never export that file as research data.

See [the verified CLI contracts](references/cli-contracts.md) for request routes,
response shapes, pagination, and the documentation/source discrepancy.

## References

- Docs: https://docs.paperzilla.ai/guides/cli
- Quickstart: https://docs.paperzilla.ai/guides/cli-getting-started
- Repo: https://github.com/paperzilla-ai/pz
