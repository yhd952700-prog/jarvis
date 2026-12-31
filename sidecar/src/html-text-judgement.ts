// HTML-text judgement core: the deterministic
// verdicts behind src/common/html_text.py --
// the type/empty gates, lxml-missing and
// parse/FATAL error selection, head-first-title
// selection and the whole tree-walk block
// assembly (heading/list/table/block/inline
// classification, whitespace collapse, block
// joining). The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps the probes (isinstance, strip, the lxml
// import/parser/parse probes, the error-log
// scan and the tree-shape extraction, in the
// old order) as the data plane, passing typed
// facts only: booleans, tag-name hashes and
// text-token identities with whitespace
// boundary flags. The HTML, text content,
// title, tag names and exception text never
// cross IPC and are refilled locally by token
// identity. A core outage fails closed and no
// HTML-text verdict is fabricated (not even
// the empty-input result). Cold path only:
// knowledge-base HTML ingestion.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// HTML-text contract, moved here verbatim.
// Quirks preserved: document title is only the
// first title child of the first head in
// document order (svg/body titles never
// hijack and never enter the body);
// script/style/noscript/template/iframe/head/
// title subtrees are skipped but their tails
// still count; nested headings emit the outer
// text before the inner heading; li block
// children fold into the item text while
// heading/list/table/li children flush with
// the "- " prefix and a bare "-" is emitted
// only when nothing else was; table stray
// text/tails flush as plain blocks, caption
// is a plain block, empty cells drop out of
// rows; br is a newline in the buffer (so it
// collapses to a space); whitespace collapse
// is Python str.split semantics over the
// concatenated parts, token groups merging
// across part boundaries with no intervening
// whitespace; blocks join with a blank line.
// Narrowing registered: evil strip/encode
// hooks, the lxml import/parser/parse probes,
// local-name extraction (namespace strip +
// lower) and whitespace tokenisation (Python
// split semantics) keep their Python probes
// locally in the old order; only tag hashes,
// token identities and boundary flags cross,
// and this core selects the verdict and the
// block assembly for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: HTML-text judgement carries no
// Space, so it travels under the global_legacy
// envelope; a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class HtmlTextCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "HtmlTextCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new HtmlTextCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

