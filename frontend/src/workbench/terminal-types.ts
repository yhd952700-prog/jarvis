// Shared terminal contract types: the single snapshot/bridge shape
// between the page store + JarvisAdapter terminal channels (state
// authority), the islands-IIFE terminal host (terminal-island.tsx,
// approval controls), and the lazy xterm chunk (xterm-terminal.tsx,
// presentation only). Backend contract is argv-only request/response
// with a per-command approval_id -- not a pty stream.
export interface TerminalEntry {
  command?: string;
  status?: string;
  approval_id?: string;
  exit_code?: number | null;
  timed_out?: boolean;
  stdout?: { text?: string; truncated?: boolean } | string;
  stderr?: { text?: string; truncated?: boolean } | string;
  duration_ms?: number | null;
  ts?: number;
  note?: string;
}

export interface TerminalSnapshot {
  enabled: boolean;
  connected: boolean;
  reason: string;
  sessionActive: boolean;
  restored: boolean;
  pendingApproval: string;
  busy: boolean;
  entries: TerminalEntry[];
}

export interface TerminalBridge {
  onStart(): void;
  onClose(): void;
  onSubmit(command: string): void;
  onExecute(command: string, approvalId: string): void;
}
