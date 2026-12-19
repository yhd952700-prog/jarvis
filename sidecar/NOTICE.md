# Dual-engine sidecar third-party notices
- sidecar/src/computer-recovery.ts — adapted from Rakazo @1cf4ae3349e602973d8212eb30edb941a26698b3 (packages/adapters/src/computers/computer-recovery.ts, computer-execution-lease.ts; packages/core/src/computers/computer-state.ts), Apache-2.0. Changes: Space guard layer, pure snapshot judging, JSON dispatch.
- sidecar/src/computer-idle.ts — adapted from Rakazo @1cf4ae3349e602973d8212eb30edb941a26698b3 (packages/adapters/src/computers/computer-idle.ts, computer-wake.ts; packages/core/src/computers/computer-state.ts), Apache-2.0. Changes: Space guard layer, pure snapshot judging (env/clock/provider facts injected), JSON dispatch; Prisma/provider/job orchestration not ported.
- sidecar/src/security/bind-spec.ts, sanitize-env-vars.ts — OpenClaw @66c4daa, MIT.
- sidecar/src/security/permission-command.ts — OpenMausBot @a6a2b8b, Apache-2.0 (enterprise/ and license-* excluded).
- sidecar/src/security/command-hardline.ts — Hermes @f475d8c windows_hardline patterns, MIT.
- Python gate ports (src/dual_engine/gate.py): OpenMausBot permission-command/safety-floor Apache-2.0; OpenClaw tool-policy/sandbox MIT; Hermes approval/detection MIT; Paperclip governance form MIT. See compliance/DUAL-ENGINE-SBOM.json.
- Node.js runtime 24.x — MIT (bundled distribution must include official LICENSE per dependency).
