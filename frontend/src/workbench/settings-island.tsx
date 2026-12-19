// Settings island: five groups (通用/Bot/权限/保险库/用量) plus the
// pages35 read-only cards (a-d), global_legacy claim, device pairing,
// ops/plugin/push/reminder rows that live inside those groups.
//
// Section/row form adapted from Rakazo bot-settings-sections
// (1cf4ae33, Apache-2.0), OpenMausBot SettingsPage (a6a2b8b4,
// Apache-2.0; enterprise/ never used), Paperclip settings/access
// surfaces (76e93e69, MIT), Hermes profiles/settings (f475d8c5, MIT)
// and OpenClaw config/usage shapes (66c4daa2, MIT, form only).
// JARVIS morphology kept: five-group nav, usage only in settings,
// approval tier + usage remain their own islands mounted into slots
// below. Business state stays with adapter/store and the host module
// states; this island renders structured snapshots and emits intents
// only — no HTML-string channel, no second state/event authority.
// Sidecar contract points: rendering = this island, state =
// adapter/store + host snapshots, events = live-updates single
// subscription; a Node sidecar must serve data behind the adapter,
// never a second frontend channel.
import React, { useState } from "react";
import { renderInto } from "./islands";

export interface P35CardSnap { busy: string; kind: string; text: string }
export interface SettingsSnapshot {
  cur: string; live: boolean;
  foldOpen: Record<string, boolean>;
  prefs: {
    datefmt: string; tz: string; motion: boolean; enterSend: boolean;
    pointChat: boolean; pointCombo: string; pointVoice: boolean;
  };
  apprDesc: string;
  ops: {
    loaded: boolean; busy: string; confirm: string; pair: string; err: string;
    health: string; about: string; version: string; update: string;
    backup: string; backups: { id: string; label: string }[];
    devices: string; revokes: { id: string; name: string }[];
    audit: string;
  } | null;
  plugin: {
    open: boolean; state: string; err: string;
    status: string; total: string; activated: string; pending: string;
    failed: string; note: string; failures: string[];
  };
  push: {
    label: string; detail: string; counts: string; busy: boolean;
    actions: { txt: string; act: string; disabled: boolean }[];
    msg: string; error: string;
  } | null;
  legacy: {
    live: boolean; loaded: boolean; loading: boolean; total: number;
    claimWindowDays: number; msg: string; error: string; busyId: string;
    spaces: { spaceId: string; name: string }[];
    items: {
      kind: string; id: string; preview: string; meta: string; body: string;
    }[];
  } | null;
  p35: {
    a: P35CardSnap; b: P35CardSnap; c: P35CardSnap; d: P35CardSnap;
    desktop: { url: string; label: string } | null;
  } | null;
  pair: {
    live: boolean; busy: string; code: string; codeMins: number;
    claimCode: string; claimResult: string; claimError: string;
    error: string; syncText: string;
    devices: null | {
      id: string; name: string; revoked: boolean; canRevoke: boolean;
      meta: string;
      binds: { agentId: string; label: string; space: string }[];
      candidates: { id: string; label: string }[];
      bindSel: string; bindMsg: string; bindError: string;
      candNote: string;
    }[];
  } | null;
  reminder: {
    live: boolean; loading: boolean; error: string;
    reminders: { id: string; name: string; sub: string }[];
    routines: { id: string; name: string; sub: string }[];
  } | null;
}
export interface SettingsBridge {
  onGroup(g: string): void;
  onFold(id: string, open: boolean): void;
  onPref(key: string, value: string): void;
  onTogglePref(key: string): void;
  onGo(view: string): void;
  onSimple(act: string): void;
  onImport(file: File): void;
  onOps(act: string, id: string): void;
  onPlugin(act: string, open: boolean): void;
  onPush(act: string): void;
  onLegacy(act: string, kind: string, id: string, spaceId: string): void;
  onP35(group: string, kind: string, value: string): void;
  onPair(act: string, a: string, b: string): void;
  onReminder(act: string, values: Record<string, string>): void;
}

