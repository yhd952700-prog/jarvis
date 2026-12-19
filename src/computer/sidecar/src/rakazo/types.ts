// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Ported types for the Rakazo computer core (Apache-2.0, rakazo @ 1cf4ae3).
// Upstream these live in @rakazo/contracts (ComputerState) and
// @rakazo/adapter-kit (ComputerRef); the shapes below are the fields the
// ported computer modules actually read, declared locally so the sidecar
// stays zero-dependency. State set is Rakazo's, plus Jarvis "replaced"
// (terminal state written by replacement; see computer-lifecycle.ts).
export type ComputerState =
  | "stopped" | "booting" | "running" | "suspending" | "suspended"
  | "error" | "quarantined" | "replaced";

export interface ComputerRef {
  id: string;
  kind: string;
  providerRef: string | null;
  fresh?: boolean;
  ownConnection?: boolean;
  startSize?: string;
  trial?: boolean;
}
