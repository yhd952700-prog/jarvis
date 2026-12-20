# JARVIS Go engine

Stateless judgement sidecar in Go (standard library only,
BSD-3-Clause), added 2026-12-19 on Hughes's order to add every
engine that can be added from mature open source.

- Single ledger stays in Python/SQLite; this process writes no
  state and rejects state-write methods.
- Space envelope required on every call; cross-Space inner
  `space_id` rejected. Plaintext credential fields rejected --
  credentials travel by vault reference only.
- Methods: `engine.hello`, `file.sha256` (streaming, sole
  authority replacing six handwritten Python copies).
- Build: `go build -o bin/jarvis-go-engine .` (pinned Go 1.24.5;
  Windows: `bin/jarvis-go-engine.exe`). Python client:
  `src/common/go_engine.py`, fail-closed when binary is missing.
- Packaging must ship the compiled binary per platform before
  formal release; until then `JARVIS_GO_ENGINE_BIN` points at a
  locally built binary for development.