const GROUPS: [string, string][] = [
  ["general", "通用"], ["bot", "Bot"], ["perm", "权限"],
  ["vault", "保险库"], ["usage", "用量"],
];
function Tag({ t }: { t: string }) { return <span className="set-tag">{t}</span>; }
function Line({ t, d, children }: {
  t: string; d: string; children?: React.ReactNode;
}) {
  return (
    <div className="set-line"><div><b>{t}</b><span>{d}</span></div>
      <div className="set-ctl">{children}</div></div>
  );
}
function Fold({ id, summary, snap, bridge, defaultOpen, children }: {
  id: string; summary: React.ReactNode; snap: SettingsSnapshot;
  bridge: SettingsBridge; defaultOpen?: boolean; children: React.ReactNode;
}) {
  const open = snap.foldOpen[id] ?? !!defaultOpen;
  return (
    <details className="adv-fold" open={open}
      onToggle={(e) => bridge.onFold(id, (e.target as HTMLDetailsElement).open)}>
      <summary>{summary}</summary>{children}
    </details>
  );
}
function SetRow({ label, sub, children }: {
  label: string; sub: string; children?: React.ReactNode;
}) {
  return (
    <div className="set-row"><div className="tx"><b>{label}</b>
      <small>{sub}</small></div>{children}</div>
  );
}

function OpsRows({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const o = snap.ops;
  if (!snap.live || !o)
    return <Line t="关于" d="JARVIS 2.0 · 演示状态：单文件预览未连接后端，健康 / 备份 / 审计 / 设备连接后显示真实状态"><Tag t="演示" /></Line>;
  const btn = (act: string, txt: string, id = "", dis = false) => (
    <button className="set-btn" disabled={dis} onClick={() => bridge.onOps(act, id)}>{txt}</button>
  );
  return (
    <>
      <Line t="系统健康" d={o.health}>{btn("refresh", "刷新")}</Line>
      <Line t="关于" d={o.about}>{btn("copyver", "复制版本")}</Line>
      <Line t="更新" d={o.update}>
        {btn("check", o.busy === "check" ? "检查中…" : "检查更新", "", o.busy === "check")}
      </Line>
      <Line t="备份" d={o.backup}>{btn("backup", "立即备份")}{btn("drill", "恢复演练")}</Line>
      {o.backups.map((b) => (
        <Line key={b.id} t={"备份 " + b.id} d={b.label}>
          {o.confirm === "restore:" + b.id
            ? <>{btn("restore", "确认恢复", b.id)}{btn("cancel", "取消")}</>
            : btn("restore-ask", "恢复", b.id)}
        </Line>
      ))}
      <Line t="设备" d={o.devices}>
        {btn("pair", "生成配对码")}{o.pair && <Tag t={"配对码 " + o.pair} />}
      </Line>
      {o.revokes.map((d) => (
        <Line key={d.id} t={"撤销 " + d.name} d="撤销后该设备立即失效">
          {o.confirm === "revoke:" + d.id
            ? <>{btn("revoke", "确认撤销", d.id)}{btn("cancel", "取消")}</>
            : btn("revoke-ask", "撤销", d.id)}
        </Line>
      ))}
      <Line t="审计记录" d={o.audit}>{btn("refresh", "刷新")}</Line>
      <Line t="诊断包" d="导出日志与版本信息，自动剔除密钥">{btn("diag", "导出诊断包")}</Line>
      {o.err && <Line t="提示" d={o.err} />}
    </>
  );
}

function PluginFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.plugin;
  return (
    <details className="adv-group" open={snap.foldOpen.plugin ?? p.open}
      onToggle={(e) => bridge.onPlugin("toggle", (e.target as HTMLDetailsElement).open)}>
      <summary>插件启动状态</summary>
      <div className="plugin-rows">
        {p.state === "live" ? (
          <>
            状态：{p.status}
            <br />插件总数 {p.total} · 已激活 {p.activated} · 待激活 {p.pending} · 激活失败 {p.failed}
            {p.note && <p className="sub">{p.note}</p>}
            {p.failures.map((f, i) => <React.Fragment key={i}><br />{f}</React.Fragment>)}
          </>
        ) : (
          <>
            <p className="sub" role={p.state === "err" ? "alert" : undefined}>{p.note}</p>
            {p.state === "err" && (
              <button className="set-btn" onClick={() => bridge.onPlugin("retry", true)}>重试</button>
            )}
          </>
        )}
      </div>
    </details>
  );
}

