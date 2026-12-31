// Typebox face for payload subset A (2026-12-26).
// Honest limit: typebox runtime (683 .mjs closure, codegen-based
// Compile) does not enter the zero-dependency payload gate; schema
// compilation/checking therefore fails closed until a registered
// validation authority lands (slice B/C). agent.step switch is OFF.
// Guard/Pointer helpers below are exact small semantics, not schema
// validation.
export type TSchema = Record<string, unknown>;
export type Static<T> = unknown;
export type TLocalizedValidationError = {
  instancePath: string;
  schemaPath: string;
  keyword?: string;
  message?: string;
  [key: string]: unknown;
};
function notWired(): never {
  throw new Error("typebox_runtime_not_wired");
}
export const Guard = {
  IsObjectNotArray(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null && !Array.isArray(value);
  },
  IsDeepEqual(left: unknown, right: unknown): boolean {
    return JSON.stringify(left) === JSON.stringify(right);
  },
};
export function Compile(_schema: unknown): never { return notWired(); }
export function Check(_schema: unknown, _value: unknown): boolean { return notWired(); }
export function Convert(_schema: unknown, _value: unknown): unknown { return notWired(); }
export function Errors(_schema: unknown, _value: unknown): TLocalizedValidationError[] { return notWired(); }
export class CheckContext {}
export function CheckSchema(..._args: unknown[]): boolean { return notWired(); }
export function Stack(..._args: unknown[]): unknown { return notWired(); }
export const Pointer = {
  Indices(path: string): string[] {
    return path.split("/").filter(Boolean).map((s) => s.replace(/~1/g, "/").replace(/~0/g, "~"));
  },
  Get(value: unknown, path: string): unknown {
    let cur: unknown = value;
    for (const key of Pointer.Indices(path)) {
      if (typeof cur !== "object" || cur === null) return undefined;
      cur = (cur as Record<string, unknown>)[key];
    }
    return cur;
  },
};
