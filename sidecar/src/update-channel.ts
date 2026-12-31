// Update channel judgement core: which releases a stable or
// testing user may see, as deterministic verdicts. This core
// stores nothing and fetches nothing -- Python keeps the release
// manifest, signature verification, download and install as
// single truth, and passes typed facts only: the channel value,
// the version string and the explicit manifest channel value,
// batched for eligibility. A manifest URL, a signature, a file
// path and any credential never cross IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/upgrade/channels.py):
// - The channel rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python copy
//   is deleted. Quirks preserved: a missing/blank channel means
//   stable, an unknown channel name is refused (never silently
//   stable), testing sees every release, a prerelease mislabelled
//   stable never reaches the stable channel, a legacy manifest
//   item without a channel is inferred from prerelease-ness, an
//   explicit raw release channel is compared verbatim (a
//   capitalised "Stable" is not stable), an unparseable version
//   is not a prerelease, and an empty release list is eligible
//   without validating the channel.
// - Prerelease detection follows the PEP 440 grammar the deleted
//   Python judgement delegated to packaging.version.Version
//   (epoch, release, pre/post/dev/local segments); a version is
//   a prerelease exactly when a pre or dev segment is present.
// - Python value semantics are kept for JSON-crossing values:
//   str()/repr() rendering, Python strip/lower, and truthiness
//   of the raw release channel (falsy means infer).
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (update channels are global).
//   Sidecar unavailable fails closed in Python: the call raises
//   and no channel verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class UpdateChannelCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "UpdateChannelCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new UpdateChannelCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python str.strip() whitespace set (str.isspace), wider than JS trim.
const PY_SPACE = new Set([
  "\t", "\n", "\v", "\f", "\r", " ", "\x1c", "\x1d", "\x1e", "\x1f",
  "\x85", "\xa0", "\u1680", "\u2000", "\u2001", "\u2002", "\u2003",
  "\u2004", "\u2005", "\u2006", "\u2007", "\u2008", "\u2009",
  "\u200a", "\u2028", "\u2029", "\u202f", "\u205f", "\u3000",
]);

function pyStrip(text: string): string {
  let start = 0;
  let end = text.length;
  while (start < end && PY_SPACE.has(text[start])) start += 1;
  while (end > start && PY_SPACE.has(text[end - 1])) end -= 1;
  return text.slice(start, end);
}

interface Encoded {
  kind: string;
  value?: unknown;
  text?: string;
  repr?: string;
}

function asEncoded(value: unknown): Encoded {
  const obj = asObj(value);
  return typeof obj.kind === "string" ? (obj as Encoded) : { kind: "none" };
}

function pyStr(enc: Encoded): string {
  switch (enc.kind) {
    case "none":
      return "None";
    case "bool":
      return enc.value ? "True" : "False";
    case "str":
      return String(enc.value ?? "");
    default:
      return String(enc.text ?? "");
  }
}

function pyReprStr(text: string): string {
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of text) {
    const code = ch.codePointAt(0) ?? 0;
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += "\\" + quote;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else if (code < 0x20 || code === 0x7f) {
      out += "\\x" + code.toString(16).padStart(2, "0");
    } else if (
      code === 0x85 || code === 0xa0 || code === 0xad ||
      (code >= 0x200b && code <= 0x200f) ||
      (code >= 0x202a && code <= 0x202e) ||
      (code >= 0x2060 && code <= 0x2064) || code === 0xfeff
    ) {
      out += "\\u" + code.toString(16).padStart(4, "0");
    } else out += ch;
  }
  return out + quote;
}

function pyRepr(enc: Encoded): string {
  if (enc.kind === "str") return pyReprStr(String(enc.value ?? ""));
  if (enc.kind === "other") return String(enc.repr ?? pyStr(enc));
  return pyStr(enc);
}

const CHANNEL_STABLE = "stable";
const CHANNEL_TESTING = "testing";

function normalizeChannel(enc: Encoded, context: string): string {
  if (enc.kind === "none") return CHANNEL_STABLE;
  if (enc.kind === "str" && pyStrip(String(enc.value ?? "")) === "") {
    return CHANNEL_STABLE;
  }
  const channel = pyStrip(pyStr(enc)).toLowerCase();
  if (channel !== CHANNEL_STABLE && channel !== CHANNEL_TESTING) {
    return fail(
      "update_channel_invalid",
      `${context}无效：${pyRepr(enc)}（只支持 stable / testing）`,
    );
  }
  return channel;
}

// PEP 440 version grammar (the form packaging.version.Version
// accepts): optional v, epoch, release, pre, post, dev, local.
const VERSION_RE =
  /^\s*v?(?:(?:[0-9]+)!)?[0-9]+(?:\.[0-9]+)*(?<pre>[-_.]?(?:a|b|c|rc|alpha|beta|pre|preview)[-_.]?[0-9]*)?(?:(?:-[0-9]+)|(?:[-_.]?(?:post|rev|r)[-_.]?[0-9]*))?(?<dev>[-_.]?dev[-_.]?[0-9]*)?(?:\+[a-z0-9]+(?:[-_.][a-z0-9]+)*)?\s*$/i;

function isPrerelease(versionText: string): boolean {
  const match = VERSION_RE.exec(pyStrip(versionText));
  if (!match) return false;
  return Boolean(match.groups?.pre || match.groups?.dev);
}

function inferChannel(
  versionText: string,
  explicit: Encoded | null,
): string {
  if (explicit !== null && pyStrip(pyStr(explicit)) !== "") {
    return normalizeChannel(explicit, "发布清单 channel");
  }
  return isPrerelease(versionText) ? CHANNEL_TESTING : CHANNEL_STABLE;
}

const MAX_BATCH = 100000;

function eligible(params: Obj): Record<string, unknown> {
  const items = params.items;
  if (!Array.isArray(items) || items.length > MAX_BATCH) {
    return fail(
      "update_channel_invalid",
      `items must be an array of at most ${MAX_BATCH}`,
    );
  }
  if (items.length === 0) return { eligible: [] };
  const channel = normalizeChannel(asEncoded(params.channel), "更新通道");
  if (channel === CHANNEL_TESTING) {
    return { eligible: items.map(() => true) };
  }
  const verdicts = items.map((item) => {
    const obj = asObj(item);
    const versionText = String(obj.version_text ?? "");
    const raw = obj.channel === null || obj.channel === undefined
      ? null
      : asEncoded(obj.channel);
    if (raw === null) {
      // Falsy raw channel: infer, then the prerelease double-check.
      if (inferChannel(versionText, null) !== CHANNEL_STABLE) return false;
      return !isPrerelease(versionText);
    }
    // Raw channel compared verbatim, never normalised.
    if (!(raw.kind === "str" && raw.value === CHANNEL_STABLE)) return false;
    return !isPrerelease(versionText);
  });
  return { eligible: verdicts };
}

export interface UpdateChannelRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchUpdateChannel(
  request: UpdateChannelRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.update_channel_space_id);
  switch (request.method) {
    case "normalize":
      return {
        channel: normalizeChannel(
          asEncoded(params.value),
          String(params.context ?? "更新通道"),
        ),
      };
    case "is_prerelease":
      return { is_prerelease: isPrerelease(String(params.version_text ?? "")) };
    case "infer":
      return {
        channel: inferChannel(
          String(params.version_text ?? ""),
          params.explicit === null || params.explicit === undefined
            ? null
            : asEncoded(params.explicit),
        ),
      };
    case "eligible":
      return eligible(params);
    default:
      return fail(
        "unknown_method",
        `unknown update channel method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UpdateChannelRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchUpdateChannel(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