function PushRow({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.push;
  if (!p) return null;
  return (
    <>
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div><b>系统推送（这台设备）</b> <span className="chip">{p.label}</span>
          <span>{p.detail}{p.counts ? " " + p.counts : ""}</span></div>
        <div className="set-ctl">
          {p.actions.map((a) => (
            <button key={a.act + a.txt} className="chip" disabled={a.disabled || p.busy}
              onClick={() => bridge.onPush(a.act)}>{p.busy ? "处理中…" : a.txt}</button>
          ))}
        </div>
      </div>
      {p.msg && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.msg}</p>}
      {p.error && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.error}</p>}
    </>
  );
}

function LegacyFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const l = snap.legacy;
  const [sel, setSel] = useState<Record<string, string>>({});
  if (!l) return null;
  const head = "未归属记忆认领" + (l.live && l.loaded ? " · " + l.total + " 条待认领" : "");
  return (
    <Fold id="legacy" summary={head} snap={snap} bridge={bridge}
      defaultOpen={l.items.length > 0 || !!l.error}>
      <div className="card">
        {!l.live ? (
          <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
            原型模式未连接后端，连接后在这里查看和认领未归属记忆。</p>
        ) : (
          <>
            <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
              这些是还没有归属空间的旧记忆。登记后 {l.claimWindowDays} 天内可在此认领；
              满 {l.claimWindowDays} 天未认领的，默认不可见（旧视图不再显示），但数据保留、
              绝不自动删除。认领到某个空间后，它归该空间所有并恢复可见。</p>
            {l.msg && <p className="sub" style={{ marginTop: "var(--sp-2)" }} role="status">{l.msg}</p>}
            {l.error ? (
              <p className="sub" style={{ marginTop: "var(--sp-2)" }}>读取失败：{l.error}{" "}
                <button className="chip" onClick={() => bridge.onLegacy("load", "", "", "")}>重试</button></p>
            ) : l.loading || !l.loaded ? (
              <p className="sub" style={{ marginTop: "var(--sp-2)" }}>正在从后端读取待认领清单…</p>
            ) : !l.items.length ? (
              <p className="sub" style={{ marginTop: "var(--sp-2)" }}>暂无待认领记忆。</p>
            ) : (
              <>
                {!l.spaces.length && (
                  <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                    还没有可认领到的空间，先创建一个空间再回来认领。</p>
                )}
                {l.items.map((it) => {
                  const key = it.kind + ":" + it.id;
                  const busy = l.busyId === key;
                  return (
                    <div className="set-row" key={key}
                      style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
                      <div className="tx" style={{ flex: "1 1 220px", minWidth: 0 }}>
                        <b>{it.preview}</b><small>{it.meta}</small>
                        {it.body && <small>{it.body}</small>}
                      </div>
                      <span style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                        <label style={{ fontSize: "var(--fs-13)", color: "var(--ink2)" }}>认领到{" "}
                          <select className="set-sel" aria-label="认领到的空间"
                            disabled={!l.spaces.length || busy}
                            value={sel[key] ?? (l.spaces[0]?.spaceId ?? "")}
                            onChange={(e) => setSel({ ...sel, [key]: e.target.value })}>
                            {l.spaces.map((s) => (
                              <option key={s.spaceId} value={s.spaceId}>{s.name}</option>
                            ))}
                          </select>
                        </label>
                        <button className="chip" disabled={busy || !l.spaces.length}
                          onClick={() => bridge.onLegacy("claim", it.kind, it.id,
                            sel[key] ?? (l.spaces[0]?.spaceId ?? ""))}>
                          {busy ? "认领中…" : "认领到此空间"}</button>
                      </span>
                    </div>
                  );
                })}
                {l.total > l.items.length && (
                  <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                    共 {l.total} 条，这里先显示 {l.items.length} 条；认领后清单会自动刷新。</p>
                )}
              </>
            )}
            <p style={{ marginTop: "var(--sp-2)" }}>
              <button className="chip" onClick={() => bridge.onLegacy("load", "", "", "")}>
                刷新清单</button></p>
          </>
        )}
      </div>
    </Fold>
  );
}