// Tag-name hashes (sha256 of the local name) for
// every name the judgement classifies; any other
// hash is an inline element. Tag names
// themselves never cross IPC.
const TAG_BY_HASH: Record<string, string> = {
  "d80c9bf910f144738ef983724bc04bd6bd3f17c5c83ed57bedee1b1b9278e811": "address",
  "84393add8c489d33569360efd1bcb5f70ed5a22408127d241c751e5ea345eb7c": "article",
  "d07bce046a93196a8b94f89f54f2f70670474cad4ae05e5499451e547e80f6cd": "aside",
  "d4b36fc5c546384355878aaaa2798e28c7c231cf23f1534f59c5d5fcc076cefa": "blockquote",
  "885036a0da3dff3c3e05bc79bf49382b12bc5098514ed57ce0875aba1aa2c40d": "br",
  "c3e2d78f3ff335724b4029f06505b511e4f8f01e258828de29849b36b40b55d0": "button",
  "176ca52906b001daa816562988464d2af4e18590a85bc7090e28ad3faccb7f8c": "caption",
  "9bc62efedd4a59b7dfe87a1130804fa2c5b9fd3b91d46bd556de066efdcf51e2": "colgroup",
  "9b7ecc6eeb83abf9ade10fe38865df4499be3568dcc507ae2ec3b44989cb0093": "dd",
  "41ffd8b76afc92a65758fd9a080ae80421c196f251263b87cbfb6e567dda0879": "details",
  "cd35a2426062b7d58fd4a63f813cc506ef87e449087d28d256b8c393f20fa364": "div",
  "2ca69efd4ea5af91a637f19ba0bab8b081d2c03773c4a72fcbf8817c856b33ef": "dl",
  "fefbdb67a3b2d570a0c29fd64907931f9340cc93cdf53b2f724c0674ac8a6024": "dt",
  "d7dc05860173fdd8de699859cd17d8872dd96cbc3c2c646103836c154aef7d61": "fieldset",
  "e846cf9fd87cc8c3f7816398871a3b6bf18c4a8e57756c51fd159fae25a9b223": "figcaption",
  "889393fb69a5b305188405f66dd58ca1fefad6cef46cfbf85236146e633f2a66": "figure",
  "0301844ccd8e9ca705291e7aacd1053a4cf9987d4843d6d5c91985df9c3f96ab": "footer",
  "07397d633f25a7101990a75864ae03d5a3b9ac07c4ed6accbc52cbfd7d7c13b4": "form",
  "33112ee14ee469c3eb52fe90322ec81dd404a0093d565a6d71ce77cbc8124e3b": "h1",
  "f998fe06afa0cfbe73e0449dc2b1698309e1b5714960f027b2858312b152c275": "h2",
  "97fb5f8538b89f6c1accfd19836b65a73b61fbc2e0cbf84bb858a0fffa3f1592": "h3",
  "e9590c04cea54beb769a96148583176605389b3a3809162f2fd6392b43fb8382": "h4",
  "acea77fd89c7fb586c8c7c612b53634c4571a40cf8b1bcecb002311210423f57": "h5",
  "fa37de9da4b13b3a18882ece23d6bee24a329b77d488b984d6f5587ce3f0f6cf": "h6",
  "9f2e6d33a3717ee826353a404ba4618d1aeeb6879ad7936bce8ed5f46814924d": "head",
  "1e0584a25d9f43bf5cbd0aec01eb1af2220ed085b4e7f1837b0d89958cae353a": "header",
  "e32a65ba77d388d4cbddd2a98624212fe75513dd7642ed3811d3b200419fb26e": "hgroup",
  "1b52f3a2e15148731314bf167145c54565ed2385a862b5eb7771eaf719e4f82e": "hr",
  "49ba4792a4b4872dcd2337c48ed64c2b228426a3c2fbe7a510184972aed94604": "iframe",
  "ba29297b6c4f8486cb3f92f5ff09f93ca5e16ceb198d9b5e159aa0ca47f94033": "legend",
  "00a9e4255a5b63067b76cbfb9fd67f26bdb91be802d5ffcb177ec1b7a8d4c623": "li",
  "0d6e4079e36703ebd37c00722f5891d28b0e2811dc114b129215123adcce3605": "main",
  "6b222860f47ca8f460d934151175e1bf915400328a52a2d0e66199c3639a81ac": "noscript",
  "e20882595488fa4f5a9ecf837ef7e2d220e9898cac625f1163dba2c1c7ec56f7": "ol",
  "aee3afaa68d624e1b08555116cb5614376f1da232bd34e7c0dd7722113f496ab": "optgroup",
  "a11a75e0feeecc1a9eff682b06ef0b1461ed4ee7a4d6da4ae333bdc1041d9d51": "option",
  "148de9c5a7a44d19e56cd9ae1a554bf67847afb0c58f6e12fa29ac7ddfca9940": "p",
  "695252f664b93b2375fc1738693a32a19e8c722fe14e81a3d80cc5b85a923da0": "pre",
  "21a0270b7f66a1e4c25933f13a1e5a1bbb4757578072930c8189131f9c6aaae1": "script",
  "2419329067823cab5b4e5ac5dd18a6abf1f57f45e753f5fc934292f3085a3717": "search",
  "3fb45623cb3075a8af9a2f81ef3beaa4038541cd71f08e4bf6c79c088f7a4026": "section",
  "cb86eb2d914d37df6857c3cfe4827b5f770b01a86578120618b0b21572160be8": "style",
  "761b7ad8ad439b2855fcbb611331c646ef0870b0631247bba3f3025cb6df5a53": "summary",
  "0d4fc4a78d3706edccafb665a8b2fdd9309e82c78625bb0f2b8e7bb9e1c4d21c": "table",
  "493bab12bd435a0c0da3b51ce65bb0a5df59d6bcc2ac831483189258a0504f5e": "tbody",
  "30fc9e3356c21227177859ff28b144526d9bcaf9802b1bc19ed5709ca482f8ae": "td",
  "5cde0f1298f41f7d1c8b907a36992a7a513225a2615bd6e307bf1a9149b06b40": "template",
  "95e9e11718ffd62dbd6813621fb7df48bb7052587354ca846078d814243d808e": "tfoot",
  "6bde0b830d8bd56dea61c5c1cb648c7ffca6ffce2923ad1db9f29079cac947e0": "th",
  "d193afcb872987222afbefeb06511a47c8ffd91f824365fd04e1318ba0bea57b": "thead",
  "aaf2320646108059a87ab5017a86aee454f5378ed95003dbb2e12f4ca5266e0e": "title",
  "7817bb812e82168bd48fe1ea6783078d42be37e8db9bdaafdac5c45804aca64f": "tr",
  "51db253425817abff5f9d6cb749a42d8cbb7cd4dc95128efb59d788fcc570593": "ul",
};

