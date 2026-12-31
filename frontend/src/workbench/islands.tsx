// JARVIS workbench islands: roster + chat message list.
// Rendering logic adapted from OpenMausBot bot-panel rows / ChatRows and
// Rakazo chat column (Apache-2.0); state authority stays with the JARVIS
// adapter/store bridge — islands only render structured snapshots and emit
// intents. No HTML-string channel: avatars, empty states, approvals and
// suggestions all arrive as data and render as React nodes.
import React, { useEffect, useState } from "react";
import { createRoot, type Root } from "react-dom/client";
import { flushSync } from "react-dom";
import { RichTextMount, type RichSource } from "./rich-text-mount";
import {
  initialTranscriptFollow,
  transitionTranscriptFollow,
  wantsJumpToLatest,
  type TranscriptFollow,
} from "./transcript-follow";
import { EmptyState } from "./state-island";
import { VirtualRows } from "./virtual-list";
import { CopyIcon, ReactIcon, ReplyIcon, SaveIcon } from "./icons";

export interface IslandEmployee {
  id: string; name: string; role: string; dept: string;
  status: string; statusLabel: string; statusColor: string;
  dotTier: string;
  avatarSrc: string; avatarAlt: string;
  preview: string; unread: boolean; pinned: boolean; indent?: boolean;
}
export interface IslandMessage {
  from: string; text: string; time?: string; kind?: string; decided?: string;
  dir?: string; reactions?: string[];
  // Structured citation sources when the backend/state provides
  // them; rendered by the rich-text chunk under a 来源 list with
  // the same fail-closed URL gate as Markdown links.
  sources?: RichSource[];
}
export interface IslandApproval {
  requestId: string; title: string; detail: string; reserved: boolean;
}
export interface RosterSnapshot {
  employees: IslandEmployee[]; sel: string; query: string;
  spaceFilter: string; hiddenCount: number; total: number;
}
export interface ChatSnapshot {
  employee: IslandEmployee | null; messages: IslandMessage[];
  approvals: IslandApproval[]; suggestions: string[]; emptyCreate: boolean;
  kindLabels: Record<string, [string, string]>;
  // Ninth batch C (A-class session resume): older-history cursor state
  // from GET /v1/chat/history (page_size/before/olderCursor). Absent =
  // no older page known (demo mode or history not loaded yet).
  older?: { hasMore: boolean; loading: boolean };
}
interface Bridge {
  onPick(id: string): void;
  onCreate(): void;
  onUnhideAll(): void;
  onClearSpace(): void;
  onDecideApproval(index: number, ok: boolean): void;
  onDecidePermissionApproval(requestId: string, ok: boolean): void;
  onSuggestion(text: string): void;
  // Work-page empty-state entries (tasks / sessions / deliverables):
  // host routes each to the real surface, island only emits intent.
  onWorkEntry?(kind: "tasks" | "sessions" | "results"): void;
  onLoadOlder(): void;
  onMsgAction(index: number, action: string, arg?: string): void;
  onGoModels(): void;
}
declare global { interface Window { JarvisIslands?: unknown } }

// Brand anchor for the empty state: reuse the shell's own mascot
// image (the [data-egg] source the host already injected) instead
// of shipping a second copy. Renders nothing until the host image
// is present, so it never shows a broken-image placeholder.
function BrandAnchor({ className }: { className: string }) {
  const [src, setSrc] = useState("");
  useEffect(() => {
    const img = document.querySelector<HTMLImageElement>(
      ".side-brand img, .mp-h img");
    if (img?.src) setSrc(img.src);
  }, []);
  if (!src) return null;
  return <img className={className} src={src} alt="贾维斯" />;
}

function Avatar({ employee, picked }: { employee: IslandEmployee; picked?: boolean }) {
  return (
    <span className="av">
      <span className={"face av-anim-" + employee.status + (picked ? " av-picked" : "")}>
        <img loading="lazy" decoding="async" src={employee.avatarSrc} alt={employee.avatarAlt} />
      </span>
      <span className={"dot dot-" + employee.dotTier} />
    </span>
  );
}