const P35_ROWS: Record<string, { title: string; rows: [string, string, string][] }> = {
  a: { title: "例行 · 提醒 · 收件箱 · 治理 · 验证", rows: [
    ["routines", "例行程序", "定时例行真列表（新建/启停/手动跑已接后端接口）"],
    ["reminders", "提醒", "待办提醒真列表"],
    ["inbox", "收件箱与通知", "统一收件箱未读汇总"],
    ["governance", "治理状态", "全局暂停/急停状态（急停动作需确认流程，不在此小卡触发）"],
  ] },
  b: { title: "能力 · 记忆 · 知识 · 文件 · 关于 · 系统状态", rows: [
    ["skills", "能力中心", "后端技能真列表（启停/绑定/审计已接后端接口，风险确认走后端门）"],
    ["memory", "记忆", "记忆条目真列表（搜索/分层/决定/导出/遗忘已接后端接口）"],
    ["knowledge", "知识中心", "知识库状态与文档真列表（检索/企业知识已接后端接口）"],
    ["files", "文件", "文件空间真目录（搜索/三库搜索已接后端接口）"],
    ["about", "关于与隐私", "版本与许可证真信息（出站清单已接后端接口）"],
    ["diagnostics", "系统状态", "宿主健康真测量（身份总览已接后端接口）"],
  ] },
  c: { title: "连接 · 操作台 · 白名单 · 备份 · 共享话题 · 支持 · 我的数据 · 运行概况 · 总览 · 自改审查", rows: [
    ["connections", "连接中心", "服务真列表（OAuth/撤销/可见员工/token 连接已接后端接口）"],
    ["ops", "操作台", "今日用量等四数字真汇总（舰队/账本/日报/锁/预算已接后端接口）"],
    ["allowlist", "主机命令白名单", "允许项真列表（新增/回滚需确认流程，已接后端接口）"],
    ["backup", "备份与恢复", "后端备份真状态（立即备份/恢复/迁移包已接后端接口）"],
    ["shared", "共享话题", "多员工共享话题真列表（新建/发言/交接已接后端接口）"],
    ["support", "反馈与支持", "支持工单真列表（提交反馈/关闭工单已接后端接口）"],
    ["mydata", "我的数据", "用量规则真查看（导出/删除预览+确认已接后端接口）"],
    ["operations", "运行概况", "汇总与告警真数据（分析/指标/就绪检查已接后端接口）"],
    ["overview", "总览", "员工名册真数据（动态/待审批/生产预检已接后端接口）"],
    ["selfmod", "自改审查", "自改提案真列表（确认链已接后端接口，不在此小卡批准）"],
  ] },
  d: { title: "保险库 · 时区 · 全局搜索 · 主机健康 · 桌面版 · 设置聚合", rows: [
    ["vault", "保险库（后端凭据库）", "锁定态与掩码条目真查看（锁/解锁/增删/生成密码/掩码导出已接后端接口，完整凭据不在此显示）"],
    ["timezone", "时区与账号设置", "后端时区/语言/摘要/成本路由真查看（保存时区已接后端接口）"],
  ] },
};
function P35Card({ group, snap, bridge }: {
  group: "a" | "b" | "c" | "d"; snap: SettingsSnapshot; bridge: SettingsBridge;
}) {
  const p = snap.p35;
  const [runId, setRunId] = useState("");
  const [q, setQ] = useState("");
  if (!p) return null;
  const st = p[group];
  const def = P35_ROWS[group];
  const note = (kind: string) => st.kind === kind && st.text
    ? <p className="sub p35-note" role="status">{st.text}</p> : null;
  const viewBtn = (kind: string, txt = "查看", value = "") => (
    <button className="chip" disabled={!!st.busy}
      aria-expanded={st.kind === kind && !!st.text}
      onClick={() => bridge.onP35(group, kind, value)}>
      {st.busy === kind ? "读取中…" : txt}</button>
  );
  return (
    <Fold id={"p35" + group} summary={def.title} snap={snap} bridge={bridge}>
      <div className="card">
        {def.rows.map(([kind, label, sub]) => (
          <React.Fragment key={kind}>
            <SetRow label={label} sub={sub}>{viewBtn(kind)}</SetRow>{note(kind)}
          </React.Fragment>
        ))}
        {group === "a" && (
          <>
            <SetRow label="验证交付清单" sub="按任务编号查看交付验证项">
              <input className="p35-run" placeholder="任务编号" aria-label="任务编号"
                style={{ maxWidth: 150 }} value={runId}
                onChange={(e) => setRunId(e.target.value)} />
              {viewBtn("verification", "查看", runId)}
            </SetRow>{note("verification")}
          </>
        )}
        {group === "d" && (
          <>
            <SetRow label="全局搜索" sub="员工/会话/文件/记忆四源真搜索，单源失败明示（历史/收藏/快捷键为本机，未做）">
              <input className="p35d-q" placeholder="搜索词" aria-label="全局搜索词"
                style={{ maxWidth: 150 }} value={q}
                onChange={(e) => setQ(e.target.value)} />
              {viewBtn("search", "搜索", q)}
            </SetRow>{note("search")}
            <SetRow label="主机健康" sub="CPU/内存/磁盘/网关真测量（测量不可用显示 —，不伪造数值）">
              {viewBtn("health")}</SetRow>{note("health")}
            <SetRow label="桌面版下载" sub="无后端契约，纯外链（网页端入口；桌面壳/手机端隐藏未做）">
              {p.desktop && (
                <a className="chip" href={p.desktop.url} target="_blank" rel="noreferrer">
                  {p.desktop.label}</a>
              )}
            </SetRow>
            <SetRow label="设置聚合" sub="通知/日期格式/字体/快捷键为本机偏好，无后端同步；版本真查看">
              {viewBtn("e6")}</SetRow>{note("e6")}
          </>
        )}
      </div>
    </Fold>
  );
}