const SKIP_TAGS = new Set([
  "script", "style", "noscript", "template", "iframe", "head", "title",
]);
const BLOCK_TAGS = new Set([
  "p", "div", "section", "article", "header", "footer", "main",
  "aside", "ul", "ol", "dl", "blockquote", "pre", "figure",
  "figcaption", "hr", "form", "fieldset", "legend", "button",
  "address", "details", "summary", "dt", "dd", "option",
  "optgroup", "caption", "hgroup", "search",
]);
const HEADING_TAGS = new Set(["h1", "h2", "h3", "h4", "h5", "h6"]);
const TABLE_SECTION_TAGS = new Set([
  "thead", "tbody", "tfoot", "colgroup",
]);

// Abstract string: maximal non-whitespace token
// groups plus boundary whitespace flags. Token
// identities are refilled locally by Python;
// collapse is groups joined by one space.
interface Abs {
  groups: number[][];
  lead: boolean;
  trail: boolean;
  spaceOnly: boolean;
}

const EMPTY_ABS: Abs = {
  groups: [], lead: false, trail: false, spaceOnly: false,
};
const SPACE_ABS: Abs = {
  groups: [], lead: true, trail: true, spaceOnly: true,
};

// Text fact: [lead, trail, tokenIds] or null
// (absent/empty). A whitespace-only text has
// lead=trail=true and no tokens.
function absFromFact(fact: unknown): Abs | null {
  if (!Array.isArray(fact)) return null;
  const tokens = asArr(fact[2]).filter(
    (token): token is number => typeof token === "number",
  );
  if (tokens.length === 0) return { ...SPACE_ABS };
  return {
    groups: tokens.map((token) => [token]),
    lead: fact[0] === true,
    trail: fact[1] === true,
    spaceOnly: false,
  };
}

function concatAbs(left: Abs, right: Abs): Abs {
  if (left.groups.length === 0 && !left.spaceOnly) return right;
  if (right.groups.length === 0 && !right.spaceOnly) return left;
  if (left.groups.length === 0) {
    return {
      groups: right.groups,
      lead: true,
      trail: right.groups.length ? right.trail : true,
      spaceOnly: right.groups.length === 0,
    };
  }
  if (right.groups.length === 0) {
    return {
      groups: left.groups,
      lead: left.lead,
      trail: true,
      spaceOnly: false,
    };
  }
  const groups = !left.trail && !right.lead
    ? [
        ...left.groups.slice(0, -1),
        [...left.groups[left.groups.length - 1], ...right.groups[0]],
        ...right.groups.slice(1),
      ]
    : [...left.groups, ...right.groups];
  return { groups, lead: left.lead, trail: right.trail, spaceOnly: false };
}

function concatAll(parts: Abs[]): Abs {
  let result = EMPTY_ABS;
  for (const part of parts) result = concatAbs(result, part);
  return result;
}

function collapse(parts: Abs[]): Abs {
  const joined = concatAll(parts);
  return {
    groups: joined.groups, lead: false, trail: false, spaceOnly: false,
  };
}

// Tree node fact:
// [tagHash|null, textFact, tailFact, children]
interface NodeFact {
  name: string;
  text: Abs | null;
  tail: Abs | null;
  children: NodeFact[];
}

function nodeFromFact(fact: unknown): NodeFact {
  const row = asArr(fact);
  const hash = typeof row[0] === "string" ? row[0] : "";
  return {
    name: TAG_BY_HASH[hash] ?? (hash ? "inline" : ""),
    text: absFromFact(row[1]),
    tail: absFromFact(row[2]),
    children: asArr(row[3]).map(nodeFromFact),
  };
}

// Output piece: literal string, or a token group
// (token ids concatenated with no space).
type Piece = string | number[];

