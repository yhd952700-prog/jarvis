// Connect-model island: subscription (OAuth) + API Key dual-path wizard.
//
// Logic adapted from Paperclip ConnectionSetupFlow (MIT, commit 76e93e69:
// step gallery|key|success + OAuthConnectPhase entry|starting|redirecting|
// error state machine) and Rakazo use-model-connection-form (Apache-2.0,
// commit 1cf4ae33: key held only in form state, cleared when switching
// provider, model discovery with stale-result guard). JARVIS appearance and
// backend contracts are kept: state authority stays with the adapter/store
// bridge; this island renders a structured snapshot, owns only wizard form
// state, and emits intents. The API Key lives only in component state, is
// sent once to the backend bridge (backend-encrypted storage), is cleared
// after discover/submit, and is never persisted, logged, or echoed.
import React, { useRef, useState } from "react";
import { FormSelect } from "./form-island";
import { renderInto } from "./islands";

export interface ConnectModel {
  id: string; pk: string; isGlobal: boolean; isFallback: boolean;
}
export interface ConnectProvider {
  id: string; name: string; type: string; protocol: string;
  baseUrl: string; modelId: string; models: ConnectModel[];
  state: string; stateLabel: string; stateColor: string;
  credentialPresent: boolean; isMock: boolean; authKind: string;
  modelPk: string; isGlobal: boolean; isFallback: boolean;
  error: { code: string; message: string } | null;
  ownershipLabel: string; ownershipScope: string; spaceId: string;
}
export interface ConnectSnapshot {
  live: boolean;
  // Subscription entry honesty: supported=null while presets are still
  // loading, false when the backend offers no entry for that provider
  // (no usable Client ID) — the button must say so, never imply OAuth
  // will start.
  subs: { name: string; supported: boolean | null }[];
  notice: { kind: string; text: string } | null;
  providers: ConnectProvider[];
  providerTypes: [string, string][];
  spaces: { spaceId: string; name: string; current: boolean }[];
  defaultSpaceId: string;
}
export interface KeyForm {
  type: string; name: string; baseUrl: string; protocol: string;
  spaceId: string;
  apiKey: string; modelId: string;
  // Prototype only: a key was provided earlier in this wizard session
  // (the value itself was cleared and never stored).
  keyPresent?: boolean;
}
export interface CustomSubForm {
  name: string; authorizationUrl: string; tokenUrl: string;
  clientId: string; scopes: string; issuer: string; baseUrl: string;
  protocol: string; spaceId: string;
}
export interface ConnectBridge {
  onDismissNotice(): void;
  onSubConnect(name: string, form: { clientId: string; redirectUri: string; spaceId: string }): void;
  onCustomSub(form: CustomSubForm): void;
  onOidcFill(issuer: string): Promise<{ authorizationUrl: string; tokenUrl: string; scopes: string }>;
  onDiscoverKey(form: KeyForm): Promise<{ models: string[]; note?: string; error?: string }>;
  onAddProvider(form: KeyForm): Promise<void>;
  onTest(id: string): void;
  onDiscoverSaved(id: string): void;
  onRefreshOAuth(id: string): void;
  onSetGlobal(id: string, modelPk: string): void;
  onSetFallback(id: string, modelPk: string): void;
  onToggle(id: string): void;
  onRemove(id: string): void;
  onSaveOwnership(id: string, spaceId: string): void;
}

// Wizard state machine (Paperclip ConnectionSetupFlow shape): choose a path,
// then key discovery / submit / OAuth start, ending in done or error.
// Invalid transitions are no-ops so double clicks cannot double-submit.
export type ConnectPhase =
  | "choose" | "discovering" | "discovered" | "submitting"
  | "oauth-starting" | "done" | "error";
export type ConnectEvent =
  | "discover" | "discovered" | "submit" | "oauth" | "succeed" | "fail" | "reset";
export function transitionConnect(phase: ConnectPhase, event: ConnectEvent): ConnectPhase {
  if (event === "reset") return "choose";
  switch (phase) {
    case "choose":
    case "discovered":
    case "error":
    case "done":
      if (event === "discover") return "discovering";
      if (event === "submit") return "submitting";
      if (event === "oauth") return "oauth-starting";
      return phase;
    case "discovering":
      if (event === "discovered") return "discovered";
      if (event === "fail") return "error";
      return phase;
    case "submitting":
    case "oauth-starting":
      if (event === "succeed") return "done";
      if (event === "fail") return "error";
      return phase;
  }
}