function PairFold({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.pair;
  if (!p) return null;
  const busy = !!p.busy;
  return (
    <Fold id="pair" summary="手机与设备配对" snap={snap} bridge={bridge}>
      <div className="card">
        {!p.live ? (
          <>
            <p className="sub">原型模式未连接后端，连接后在这里生成配对码、输入配对码配对、
              管理已配对设备，不显示假数据。</p>
            <SetRow label="输入配对码" sub="原型模式未连接，输入与配对按钮已禁用；连接后端后在手机或桌面输入电脑上生成的配对码。">
              <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <input className="set-sel" style={{ maxWidth: 150 }}
                  aria-label="配对码（原型模式未连接）" placeholder="8 位配对码" disabled />
                <button className="chip" disabled>配对</button></span>
            </SetRow>
            <div className="set-row" style={{ flexWrap: "wrap" }}>
              <div className="tx" style={{ minWidth: 150 }}><b>绑定员工到设备</b>
                <small>原型模式未连接，绑定选择与按钮已禁用；连接后端后在这里把已配对设备绑定到员工，设备断连/恢复只通知绑定员工。</small></div>
              <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <select className="set-sel" style={{ maxWidth: 170 }}
                  aria-label="选择要绑定的员工（原型模式未连接）" disabled>
                  <option>选择员工</option></select>
                <button className="chip" disabled>绑定</button></span>
            </div>
          </>
        ) : (
          <>
            {p.code ? (
              <div className="set-row"><div className="tx">
                <b style={{ fontSize: 26, letterSpacing: 6, fontVariantNumeric: "tabular-nums" }}>
                  {p.code}</b>
                <small>一次性配对码，约 {p.codeMins} 分钟内有效；在手机设置「手机与设备配对」里输入。生成新码会作废旧码。</small>
              </div>
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("gen", "", "")}>重新生成</button></div>
            ) : (
              <SetRow label="生成配对码" sub="8 位一次性码，5 分钟有效；手机经同一 Wi-Fi 的中继配对，网关不对外开放。">
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("gen", "", "")}>
                  {p.busy === "gen" ? "生成中…" : "生成配对码"}</button>
              </SetRow>
            )}
            <SetRow label="输入配对码" sub="输入另一台设备（电脑）上生成的 8 位一次性配对码完成配对；经手机中继到达时自动与中继设备绑定为同一台，绑定结果会明示。">
              <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <input className="set-sel" style={{ maxWidth: 150, letterSpacing: 3 }}
                  aria-label="配对码" placeholder="8 位配对码" maxLength={32}
                  inputMode="numeric" autoComplete="one-time-code" value={p.claimCode}
                  onChange={(e) => bridge.onPair("claim-input", e.target.value, "")}
                  onKeyDown={(e) => { if (e.key === "Enter") bridge.onPair("claim", "", ""); }} />
                <button className="chip" disabled={busy}
                  onClick={() => bridge.onPair("claim", "", "")}>
                  {p.busy === "claim" ? "配对中…" : "配对"}</button></span>
            </SetRow>
            {p.claimResult && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.claimResult}</p>}
            {p.claimError && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.claimError}</p>}
            {p.devices === null ? (
              <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                {p.busy === "load" ? "正在读取已配对设备…" : "已配对设备尚未读取。"}</p>
            ) : !p.devices.length ? (
              <p className="sub" style={{ marginTop: "var(--sp-2)" }}>
                暂无已配对设备。手机配对后会出现在这里，可随时撤销。</p>
            ) : p.devices.map((d) => (
              <React.Fragment key={d.id}>
                <div className="set-row"><div className="tx"><b>{d.name}</b>
                  {d.revoked && <> <span className="vault-badge">已撤销</span></>}
                  <small>{d.meta}</small></div>
                  {d.revoked ? null : d.canRevoke ? (
                    <button className="chip" disabled={busy}
                      style={{ background: "#d33", color: "#fff", borderColor: "#d33" }}
                      onClick={() => bridge.onPair("revoke", d.id, "")}>
                      {p.busy === "revoke:" + d.id ? "撤销中…" : "撤销"}</button>
                  ) : <span className="sub">仅 Hughes 可撤销</span>}
                </div>
                {d.binds.map((b) => (
                  <SetRow key={b.agentId} label={"已绑定员工：" + b.label}
                    sub={b.space + " · 设备真实断连/恢复只通知绑定员工"}>
                    <button className="chip" disabled={busy}
                      onClick={() => bridge.onPair("unbind", d.id, b.agentId)}>
                      {p.busy === "unbind:" + d.id + ":" + b.agentId ? "解绑中…" : "解绑"}</button>
                  </SetRow>
                ))}
                {!d.revoked && (
                  <div className="set-row" style={{ flexWrap: "wrap" }}>
                    <div className="tx" style={{ minWidth: 150 }}>
                      <b>绑定员工到这台设备</b><small>{d.candNote}</small></div>
                    <span style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                      <select className="set-sel" style={{ maxWidth: 210 }}
                        aria-label="选择要绑定的员工" disabled={busy || !d.candidates.length}
                        value={d.bindSel}
                        onChange={(e) => bridge.onPair("bind-sel", d.id, e.target.value)}>
                        <option value="">选择员工</option>
                        {d.candidates.map((c) => (
                          <option key={c.id} value={c.id}>{c.label}</option>
                        ))}
                      </select>
                      <button className="chip" disabled={busy || !d.candidates.length}
                        onClick={() => bridge.onPair("bind", d.id, "")}>
                        {p.busy === "bind:" + d.id ? "绑定中…" : "绑定"}</button>
                    </span>
                  </div>
                )}
                {d.bindMsg && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{d.bindMsg}</p>}
                {d.bindError && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{d.bindError}</p>}
              </React.Fragment>
            ))}
            {p.error && <p className="sub" style={{ marginTop: "var(--sp-2)" }}>{p.error}</p>}
            <SetRow label="跨设备同步核对" sub={p.syncText}>
              <button className="chip" onClick={() => bridge.onPair("sync", "", "")}>
                核对同步</button>
            </SetRow>
            <SetRow label="刷新设备列表" sub="撤销后该设备令牌立即失效，手机会被挡回配对页。">
              <button className="chip" disabled={busy}
                onClick={() => bridge.onPair("load", "", "")}>刷新</button>
            </SetRow>
          </>
        )}
      </div>
    </Fold>
  );
}