function groupPieces(abs: Abs): Piece[] {
  const pieces: Piece[] = [];
  abs.groups.forEach((group, index) => {
    if (index > 0) pieces.push(" ");
    pieces.push(group);
  });
  return pieces;
}

class Walker {
  blocks: Piece[][] = [];
  buffer: Abs[] = [];

  flush(prefix = ""): void {
    const text = collapse(this.buffer);
    this.buffer = [];
    if (text.groups.length > 0) {
      this.blocks.push(
        prefix ? [prefix, ...groupPieces(text)] : groupPieces(text),
      );
    }
  }

  inlineText(node: NodeFact): Abs {
    const parts: Abs[] = [];
    const collect = (current: NodeFact): void => {
      if (current.text) parts.push(current.text);
      for (const child of current.children) {
        const name = child.name;
        if (SKIP_TAGS.has(name)) {
          // skipped subtree; tail still counts below
        } else if (name === "br") {
          parts.push(SPACE_ABS);
        } else if (
          BLOCK_TAGS.has(name) || HEADING_TAGS.has(name) ||
          name === "li" || name === "tr" || name === "td" ||
          name === "th" || name === "table"
        ) {
          parts.push(SPACE_ABS);
          collect(child);
          parts.push(SPACE_ABS);
        } else {
          collect(child);
        }
        if (child.tail) parts.push(child.tail);
      }
    };
    collect(node);
    return collapse(parts);
  }

  walkChildren(node: NodeFact): void {
    if (node.text) this.buffer.push(node.text);
    for (const child of node.children) {
      this.walk(child);
      if (child.tail) this.buffer.push(child.tail);
    }
  }

  walk(node: NodeFact): void {
    const name = node.name;
    if (!name || SKIP_TAGS.has(name)) return;
    if (HEADING_TAGS.has(name)) {
      this.flush();
      this.walkHeading(node, Number(name[1]));
      return;
    }
    if (name === "li") {
      this.flush();
      this.walkLi(node);
      return;
    }
    if (name === "table") {
      this.flush();
      this.walkTable(node);
      this.flush();
      return;
    }
    if (name === "tr") {
      this.flush();
      this.walkRow(node);
      return;
    }
    if (name === "br") {
      this.buffer.push(SPACE_ABS);
      return;
    }
    if (BLOCK_TAGS.has(name)) {
      this.flush();
      this.walkChildren(node);
      this.flush();
      return;
    }
    this.walkChildren(node);
  }

  walkHeading(node: NodeFact, level: number): void {
    const nested = node.children.filter(
      (child) => HEADING_TAGS.has(child.name),
    );
    if (nested.length === 0) {
      const text = this.inlineText(node);
      if (text.groups.length > 0) {
        this.blocks.push([
          `${"#".repeat(level)} `, ...groupPieces(text),
        ]);
      }
      return;
    }
    let parts: Abs[] = [];
    if (node.text) parts.push(node.text);
    for (const child of node.children) {
      if (HEADING_TAGS.has(child.name)) {
        const text = collapse(parts);
        if (text.groups.length > 0) {
          this.blocks.push([
            `${"#".repeat(level)} `, ...groupPieces(text),
          ]);
        }
        parts = [];
        this.walkHeading(child, Number(child.name[1]));
      } else {
        parts.push(this.inlineText(child));
      }
      if (child.tail) parts.push(child.tail);
    }
    const text = collapse(parts);
    if (text.groups.length > 0) {
      this.blocks.push([
        `${"#".repeat(level)} `, ...groupPieces(text),
      ]);
    }
  }

  walkLi(node: NodeFact): void {
    const outerBuffer = this.buffer;
    this.buffer = [];
    if (node.text) this.buffer.push(node.text);
    let emitted = false;
    for (const child of node.children) {
      const childName = child.name;
      if (
        BLOCK_TAGS.has(childName) &&
        childName !== "ul" && childName !== "ol" && childName !== "dl"
      ) {
        this.buffer.push(SPACE_ABS);
        this.buffer.push(this.inlineText(child));
        this.buffer.push(SPACE_ABS);
      } else if (
        HEADING_TAGS.has(childName) || childName === "ul" ||
        childName === "ol" || childName === "dl" ||
        childName === "table" || childName === "li"
      ) {
        this.flush("- ");
        emitted = true;
        this.walk(child);
      } else {
        this.walk(child);
      }
      if (child.tail) this.buffer.push(child.tail);
    }
    const text = collapse(this.buffer);
    this.buffer = outerBuffer;
    if (text.groups.length > 0) {
      this.blocks.push(["- ", ...groupPieces(text)]);
    } else if (!emitted) {
      this.blocks.push(["-"]);
    }
  }