function SpaceSelect({ id, label, value, spaces, onChange }: {
  id?: string; label: string; value: string;
  spaces: ConnectSnapshot["spaces"]; onChange(v: string): void;
}) {
  return (
    <FormSelect id={id} className="set-sel" aria-label={label} value={value}
      style={{ maxWidth: 230, minHeight: 44 }} onValueChange={(v) => onChange(v)} searchable>
      <option value="">所有空间都能用</option>
      {spaces.map((s) => (
        <option key={s.spaceId} value={s.spaceId}>
          空间「{s.name}」{s.current ? "（当前）" : ""}
        </option>
      ))}
    </FormSelect>
  );
}

function ProviderCard({ p, snap, bridge }: {
  p: ConnectProvider; snap: ConnectSnapshot; bridge: ConnectBridge;
}) {
  const [spaceId, setSpaceId] = useState(p.spaceId);
  return (
    <div className="card" data-provider={p.id}>
      <div style={{ display: "flex", alignItems: "center", gap: "var(--sp-3)", flexWrap: "wrap" }}>
        <b style={{ fontSize: "var(--fs-17)", flex: 1 }}>{p.name}</b>
        <span className="mh-badge" style={{ color: p.stateColor, borderColor: p.stateColor }}>{p.stateLabel}</span>
      </div>
      <div className="mh-meta">
        类型 {p.type} · 协议 {p.protocol}<br />
        接口地址 {p.baseUrl || "（默认）"} · 模型编号 {p.modelId || "（未填）"}<br />
        能力全部开放（自动识别） · 凭证 {p.credentialPresent
          ? (snap.live ? "已存后端（加密）" : "已提供（原型未保存）") : "未提供"}
        {snap.live && p.isGlobal && <> · <b>全局默认</b></>}
        {snap.live && p.isFallback && <> · <b>全局备用</b></>}
      </div>
      {p.state === "failed" && p.error && (
        <div className="mh-err">失败原因 {p.error.code}：{p.error.message}</div>
      )}
      {p.state === "simulated_prototype" && (
        <div className="mh-note">未接通真实测试：原型模拟仅通过形状校验，不代表已连接。</div>
      )}
      {snap.live && (
        <>
          <div className="grid2">
            <div>
              <label>改归属空间（只改标签，不触 Key）</label>
              <SpaceSelect label="供应商归属空间" value={spaceId} spaces={snap.spaces} onChange={setSpaceId} />
            </div>
            <div>
              <label>&nbsp;</label>
              <button className="chip" onClick={() => bridge.onSaveOwnership(p.id, spaceId)}>保存归属</button>
            </div>
          </div>
          <div className="mh-meta">
            归属 <span className={"chip vault-badge" + (p.spaceId ? " ok" : "")}
              data-ownership-scope={p.ownershipScope}
              title={p.spaceId ? "仅本空间可见可用，他空间不可见不可用" : "所有空间都能用，未限定空间"}>
              {p.ownershipLabel}
            </span>
          </div>
        </>
      )}
      {p.models.length > 0 && (
        <div className="mh-meta">
          可用模型
          {p.models.map((m) => (
            <div key={m.pk || m.id} style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap", marginTop: 4 }}>
              <span>{m.id}</span>
              {snap.live && m.isGlobal && <b>全局默认</b>}
              {snap.live && m.isFallback && <b>全局备用</b>}
              {snap.live && m.pk && !m.isGlobal && (
                <button className="chip" onClick={() => bridge.onSetGlobal(p.id, m.pk)}>设为默认</button>
              )}
              {snap.live && m.pk && !m.isFallback && (
                <button className="chip" onClick={() => bridge.onSetFallback(p.id, m.pk)}>设为备用</button>
              )}
              {snap.live && m.pk && m.isFallback && (
                <button className="chip" onClick={() => bridge.onSetFallback(p.id, "")}>清除备用</button>
              )}
            </div>
          ))}
        </div>
      )}
      <div className="mh-actions">
        <button className="chip" onClick={() => bridge.onTest(p.id)}>测试连接</button>
        {snap.live && <button className="chip" onClick={() => bridge.onDiscoverSaved(p.id)}>发现模型</button>}
        {snap.live && p.authKind === "subscription_oauth" && (
          <button className="chip" onClick={() => bridge.onRefreshOAuth(p.id)}>刷新订阅授权</button>
        )}
        <button className="chip" onClick={() => bridge.onToggle(p.id)}>
          {p.state === "disabled" ? "启用" : "停用"}
        </button>
        <button className="chip" onClick={() => bridge.onRemove(p.id)}>删除</button>
      </div>
    </div>
  );
}