function ReminderRows({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const r = snap.reminder;
  const [vals, setVals] = useState<Record<string, string>>({});
  if (!r) return null;
  const inp = (k: string, ph: string) => (
    <input className="set-in" placeholder={ph} style={{ minHeight: 44 }}
      value={vals[k] ?? ""} onChange={(e) => setVals({ ...vals, [k]: e.target.value })} />
  );
  const list = (rows: { id: string; name: string; sub: string }[], kind: string) =>
    rows.length ? rows.map((x) => (
      <Line key={kind + x.id} t={x.name} d={x.sub}>
        <button className="chip"
          onClick={() => bridge.onReminder("delete", { kind, id: x.id })}>删除</button>
      </Line>
    )) : (
      <p className="sub">{r.live
        ? (r.loading ? "正在从后端读取…" : "暂无")
        : "原型模式未连接后端，连接后在这里新建，不显示假数据。"}</p>
    );
  return (
    <>
      <Line t="提醒与例程" d="在当前空间创建就归当前空间；全部空间创建为全局" />
      {r.error && <p className="sub" role="alert">{r.error}</p>}
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div><b>新建提醒</b><span>例如「明天下午3点提醒我开会」</span></div>
        <div className="set-ctl">{inp("reminderText", "提醒内容")}
          <button className="set-btn"
            onClick={() => bridge.onReminder("create-reminder", vals)}>新建提醒</button></div>
      </div>
      {list(r.reminders, "reminder")}
      <div className="set-line" style={{ flexWrap: "wrap" }}>
        <div><b>新建例程</b><span>名字、时间、要做的事</span></div>
        <div className="set-ctl">
          {inp("routineName", "例程名字")}{inp("routineWhen", "每天早上8点")}
          {inp("routineAction", "要做的事")}
          <button className="set-btn"
            onClick={() => bridge.onReminder("create-routine", vals)}>新建例程</button></div>
      </div>
      {list(r.routines, "routine")}
    </>
  );
}

function General({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  const p = snap.prefs;
  const toggle = (key: string, on: boolean) => (
    <button className="set-btn" onClick={() => bridge.onTogglePref(key)}>
      {on ? "已开启" : "已关闭"}</button>
  );
  return (
    <>
      <div className="card"><div className="k">外观</div>
        <Line t="主题" d="浅色 · 深色外观未接通，暂不可切换"><Tag t="浅色" /></Line>
        <Line t="语言" d="界面语言">
          <select className="set-sel" defaultValue="简体中文"
            onChange={(e) => bridge.onPref("jarvis-lang", e.target.value)}>
            <option>简体中文</option><option disabled>English · 未接通</option>
          </select>
        </Line>
        <Line t="日期格式" d="通知、生日等日期按此显示">
          <select className="set-sel" aria-label="日期格式" value={p.datefmt}
            onChange={(e) => bridge.onPref("jarvis-datefmt", e.target.value)}>
            <option value="iso">2026-12-19（年-月-日）</option>
            <option value="cn">2026年12月19日</option>
            <option value="us">12/19/2026（月/日/年）</option>
          </select>
        </Line>
        <Line t="时区" d="排期与提醒使用的时区">
          <select className="set-sel" aria-label="时区" value={p.tz}
            onChange={(e) => bridge.onPref("jarvis-tz", e.target.value)}>
            {["America/Tijuana", "Asia/Shanghai", "Asia/Hong_Kong", "UTC"].map((z) => (
              <option key={z}>{z}</option>
            ))}
          </select>
        </Line>
        <Line t="界面动画" d="减少界面动画">{toggle("jarvis-reduce-motion", p.motion)}</Line>
      </div>
      <div className="card"><div className="k">通知与输入</div>
        <Line t="通知提醒" d="做完了 / 卡住了 / 要你拍板 / 预算提醒">
          <button className="set-btn" onClick={() => bridge.onSimple("search")}>搜索</button>
          <button className="set-btn" onClick={() => bridge.onSimple("notify")}>通知中心</button>
        </Line>
        <PushRow snap={snap} bridge={bridge} />
        <Line t="回车发送" d="输入框按回车发送消息">
          {toggle("jarvis-enter-send", p.enterSend)}</Line>
        <Line t="快捷键" d="Ctrl/⌘ K 全局搜索 · Esc 关闭弹窗" />
      </div>
      <Fold id="point" summary="指点聊天" snap={snap} bridge={bridge}>
        <div className="card">
          <Line t="键盘快捷键唤起" d="指向屏幕内容时，无需动手即可与 Bot 对话">
            {toggle("jarvis-point-chat", p.pointChat)}</Line>
          <Line t="快捷键组合" d="唤起后点击任意内容带入聊天框">
            <select className="set-sel" aria-label="指点聊天快捷键" value={p.pointCombo}
              onChange={(e) => bridge.onPref("jarvis-point-combo", e.target.value)}>
              <option value="alt-space">Alt + Space</option>
              <option value="ctrl-space">Ctrl + Space</option>
              <option value="alt-j">Alt + J</option>
            </select>
          </Line>
          <Line t="打开指点聊天时发起语音聊天" d="唤起并点选内容后自动开始语音输入">
            {toggle("jarvis-point-voice", p.pointVoice)}</Line>
          <Line t="试一试" d="立即打开指点聊天">
            <button className="set-btn" onClick={() => bridge.onSimple("point-open")}>打开</button>
          </Line>
        </div>
      </Fold>
      <Fold id="system" summary="系统" snap={snap} bridge={bridge}>
        <div className="card">
          <OpsRows snap={snap} bridge={bridge} />
          <Line t="版本更新" d="检查新版本，只检查不自动安装">
            {snap.live
              ? <button className="set-btn" onClick={() => bridge.onOps("check", "")}>检查更新</button>
              : <Tag t="未连接" />}
          </Line>
          <PluginFold snap={snap} bridge={bridge} />
        </div>
      </Fold>
      <P35Card group="a" snap={snap} bridge={bridge} />
      <P35Card group="b" snap={snap} bridge={bridge} />
      <P35Card group="c" snap={snap} bridge={bridge} />
      <P35Card group="d" snap={snap} bridge={bridge} />
      <LegacyFold snap={snap} bridge={bridge} />
      <PairFold snap={snap} bridge={bridge} />
      <Fold id="data" summary="数据与隐私" snap={snap} bridge={bridge}>
        <div className="card">
          <Line t="导出 Bot" d="导出员工名单，不含密钥">
            <button className="set-btn" onClick={() => bridge.onSimple("export")}>导出</button>
          </Line>
          <Line t="清除本机演示数据" d="清掉本机员工名单与偏好，后端数据不受影响">
            <button className="set-btn" onClick={() => bridge.onSimple("clear-local")}>清除</button>
          </Line>
        </div>
      </Fold>
    </>
  );
}

function SettingsPage({ snap, bridge }: { snap: SettingsSnapshot; bridge: SettingsBridge }) {
  return (
    <div className="set-wrap">
      <nav className="set-nav">
        {GROUPS.map(([g, label]) => (
          <button key={g} type="button" className={snap.cur === g ? "on" : ""}
            onClick={() => bridge.onGroup(g)}>{label}</button>
        ))}
      </nav>
      <div>
        {snap.cur === "general" && <General snap={snap} bridge={bridge} />}
        {snap.cur === "bot" && (
          <div className="set-card">
            <Line t="导入 Bot" d="从文件导入员工名单">
              {snap.live
                ? <><Tag t="未接通" /><button className="set-btn" disabled>导入</button></>
                : (
                  <label className="set-btn">导入
                    <input type="file" accept=".json" hidden
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) bridge.onImport(f);
                      }} />
                  </label>
                )}
            </Line>
            <Line t="默认模型" d="新 Bot 使用的模型">
              <button className="set-btn" onClick={() => bridge.onGo("models")}>连接模型</button>
            </Line>
            <Line t="记忆范围" d="每位 Bot 私有记忆，空间内隔离"><Tag t="私有" /></Line>
            <Line t="定时任务" d="定时与重复任务">
              <button className="set-btn" onClick={() => bridge.onSimple("routines")}>
                打开定时任务</button>
            </Line>
            <ReminderRows snap={snap} bridge={bridge} />
            <Line t="导出 Bot" d="导出员工名单，不含密钥">
              <button className="set-btn" onClick={() => bridge.onSimple("export")}>导出</button>
            </Line>
            <Line t="员工电脑" d="在对话右侧看员工电脑画面">
              <button className="set-btn" onClick={() => bridge.onGo("chat")}>查看电脑</button>
            </Line>
          </div>
        )}
        {snap.cur === "perm" && (
          <div className="set-card">
            <Line t="审批" d={snap.apprDesc}><span id="apprTierIsland" /></Line>
            <Line t="例外名单" d="对外发送 / 发布、付款、购买、合同、支出、API Key 始终先批准">
              <Tag t="恒先问" /></Line>
            <Line t="应用权限" d="已连接应用的授权范围">
              <button className="set-btn" onClick={() => bridge.onGo("apps")}>打开连接应用</button>
            </Line>
            <Line t="设备" d="手机与手表等设备授权">
              <Tag t="未接通" /><button className="set-btn" disabled>管理设备</button>
            </Line>
          </div>
        )}
        {snap.cur === "vault" && (
          <div className="set-card">
            <Line t="保险库" d="登录信息 · 支付 · 联系信息 · 环境密钥。员工使用须经你批准，明文不回传，密钥只写不回显。">
              <button className="set-btn" onClick={() => bridge.onGo("vault")}>打开保险库</button>
            </Line>
          </div>
        )}
        {snap.cur === "usage" && (
          <div className="set-card"><div id="setUsageIsland" /></div>
        )}
      </div>
    </div>
  );
}

export function mountSettingsIsland(
  el: HTMLElement, snap: SettingsSnapshot, bridge: SettingsBridge,
) {
  return renderInto(el.id, <SettingsPage snap={snap} bridge={bridge} />);
}