  walkTable(node: NodeFact): void {
    if (node.text && node.text.groups.length > 0) {
      this.buffer.push(node.text);
      this.flush();
    }
    for (const child of node.children) {
      const name = child.name;
      if (name === "tr") {
        this.flush();
        this.walkRow(child);
      } else if (TABLE_SECTION_TAGS.has(name)) {
        for (const grandchild of child.children) {
          if (grandchild.name === "tr") {
            this.flush();
            this.walkRow(grandchild);
          }
          if (grandchild.tail && grandchild.tail.groups.length > 0) {
            this.buffer.push(grandchild.tail);
            this.flush();
          }
        }
      } else if (name === "caption") {
        this.flush();
        const text = this.inlineText(child);
        if (text.groups.length > 0) {
          this.blocks.push(groupPieces(text));
        }
      } else if (!SKIP_TAGS.has(name)) {
        this.walk(child);
      }
      if (child.tail && child.tail.groups.length > 0) {
        this.flush();
        this.buffer.push(child.tail);
        this.flush();
      }
    }
  }

  walkRow(node: NodeFact): void {
    const cells = node.children
      .filter((child) => child.name === "td" || child.name === "th")
      .map((child) => this.inlineText(child))
      .filter((cell) => cell.groups.length > 0);
    if (cells.length > 0) {
      const pieces: Piece[] = ["| "];
      cells.forEach((cell, index) => {
        if (index > 0) pieces.push(" | ");
        pieces.push(...groupPieces(cell));
      });
      pieces.push(" |");
      this.blocks.push(pieces);
    }
  }

  resultPieces(): Piece[] {
    this.flush();
    const pieces: Piece[] = [];
    this.blocks.forEach((block, index) => {
      if (index > 0) pieces.push("\n\n");
      pieces.push(...block);
    });
    return pieces;
  }
}

function documentTitlePieces(root: NodeFact): Piece[] | null {
  // First head in document order (preorder, root
  // included); only its first title child counts.
  const stack: NodeFact[] = [root];
  while (stack.length > 0) {
    const node = stack.pop() as NodeFact;
    if (node.name === "head") {
      for (const child of node.children) {
        if (child.name === "title") {
          const text = collapse(child.text ? [child.text] : []);
          return text.groups.length > 0 ? groupPieces(text) : null;
        }
      }
      return null;
    }
    for (let i = node.children.length - 1; i >= 0; i--) {
      stack.push(node.children[i]);
    }
  }
  return null;
}

function gate(params: Record<string, unknown>): Verdict {
  if (params.is_str !== true) return { action: "error_type" };
  if (params.strip_error === true) return { action: "raise_probe" };
  if (params.strip_empty === true) return { action: "empty" };
  if (params.import_error === "import") {
    return { action: "error_lxml_missing" };
  }
  if (params.import_error === "other") {
    return { action: "raise_probe" };
  }
  if (params.parser_error === true) return { action: "raise_probe" };
  if (params.parse_probe_error === true) {
    return { action: "raise_probe" };
  }
  if (params.parse_error === true) return { action: "error_parse" };
  if (params.error_log_error === true) {
    return { action: "raise_probe" };
  }
  if (params.fatal_error === true) return { action: "error_fatal" };
  if (params.tree_error === true) return { action: "raise_probe" };
  const root = nodeFromFact(params.tree);
  const walker = new Walker();
  walker.walk(root);
  return {
    action: "ok",
    title_pieces: documentTitlePieces(root),
    text_pieces: walker.resultPieces(),
  };
}

export interface HtmlTextRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchHtmlText(
  request: HtmlTextRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.html_text_space_id);
  switch (request.method) {
    case "html_text_judgement":
      return gate(params);
    default:
      return fail(
        "unknown_method",
        `unknown html text method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as HtmlTextRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchHtmlText(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