// Roster rows render through the sole virtual-rows authority
// (virtual-list.tsx, TanStack Virtual MIT): hundreds of employees
// mount only the visible rows (plus overscan); the host snapshot
// stays the full filtered backend list. Department heads and the
// hidden-count footer are rows of the same list — no show-more
// window, no second rendering path.
type RosterRow =
  | { kind: "head"; dept: string }
  | { kind: "bot"; employee: IslandEmployee }
  | { kind: "hidden"; count: number };
function Roster({ snap, bridge }: { snap: RosterSnapshot; bridge: Bridge }) {
  // Click feedback is a real user event: the picked mascot hops once
  // (av-picked) as its chat opens. Status animation stays driven by
  // employee.status only — no timer-faked working/thinking states.
  const [pickedId, setPickedId] = useState("");
  const pick = (id: string) => { setPickedId(id); bridge.onPick(id); };
  if (!snap.employees.length) {
    if (!snap.total && !snap.query)
      return (
        <div className="roster-empty-note">
          <div className="roster-empty-welcome"><b>欢迎来到贾维斯</b></div>
          <BrandAnchor className="roster-empty-brand" />
          <b>还没有员工</b>
          <p>创建第一位员工后，他会出现在这里。</p>
          <small className="roster-empty-listnote">员工名单将显示在这里</small>
          {/* No org-chain card here (fix batch D item 5): the
              org page carries the reporting chain once; home
              already explains the CEO in the welcome panel. */}
          {/* Mobile list view hides the centre empty-create panel, so
              the roster note carries the big create button there
              (CSS shows it only under body.mobile; desktop already
              has the centre button, no duplicate). */}
          <button type="button" className="btn-p roster-empty-create"
            onClick={() => bridge.onCreate()}>＋ 创建第一位员工</button>
          <button type="button" className="roster-empty-create roster-empty-models"
            onClick={() => bridge.onGoModels()}>连接模型</button>
        </div>
      );
    if (snap.query)
      return <EmptyState className="roster-empty-note" text="没有找到这位员工" />;
    if (snap.spaceFilter)
      return (
        <EmptyState variant="page" className="roster-space-empty"
          title="这个空间还没有成员" text="员工都在其他空间，或还没入职这个空间。"
          actionLabel="显示全部空间" onAction={() => bridge.onClearSpace()} />
      );
  }
  const rows: RosterRow[] = [];
  let lastDept = "";
  for (const e of snap.employees) {
    if (e.dept !== lastDept) { lastDept = e.dept; rows.push({ kind: "head", dept: e.dept }); }
    rows.push({ kind: "bot", employee: e });
  }
  if (snap.hiddenCount > 0 && !snap.query)
    rows.push({ kind: "hidden", count: snap.hiddenCount });
  return (
    <VirtualRows
      count={rows.length}
      estimateSize={(i) => (rows[i].kind === "head" ? 30 : 64)}
      getItemKey={(i) => {
        const r = rows[i];
        return r.kind === "bot" ? "bot:" + r.employee.id
          : r.kind === "head" ? "head:" + r.dept : "hidden";
      }}
      renderRow={(i) => {
        const r = rows[i];
        if (r.kind === "head") return <div className="sec">{r.dept}</div>;
        if (r.kind === "hidden")
          return (
            <button className="bot" onClick={() => bridge.onUnhideAll()}>
              <span className="tx"><span className="pv">已隐藏 {r.count} 位 · 点此显示</span></span>
            </button>
          );
        const e = r.employee;
        return (
          <button className={"bot" + (snap.sel === e.id ? " sel" : "") + (e.indent ? " bot-indent" : "")} data-bot-id={e.id}
            onClick={() => pick(e.id)}>
            <Avatar employee={e} picked={pickedId === e.id} />
            <span className="tx">
              <span className="nm"><b>{e.name}</b><span>{e.role}</span></span>
              {e.unread
                ? <span className="pv pv-unread">● 未读</span>
                : <span className="pv pv-st">{e.preview}</span>}
            </span>
          </button>
        );
      }}
    />
  );
}