function ConnectPanel({ snap, bridge }: { snap: ConnectSnapshot; bridge: ConnectBridge }) {
  const [phase, setPhase] = useState<ConnectPhase>("choose");
  const go = (e: ConnectEvent) => setPhase((p) => transitionConnect(p, e));
  const busy = phase === "discovering" || phase === "submitting" || phase === "oauth-starting";
  // Subscription path form state.
  const [oauthSpace, setOauthSpace] = useState(snap.defaultSpaceId);
  const [oauthClient, setOauthClient] = useState("");
  const [oauthRedirect, setOauthRedirect] = useState("");
  const [customOpen, setCustomOpen] = useState(false);
  const [custom, setCustom] = useState<CustomSubForm>({
    name: "", authorizationUrl: "", tokenUrl: "", clientId: "", scopes: "",
    issuer: "", baseUrl: "", protocol: "openai_chat", spaceId: snap.defaultSpaceId,
  });
  const setC = (k: keyof CustomSubForm) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setCustom((c) => ({ ...c, [k]: e.target.value }));
  // API Key path form state. apiKey is memory-only and cleared on use.
  const [key, setKey] = useState<KeyForm>({
    type: snap.providerTypes[0]?.[0] ?? "openai", name: "", baseUrl: "",
    protocol: "openai-compatible", apiKey: "", modelId: "",
    spaceId: snap.defaultSpaceId,
  });
  const [disc, setDisc] = useState<{ models: string[]; note?: string; error?: string } | null>(null);
  const discGen = useRef(0);

  async function discover() {
    if (busy) return;
    go("discover");
    const gen = ++discGen.current;
    const form = { ...key };
    setKey((k) => ({ ...k, apiKey: "", keyPresent: k.keyPresent || !!form.apiKey.trim() }));
    try {
      const r = await bridge.onDiscoverKey(form);
      if (gen !== discGen.current) return; // stale probe, Rakazo guard
      setDisc(r);
      go(r.error ? "fail" : "discovered");
    } catch (e: any) {
      if (gen !== discGen.current) return;
      setDisc({ models: [], error: String(e?.message ?? e) });
      go("fail");
    }
  }
  async function add() {
    if (busy) return;
    go("submit");
    const form = { ...key };
    setKey((k) => ({ ...k, apiKey: "" }));
    try {
      await bridge.onAddProvider(form);
      setDisc(null);
      go("succeed");
    } catch {
      go("fail"); // bridge already toasted the honest failure
    }
  }
  async function oidcFill() {
    try {
      const r = await bridge.onOidcFill(custom.issuer.trim());
      setCustom((c) => ({
        ...c, authorizationUrl: r.authorizationUrl, tokenUrl: r.tokenUrl,
        scopes: c.scopes.trim() ? c.scopes : r.scopes,
      }));
    } catch { /* bridge toasted */ }
  }

  return (
    <>
      {snap.notice && (
        <div className="card" role={snap.notice.kind === "ok" ? "status" : "alert"}
          data-oauth-notice={snap.notice.kind}>
          <b style={{ fontSize: "var(--fs-17)" }}>
            {snap.notice.kind === "ok" ? "订阅授权已完成" : "订阅授权未完成"}
          </b>
          <div className={snap.notice.kind === "ok" ? "mh-note" : "mh-err"}>{snap.notice.text}</div>
          <div className="mh-actions">
            <button className="chip" onClick={() => bridge.onDismissNotice()}>知道了</button>
          </div>
        </div>
      )}
      <div className="card">
        <b style={{ fontSize: "var(--fs-17)" }}>订阅连接</b>
        <div className="sub-grid">
          {snap.subs.map(({ name, supported }) => (
            <button key={name} className="sub-btn" disabled={busy}
              onClick={() => {
                go("oauth");
                bridge.onSubConnect(name, {
                  clientId: oauthClient.trim(), redirectUri: oauthRedirect.trim(), spaceId: oauthSpace,
                });
                go("reset");
              }}>
              <span className="jc-sub-ico">{name}</span>
              <small>{!snap.live
                ? "官方授权 · 连接后端后可用"
                : supported === null
                  ? "正在读取订阅入口…"
                  : supported
                    ? "官方授权 · 授权后自动回本页"
                    : "后端未提供入口（无可用应用 ID）· 先用 API Key"}</small>
            </button>
          ))}
        </div>
        <p className="sub" style={{ margin: "var(--spx-10) 0 0" }}>{snap.live
          ? "订阅走官方授权；标「后端未提供入口」的订阅暂未接通（无可用应用 ID），请改用下方 API Key。"
          : "原型模式未连接后端，订阅授权连接后可用；先用下方 API Key 了解流程。"}</p>
        <details className="adv-group">
          <summary>订阅高级设置</summary>
          <div className="grid2">
            <div>
              <label>订阅归属空间</label>
              <SpaceSelect label="订阅归属空间" value={oauthSpace} spaces={snap.spaces} onChange={setOauthSpace} />
              <div className="safenote">发起授权时选定，之后不能改；不选则所有空间都能用</div>
            </div>
            <div>
              <label>应用 ID（应用编号）</label>
              <input aria-label="应用 ID（应用编号）" autoComplete="off" placeholder="供应商官方发放的应用 ID"
                value={oauthClient} onChange={(e) => setOauthClient(e.target.value)} />
            </div>
            <div>
              <label>授权后返回地址（Redirect URI）</label>
              <input aria-label="授权后返回地址（Redirect URI）" placeholder="默认回本页" value={oauthRedirect}
                onChange={(e) => setOauthRedirect(e.target.value)} />
            </div>
          </div>
        </details>
        <div className="mh-actions">
          <button className="chip disc-btn" onClick={() => setCustomOpen((o) => !o)}>其他订阅</button>
        </div>
        {customOpen && (
          <div>
            <div className="grid2">
              <div><label>订阅名称</label>
                <input aria-label="订阅名称" placeholder="例如：某供应商订阅" value={custom.name} onChange={setC("name")} /></div>
              <div><label>授权地址（Authorization URL）</label>
                <input aria-label="授权地址（Authorization URL）" placeholder="https://…/oauth/authorize" value={custom.authorizationUrl} onChange={setC("authorizationUrl")} /></div>
              <div><label>Token 地址（Token URL）</label>
                <input aria-label="Token 地址（Token URL）" placeholder="https://…/oauth/token" value={custom.tokenUrl} onChange={setC("tokenUrl")} /></div>
              <div><label>应用编号</label>
                <input aria-label="应用编号" autoComplete="off" placeholder="供应商官方发放的 应用编号" value={custom.clientId} onChange={setC("clientId")} /></div>
              <div><label>Scopes（空格分隔）</label>
                <input aria-label="Scopes（空格分隔）" placeholder="例如：openid profile model.read" value={custom.scopes} onChange={setC("scopes")} /></div>
              <div><label>自动识别地址（OIDC Issuer，可选）</label>
                <input aria-label="自动识别地址（OIDC Issuer，可选）" placeholder="https://…（issuer 根地址）" value={custom.issuer} onChange={setC("issuer")} /></div>
              <div><label>模型接口地址（接口地址，授权后发现模型用）</label>
                <input aria-label="模型接口地址（接口地址，授权后发现模型用）" placeholder="https://api.example.com/v1" value={custom.baseUrl} onChange={setC("baseUrl")} /></div>
              <div><label>模型协议</label>
                <FormSelect value={custom.protocol} onValueChange={(v) => setCustom((c) => ({ ...c, protocol: v }))} aria-label="协议">
                  <option value="openai_chat">OpenAI 兼容</option>
                  <option value="anthropic_messages">Anthropic</option>
                  <option value="gemini_generate">Gemini</option>
                </FormSelect></div>
              <div>
                <label>归属空间</label>
                <SpaceSelect label="供应商归属空间" value={custom.spaceId} spaces={snap.spaces}
                  onChange={(v) => setCustom((c) => ({ ...c, spaceId: v }))} />
                <div className="safenote">选了空间就只有那个空间能用；不选则所有空间都能用</div>
              </div>
            </div>
            <div className="mh-actions">
              <button className="chip disc-btn" onClick={() => void oidcFill()}>从自动识别地址填</button>
              <button className="chip disc-btn" disabled={busy}
                onClick={() => { go("oauth"); bridge.onCustomSub({ ...custom }); go("reset"); }}>
                添加并走官方授权
              </button>
            </div>
          </div>
        )}
        <div className="safenote">
          {snap.live
            ? "订阅走官方授权页，授权后自动回本页完成连接；凭证只进后端加密存储。"
            : "未接通后端：订阅授权连接后可用，先用 API Key 连接。"}
        </div>
      </div>
      <div className="card">
        <b style={{ fontSize: "var(--fs-17)" }}>API Key 连接</b>
        <div className="grid2">
          <div>
            <label>供应商类型</label>
            <FormSelect value={key.type}
              onValueChange={(v) => { discGen.current++; setDisc(null); setKey((k) => ({ ...k, type: v, apiKey: "", keyPresent: false })); go("reset"); }} searchable aria-label="供应商类型">
              {snap.providerTypes.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
            </FormSelect>
          </div>
          <div>
            <label>显示名称</label>
            <input aria-label="显示名称" placeholder="例如：我的 OpenAI 账号" value={key.name}
              onChange={(e) => setKey((k) => ({ ...k, name: e.target.value }))} />
          </div>
        </div>
        <details className="jc-adv">
          <summary>接口高级设置</summary>
          <div className="grid2">
            <div>
              <label>接口地址（可选）</label>
              <input aria-label="接口地址（可选）" placeholder="https://api.example.com/v1" value={key.baseUrl}
                onChange={(e) => setKey((k) => ({ ...k, baseUrl: e.target.value }))} />
            </div>
            <div>
              <label>协议</label>
              <FormSelect value={key.protocol} onValueChange={(v) => setKey((k) => ({ ...k, protocol: v }))} aria-label="协议">
                <option>openai-compatible</option><option>anthropic</option>
                <option>gemini</option><option>ollama</option>
              </FormSelect>
            </div>
          </div>
        </details>
        <div className="grid2">
          <div>
            <label>API Key</label>
            <input aria-label="API Key" type="password" autoComplete="off" placeholder="粘贴 API Key，保存后不回显"
              value={key.apiKey} onChange={(e) => setKey((k) => ({ ...k, apiKey: e.target.value }))} />
          </div>
          <div>
            <label>归属空间</label>
            <SpaceSelect label="供应商归属空间" value={key.spaceId} spaces={snap.spaces}
              onChange={(v) => setKey((k) => ({ ...k, spaceId: v }))} />
            <div className="safenote">选了空间就只有那个空间能用；不选则所有空间都能用</div>
          </div>
        </div>
        <div className="mh-actions">
          <button className="chip disc-btn" disabled={busy} onClick={() => void discover()}>
            {phase === "discovering" ? "正在查询可用模型…" : "获取可用模型"}
          </button>
        </div>
        {disc && (
          <div>
            {disc.error
              ? <div className="mh-err">{disc.error}</div>
              : disc.note
                ? <div className="mh-note">{disc.note}</div>
                : disc.models.map((m) => (
                  <button key={m} type="button" className="disc-item"
                    aria-pressed={key.modelId === m}
                    onClick={() => setKey((k) => ({ ...k, modelId: m }))}>{m}</button>
                ))}
          </div>
        )}
        <div>
          <label>模型编号</label>
          <div className="field-hint">点选上方发现结果自动回填；供应商不支持发现时手动填写。</div>
          <input aria-label="模型编号" placeholder="例如：gpt-… / claude-…" value={key.modelId}
            onChange={(e) => setKey((k) => ({ ...k, modelId: e.target.value }))} />
        </div>
        <div className="mh-actions">
          <button className="chip disc-btn" disabled={busy} onClick={() => void add()}>
            {phase === "submitting" ? "添加中…" : "添加供应商"}
          </button>
        </div>
      </div>
      {snap.providers.map((p) => (
        <ProviderCard key={p.id} p={p} snap={snap} bridge={bridge} />
      ))}
    </>
  );
}

export function mountConnectIsland(el: HTMLElement, snap: ConnectSnapshot, bridge: ConnectBridge) {
  return renderInto(el.id, <ConnectPanel snap={snap} bridge={bridge} />);
}
