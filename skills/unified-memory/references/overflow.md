## MCP Setup

The stdio server is optional and is not enabled by ECC's default `.mcp.json`.
After installing ECC, copy the `ecc-memory-vault` entry from
`mcp-configs/mcp-servers.json` into each harness where tool access is useful.
Replace its placeholder with a lowercase server identity. The server command
is:

```text
ECC_MEMORY_HARNESS=codex ecc-memory-mcp
```

The MCP process binds writes and target filtering to
`ECC_MEMORY_HARNESS`; tool callers cannot claim another source identity or
override the target filter. `user` scope remains disabled unless the operator
also launches the server with `ECC_MEMORY_ALLOW_USER_SCOPE=1`, and a tool call
must still request that scope explicitly.

It exposes only:

- `memory_save`
- `memory_search`
- `memory_read`
- `memory_doctor`

The MCP surface deliberately has no review, promotion, overwrite, transcript
import, or shell-execution tool.