// Assistant / kind-card bodies render through the rich-text lazy
// chunk (react-markdown + remark-gfm + rehype-highlight, the sole
// Markdown authority); the old hand-rolled inline subset is gone.
// User messages stay verbatim plain text.
function MessageBody({ text, sources }: { text: string; sources?: RichSource[] }) {
  return <RichTextMount text={text} sources={sources} />;
}


// Message hover actions (Grok/Muse pattern Hughes asked for):
// reply-quote, copy, save, emoji reaction. Island only emits the
// intent; host owns composer/clipboard/download/reaction state.
// Full emoji picker categories (Hughes screenshot pattern: quick
// row, then + opens a categorised grid). Native Unicode emoji,
// no extra dependency or image assets.
const EMOJI_CATS: { icon: string; label: string; list: string }[] = [
  { icon: "😀", label: "笑脸和人物", list: "😀😁😂🤣😃😄😅😆😉😊😋😎😍😘🥰😗😙😚🙂🤗🤩🤔🤨😐😑🙄😏😣😥😮🤐😯😪😫🥱😴😌😛😜😝🤤😒😓😔😕🙃🤑😲☹️🙁😖😞😟😤😢😭😦😧😨😩🤯😬😰😱🥵🥶😳🤪😵🥴😠😡🤬😷🤒🤕🤢🤮🤧😇🥳🥺🤠🤡🤥🤫🤭🧐🤓😈👿👹👺💀👻👽🤖💩😺😸😹😻😼😽🙀😿😾" },
  { icon: "👋", label: "手势", list: "👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🦷🦴👀👁️👅👄💋" },
  { icon: "❤️", label: "爱心", list: "❤️🧡💛💚💙💜🖤🤍🤎💔❣️💕💞💓💗💖💘💝💟♥️💌💋💯💢💥💫💦💨🕳️💣💤" },
  { icon: "🐶", label: "动物和自然", list: "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🦟🦗🕷️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🐘🦛🦏🐪🐫🦒🦘🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐈🐓🦃🦚🦜🦢🦩🕊️🐇🦝🦨🦦🦥🐁🐀🐿️🦔🌵🎄🌲🌳🌴🌱🌿☘️🍀🍁🍂🍃🍄🌾💐🌷🌹🥀🌺🌸🌼🌻🌞🌝🌛🌜🌚🌕🌖🌗🌘🌑🌒🌓🌔🌙🌎🌍🌏⭐🌟💫✨⚡☄️💥🔥🌪️🌈☀️🌤️⛅🌥️☁️🌦️🌧️⛈️🌩️🌨️❄️☃️⛄🌬️💨💧💦☔☂️🌊🌫️" },
  { icon: "🍎", label: "食物", list: "🍏🍎🍐🍊🍋🍌🍉🍇🍓🫐🍈🍒🍑🥭🍍🥥🥝🍅🍆🥑🥦🥬🥒🌶️🫑🌽🥕🫒🧄🧅🥔🍠🥐🥯🍞🥖🥨🧀🥚🍳🧈🥞🧇🥓🥩🍗🍖🦴🌭🍔🍟🍕🫓🥪🥙🧆🌮🌯🫔🥗🥘🫕🥫🍝🍜🍲🍛🍣🍱🥟🦪🍤🍙🍚🍘🍥🥠🥮🍢🍡🍧🍨🍦🥧🧁🍰🎂🍮🍭🍬🍫🍿🍩🍪🌰🥜🍯🥛🍼🫖☕🍵🧃🥤🧋🍶🍺🍻🥂🍷🥃🍸🍹🧉🍾🧊🥄🍴🍽️🥣🥡🥢🧂" },
  { icon: "⚽", label: "活动", list: "⚽🏀🏈⚾🥎🎾🏐🏉🥏🎱🪀🏓🏸🏒🏑🥍🏏🪃🥅⛳🪁🏹🎣🤿🥊🥋🎽🛹🛼🛷⛸️🥌🎿⛷️🏂🪂🏋️🤼🤸⛹️🤺🤾🏌️🏇🧘🏄🏊🚣🧗🚵🚴🏆🥇🥈🥉🏅🎖️🏵️🎗️🎫🎟️🎭🎨🎬🎤🎧🎼🎹🥁🪘🎷🎺🪗🎸🪕🎻🎲♟️🎯🎳🎮🎰🧩" },
  { icon: "🚗", label: "旅行", list: "🚗🚕🚙🚌🚎🏎️🚓🚑🚒🚐🛻🚚🚛🚜🦽🦼🛴🚲🛵🏍️🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🪂💺🚁🚟🚠🚡🛰️🚀🛸🛎️🧳⌛⏳⌚⏰⏱️⏲️🕰️🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡️☀️🌝🌞🪐⭐🌟🌠🌌☁️⛅⛈️🌤️🌥️🌦️🌧️🌨️🌩️🌪️🌫️🌬️🌀🌈🌂☂️☔⛱️⚡❄️☃️⛄☄️🔥💧🌊" },
  { icon: "💡", label: "物品", list: "⌚📱📲💻⌨️🖥️🖨️🖱️🖲️🕹️🗜️💽💾💿📀📼📷📸📹🎥📽️🎞️📞☎️📟📠📺📻🎙️🎚️🎛️🧭⏱️⏲️⏰🕰️⌛⏳📡🔋🔌💡🔦🕯️🪔🧯🛢️💸💵💴💶💷🪙💰💳💎⚖️🪜🧰🔧🔨⚒️🛠️⛏️🪛🔩⚙️🧱⛓️🧲🔫💣🧨🪓🔪🗡️⚔️🛡️🚬⚰️🪦⚱️🏺🔮📿🧿💈⚗️🔭🔬🕳️🩹🩺💊💉🩸🧬🦠🧫🧪🌡️🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🧴🛎️🔑🗝️🚪🪑🛏️🛋️🪟🪞🛍️🛒🎁🎈🎏🎀🪄🪅🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷️🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒️🗓️📆📅🗑️📇🗃️🗳️🗄️📋📁📂🗂️🗞️📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇️📐📏🧮📌📍✂️🖊️🖋️✒️🖌️🖍️📝✏️🔍🔎🔏🔐🔒🔓" },
  { icon: "🔣", label: "符号", list: "❤️🧡💛💚💙💜🖤🤍🤎💔❣️💕💞💓💗💖💘💝💟☮️✝️☪️🕉️☸️✡️🔯🕎☯️☦️🛐⛎♈♉♊♋♌♍♎♏♐♑♒♓🆔⚛️🉑☢️☣️📴📳🈶🈚🈸🈺🈷️✴️🆚💮🉐㊙️㊗️🈴🈵🈹🈲🅰️🅱️🆎🆑🅾️🆘❌⭕🛑⛔📛🚫💯💢♨️🚷🚯🚳🚱🔞📵🚭❗❕❓❔‼️⁉️🔅🔆〽️⚠️🚸🔱⚜️🔰♻️✅🈯💹❇️✳️❎🌐💠Ⓜ️🌀💤🏧🚾♿🅿️🈳🈂️🛂🛃🛄🛅🚹🚺🚼⚧️🚻🚮🎦📶🈁🔣ℹ️🔤🔡🔠🆖🆗🆙🆒🆕🆓0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔢#️⃣*️⃣⏏️▶️⏸️⏯️⏹️⏺️⏭️⏮️⏩⏪⏫⏬◀️🔼🔽➡️⬅️⬆️⬇️↗️↘️↙️↖️↕️↔️↪️↩️⤴️⤵️🔀🔁🔂🔄🔃🎵🎶➕➖➗✖️♾️💲💱™️©️®️〰️➰➿🔚🔙🔛🔝🔜✔️☑️🔘🔴🟠🟡🟢🔵🟣⚫⚪🟤🔺🔻🔸🔹🔶🔷🔳🔲▪️▫️◾◽◼️◻️🟥🟧🟨🟩🟦🟪⬛⬜🟫🔈🔇🔉🔊🔔🔕📣📢👁️‍🗨️💬💭🗯️♠️♣️♥️♦️🃏🎴🀄🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛" },
  { icon: "🏳️", label: "旗帜", list: "🏁🚩🎌🏴🏳️🏳️‍🌈🏳️‍⚧️🏴‍☠️🇭🇰🇨🇳🇹🇼🇲🇴🇺🇸🇬🇧🇨🇦🇦🇺🇳🇿🇯🇵🇰🇷🇸🇬🇲🇾🇹🇭🇻🇳🇮🇩🇵🇭🇮🇳🇦🇪🇸🇦🇶🇦🇰🇼🇹🇷🇷🇺🇺🇦🇵🇱🇩🇪🇫🇷🇮🇹🇪🇸🇵🇹🇳🇱🇧🇪🇨🇭🇦🇹🇸🇪🇳🇴🇩🇰🇫🇮🇮🇪🇬🇷🇨🇿🇭🇺🇷🇴🇧🇬🇭🇷🇷🇸🇸🇰🇸🇮🇱🇹🇱🇻🇪🇪🇲🇽🇧🇷🇦🇷🇨🇱🇨🇴🇵🇪🇻🇪🇿🇦🇳🇬🇰🇪🇪🇬🇲🇦🇮🇱🇮🇷🇮🇶🇵🇰🇧🇩🇱🇰🇳🇵🇲🇲🇰🇭🇱🇦🇧🇳" },
];
function emojiList(s: string): string[] {
  type Seg = new (locale?: string, opts?: { granularity: string }) =>
    { segment: (input: string) => Iterable<{ segment: string }> };
  const seg = (Intl as unknown as { Segmenter?: Seg }).Segmenter;
  if (seg) return Array.from(new seg(undefined, { granularity: "grapheme" }).segment(s), (x) => x.segment);
  return Array.from(s);
}
function MsgActions({ index, bridge }: { index: number; bridge: Bridge }) {
  const [react, setReact] = useState(false);
  const [full, setFull] = useState(false);
  const [cat, setCat] = useState(0);
  const act = (a: string, arg?: string) => { setReact(false); setFull(false); bridge.onMsgAction(index, a, arg); };
  useEffect(() => {
    if (!react) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.repeat) return; // b56
      if (e.key === "Escape") { setReact(false); setFull(false); }
    };
    const onDown = (e: MouseEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && !t.closest(".msg-acts")) {
        setReact(false); setFull(false);
      }
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [react]);
  return (
    <div className={"msg-acts" + (react ? " open" : "")}>
      <span className="msg-acts-bar">
      <button type="button" title="回复" aria-label="回复这条消息" onClick={() => act("reply")}><ReplyIcon /></button>
      <button type="button" title="复制" aria-label="复制这条消息" onClick={() => act("copy")}><CopyIcon /></button>
      <button type="button" title="保存" aria-label="保存这条消息" onClick={() => act("save")}><SaveIcon /></button>
      <button type="button" title="表情" aria-label="给这条消息加表情" aria-expanded={react}
        onClick={() => { setReact(!react); setFull(false); }}><ReactIcon /></button>
      {react && (
        <span className="msg-react-pick">
          {["👍", "❤️", "😂", "🎉"].map((em) => (
            <button type="button" key={em} aria-label={"表情 " + em}
              onClick={() => act("react", em)}>{em}</button>
          ))}
          <button type="button" title="更多表情" aria-label="更多表情" aria-expanded={full}
            onClick={() => setFull(!full)}>＋</button>
        </span>
      )}
      </span>
      {react && full && (
        <div className="msg-emoji-panel" role="dialog" aria-label="选择表情">
          <div className="msg-emoji-tabs">
            {EMOJI_CATS.map((c, i) => (
              <button type="button" key={c.label} title={c.label} aria-label={c.label}
                aria-pressed={cat === i} className={cat === i ? "on" : ""}
                onClick={() => setCat(i)}>{c.icon}</button>
            ))}
          </div>
          <div className="msg-emoji-cat">{EMOJI_CATS[cat].label}</div>
          <div className="msg-emoji-grid">
            {emojiList(EMOJI_CATS[cat].list).map((em, i) => (
              <button type="button" key={em + i} aria-label={"表情 " + em}
                onClick={() => act("react", em)}>{em}</button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
function MsgReactions({ m, index, bridge }: { m: IslandMessage; index: number; bridge: Bridge }) {
  if (!m.reactions?.length) return null;
  return (
    <div className="msg-reacts">
      {m.reactions.map((em) => (
        <button type="button" key={em} title="点按取消" aria-label={"取消表情 " + em}
          onClick={() => bridge.onMsgAction(index, "react", em)}>{em}</button>
      ))}
    </div>
  );
}

// Chat transcript rows render through the sole virtual-rows
// authority (virtual-list.tsx, TanStack Virtual MIT, dynamic
// measurement for variable-height bubbles): thousands of messages
// mount only the visible rows. Older-history loader, approval
// cards and suggestion chips are rows of the same list; message
// grouping (cont/tail) still reads neighbours from the full
// snapshot. Row gap matches the shell .col gap (12px).
type ChatRow =
  | { kind: "older" }
  | { kind: "approval"; approval: IslandApproval }
  | { kind: "msg"; index: number }
  | { kind: "suggest" };

// Beauty5 batch5: approval return-to-context. After deciding, focus
// moves to the next pending approval, else back to the composer, so
// keyboard/screen-reader users land where they were instead of body.
function focusAfterApproval(currentId: string) {
  window.setTimeout(() => {
    const cards = Array.from(document.querySelectorAll("[data-approval-id]"));
    const next = cards.find((c) => c.getAttribute("data-approval-id") !== currentId);
    const btn = next?.querySelector("button.ok") as HTMLElement | null;
    if (btn) { btn.focus(); return; }
    const composer = document.querySelector(
      "textarea, [contenteditable='true']") as HTMLElement | null;
    composer?.focus();
  }, 80);
}

function Chat({ snap, bridge }: { snap: ChatSnapshot; bridge: Bridge }) {
  const e = snap.employee;
  const msgs = snap.messages.filter((m) => m && typeof m.text === "string" && m.text !== "undefined");
  if (snap.emptyCreate)
    return (
      <div className="empty-create">
        <BrandAnchor className="empty-brand" />
        <h2 className="empty-welcome-t">欢迎来到贾维斯</h2>
        <p className="empty-welcome-p">第一位员工将成为 CEO，管理所有空间负责人，向你汇报。</p>
        <ol className="empty-steps" aria-label="三步开始">
          <li><button type="button" className="empty-step-link"
            onClick={() => bridge.onCreate()}><b>1</b>创建 CEO</button></li>
          <li><button type="button" className="empty-step-link"
            onClick={() => bridge.onGoModels()}><b>2</b>连接模型</button></li>
          <li className="empty-step-wait" title="先创建 CEO，再派第一个任务">
            <b>3</b>派第一个任务</li>
        </ol>
      </div>
    );
  const rows: ChatRow[] = [];
  if (snap.older?.hasMore) rows.push({ kind: "older" });
  for (const a of snap.approvals) rows.push({ kind: "approval", approval: a });
  msgs.forEach((_, i) => rows.push({ kind: "msg", index: i }));
  if (snap.suggestions.length > 0) rows.push({ kind: "suggest" });
  return (
    <VirtualRows
      count={rows.length}
      gap={12}
      estimateSize={(i) => (rows[i].kind === "msg" ? 76
        : rows[i].kind === "suggest" ? (msgs.length ? 52 : 340) : 48)}
      getItemKey={(i) => {
        const r = rows[i];
        return r.kind === "msg" ? "msg:" + r.index
          : r.kind === "approval" ? "approval:" + r.approval.requestId
          : r.kind;
      }}
      renderRow={(rowIndex) => {
        const r = rows[rowIndex];
        if (r.kind === "older")
          return (
            <div className="jc-older-row">
              <button type="button" className="chip" disabled={snap.older?.loading}
                onClick={() => bridge.onLoadOlder()}>
                {snap.older?.loading ? "正在加载更早消息…" : "加载更早消息"}
              </button>
            </div>
          );
        if (r.kind === "approval") {
          const a = r.approval;
          return (
            <div className="kindcard kind-approval" data-approval-id={a.requestId}>
              <div className="kk">审批请求{a.reserved ? " · 保留边界（Hughes 确认）" : ""}</div>
              {a.title}
              {a.detail && <div>{a.detail}</div>}
              <div className="acts">
                <button className="ok" onClick={() => { bridge.onDecidePermissionApproval(a.requestId, true); focusAfterApproval(a.requestId); }}>批准</button>
                <button className="no" onClick={() => { bridge.onDecidePermissionApproval(a.requestId, false); focusAfterApproval(a.requestId); }}>拒绝</button>
              </div>
            </div>
          );
        }
        if (r.kind === "suggest" && msgs.length > 0)
          return (
            <div className="suggest-row quick-actions" aria-label="快捷">
              <span className="quick-actions-lb">快捷</span>
              {snap.suggestions.map((t) => (
                <button className="chip suggest-chip" key={t} onClick={() => bridge.onSuggestion(t)}>{t}</button>
              ))}
            </div>
          );
        if (r.kind === "suggest")
          return (
            <div className="work-empty">
              {e ? (
                <span className={"work-empty-av av-anim-" + e.status}>
                  <img loading="lazy" decoding="async"
                    src={e.avatarSrc} alt={e.avatarAlt} />
                </span>
              ) : <BrandAnchor className="work-empty-brand" />}
              <h3 className="work-empty-t">
                {"想先做什么？"}
              </h3>
              <p className="work-empty-p">
                直接在下面说，或点一个建议开始。
              </p>
              <div className="suggest-row work-empty-suggest">
                {snap.suggestions.map((t) => (
                  <button className="chip suggest-chip" key={t} onClick={() => bridge.onSuggestion(t)}>{t}</button>
                ))}
              </div>
              {bridge.onWorkEntry && (
                <div className="work-empty-entries">
                  <button type="button" className="work-empty-entry"
                    onClick={() => bridge.onWorkEntry?.("tasks")}>
                    <b>查看全部任务</b><span>进度与详情 ›</span>
                  </button>
                  <button type="button" className="work-empty-entry"
                    onClick={() => bridge.onWorkEntry?.("results")}>
                    <b>成果文件</b><span>交付沉淀 ›</span>
                  </button>
                </div>
              )}
            </div>
          );
        const i = r.index;
        const m = msgs[i];
        if (m.kind && snap.kindLabels[m.kind]) {
          const [label, cls] = snap.kindLabels[m.kind];
          return (
            <div className={"kindcard " + cls}>
              <div className="kk">{label}</div>
              <MessageBody text={m.text} sources={m.sources} />
              {m.kind === "approval" && !m.decided ? (
                <div className="acts">
                  <button className="ok" onClick={() => bridge.onDecideApproval(i, true)}>批准</button>
                  <button className="no" onClick={() => bridge.onDecideApproval(i, false)}>拒绝</button>
                </div>
              ) : m.decided ? (
                <div className="kind-decided">{m.decided}</div>
              ) : m.kind === "notice" ? (
                <div className="acts">
                  <button className="ok" onClick={() => bridge.onGoModels()}>连接模型</button>
                </div>
              ) : null}
              <time>{m.time ?? ""}</time>
            </div>
          );
        }
        const prev = msgs[i - 1], next = msgs[i + 1];
        const cont = !!(prev && !prev.kind && prev.from === m.from);
        const tail = !(next && !next.kind && next.from === m.from);
        const time = tail ? <time>{m.time ?? ""}</time> : null;
        if (m.from === "me")
          return <div className={"msg me" + (cont ? " cont" : "")} key={i}><MsgActions index={i} bridge={bridge} /><div><div className="bub" dir={m.dir}>{m.text}</div><MsgReactions m={m} index={i} bridge={bridge} />{time}</div></div>;
        return (
          <div className={"msg" + (cont ? " cont" : "")}>
            {cont ? <div className="mav-sp" /> : (
              <div className={"mav av-anim-" + (e ? e.status : "idle")}>
                {e && <img loading="lazy" decoding="async" src={e.avatarSrc} alt={e.avatarAlt} />}
              </div>
            )}
            <MsgActions index={i} bridge={bridge} />
            <div>
              {!cont && <div className="who"><b>{e?.name ?? "AI 员工"}</b>{e ? " · " + e.role : ""}</div>}
              <div className="bub md" dir={m.dir}><MessageBody text={m.text} sources={m.sources} /></div>
              <MsgReactions m={m} index={i} bridge={bridge} />
              {time}
            </div>
          </div>
        );
      }}
    />
  );
}

// Transcript follow: only auto-scroll while following (OpenMausBot logic),
// replacing the old unconditional scrollTop=1e6 on every token.
export function followScroll(container: HTMLElement | null, state: { follow: TranscriptFollow }) {
  if (!container || state.follow.mode !== "following") return;
  // .stream/.ph-stream carry CSS scroll-behavior:smooth; following
  // must land instantly (same adaptation as the shell landBottom),
  // otherwise a long virtual transcript glides for seconds.
  container.scrollTo({ top: container.scrollHeight, behavior: "instant" as ScrollBehavior });
  // Virtual rows measure after mount and the total height settles
  // over the next frames; keep re-pinning (bounded) until the
  // height is stable so following lands at the true bottom.
  let last = container.scrollHeight, frames = 0;
  const pin = () => {
    if (state.follow.mode !== "following" || frames++ > 12) return;
    container.scrollTo({ top: container.scrollHeight, behavior: "instant" as ScrollBehavior });
    if (container.scrollHeight !== last) {
      last = container.scrollHeight;
      requestAnimationFrame(pin);
    }
  };
  requestAnimationFrame(pin);
}
export function noteUserScroll(container: HTMLElement, state: { follow: TranscriptFollow }) {
  const atEnd = container.scrollHeight - container.scrollTop - container.clientHeight < 80;
  state.follow = transitionTranscriptFollow(state.follow, { type: atEnd ? "reachedEnd" : "navigated" });
  return wantsJumpToLatest(state.follow);
}

const roots = new Map<string, Root>();
export function renderInto(id: string, node: React.ReactNode) {
  const el = document.getElementById(id);
  if (!el) return false;
  let root = roots.get(id);
  if (root && !el.firstChild) { try { root.unmount(); } catch { /* already gone */ } roots.delete(id); root = undefined; }
  if (!root || (root as any)._jcEl !== el) {
    root = createRoot(el);
    (root as any)._jcEl = el;
    roots.set(id, root);
  }
  // Synchronous commit: host code mounts nested islands (usage /
  // approval slots inside settings) and reads layout right after a
  // render; an async commit would race those mounts.
  flushSync(() => root.render(<>{node}</>));
  return true;
}

export function mountIslands(bridge: Bridge) {
  const api = {
    renderRoster(id: string, snap: RosterSnapshot) {
      return renderInto(id, <Roster snap={snap} bridge={bridge} />);
    },
    renderChat(id: string, snap: ChatSnapshot) {
      return renderInto(id, <Chat snap={snap} bridge={bridge} />);
    },
    followScroll, noteUserScroll,
    initialFollow: () => ({ follow: initialTranscriptFollow(true) }),
  };
  window.JarvisIslands = api;
  return api;
}
