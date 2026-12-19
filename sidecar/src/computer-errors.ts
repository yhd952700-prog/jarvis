// Upstream error shapes (@rakazo/core ClientError stand-in, converged
// 2026-12-19). Leaf module: computer-lease.ts and computer-recovery.ts
// both extend/import these, and lease -> idle -> recovery would
// otherwise hit a TDZ cycle on class extends. Single copy here;
// both modules re-export for their existing callers.
export class ClientError extends Error {
  readonly code: string;
  readonly errorCode: string;
  constructor(code: string, message: string, errorCode: string) {
    super(message);
    this.code = code;
    this.errorCode = errorCode;
    this.name = "ClientError";
  }
}
export const COMPUTER_BUSY_ERROR = "computer_busy";
export class ComputerBusyError extends ClientError {
  constructor(message = "Computer is busy") {
    super("CONFLICT", message, COMPUTER_BUSY_ERROR);
    this.name = "ComputerBusyError";
  }
}
