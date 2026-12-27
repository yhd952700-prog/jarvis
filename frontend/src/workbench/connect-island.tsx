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
import { COPY } from "./copy";
import { FormSelect } from "./form-island";
import { renderInto } from "./islands";
import { ActionPanel, type OrgActionFn } from "./org-stage-island";
import { F_CONNECT_ACTIONS } from "./iface-f-actions";
import { NOT_CONNECTED_REASON } from "./state-island";

export interface ConnectModel {
  id: string; pk: string; isGlobal: boolean; isFallback: boolean;
  enabled?: boolean;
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
  subs: { id?: string; name: string; supported: boolean | null; note?: string }[];
  notice: { kind: string; text: string } | null;
  providers: ConnectProvider[];
  providerTypes: [string, string][];
  spaces: { spaceId: string; name: string; current: boolean }[];
  defaultSpaceId: string;
  // Model catalog/binding advanced card (iface586 B): employees and
  // persisted model options for binding selects; empty when unknown.
  employees?: { id: string; name: string }[];
  modelOptions?: { pk: string; label: string }[];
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
  onEditProvider?(id: string, form: { name: string; baseUrl: string; protocol: string; apiKey: string }): void;
  onAddModel?(id: string, modelId: string): void;
  onToggleModel?(id: string, modelPk: string, enabled: boolean): void;
  onRemoveModel?(id: string, modelPk: string): void;
  // Advanced model catalog/binding actions. Returns honest result text
  // (backend state verbatim, secrets redacted by host); keys in the form
  // are memory-only and cleared by the island after each action.
  onModelExtra?(action: string, form: Record<string, string>): Promise<string>;
  // iface338 F: local-model weights/offline management panel.
  onFAction?: OrgActionFn;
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
    <FormSelect id={id} className="set-sel jc-space-sel" aria-label={label} value={value}
      onValueChange={(v) => onChange(v)} searchable>
      <option value="">{COPY.allSpacesOption}</option>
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
  const [edit, setEdit] = useState({ name: p.name, baseUrl: p.baseUrl, protocol: p.protocol, apiKey: "" });
  const [newModel, setNewModel] = useState("");
  return (
    <div className="card" data-provider={p.id}>
      <div className="jc-provider-head">
        <b className="jc-card-title jc-provider-name">{p.name}</b>
        <span className="mh-badge" style={{ color: p.stateColor, borderColor: p.stateColor }}>{p.stateLabel}</span>
      </div>
      <div className="mh-meta">
        供应商 {p.type} · 协议 {p.protocol}<br />
        接口地址 {p.baseUrl || "（默认）"} · 模型 {p.modelId || "（未填）"}<br />
        Key {p.credentialPresent
          ? (snap.live ? "已加密保存在后端" : "已提供（还没保存）") : "还没填"}
        {snap.live && p.isGlobal && <> · <b>全局默认</b></>}
        {snap.live && p.isFallback && <> · <b>全局备用</b></>}
      </div>
      {p.state === "failed" && p.error && (
        <div className="mh-err">失败原因 {p.error.code}：{p.error.message}</div>
      )}
      {p.state === "simulated_prototype" && (
        <div className="mh-note">还没真测过：这只是形状校验通过，不代表已连接。</div>
      )}
      {snap.live && (
        <>
          <div className="grid2">
            <div>
              <label>改归属空间（谁能用，不动 Key）</label>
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
              title={p.spaceId ? COPY.spaceOnlyTitle : COPY.allSpacesTitle}>
              {p.ownershipLabel}
            </span>
          </div>
        </>
      )}
      {p.models.length > 0 && (
        <div className="mh-meta">
          可用模型
          {p.models.map((m) => (
            <div key={m.pk || m.id} className="jc-model-row">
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
              {snap.live && m.enabled === false && <span>已停用</span>}
              {snap.live && m.pk && bridge.onToggleModel && (
                <button className="chip" onClick={() => bridge.onToggleModel!(p.id, m.pk, m.enabled === false)}>
                  {m.enabled === false ? "启用模型" : "停用模型"}</button>
              )}
              {snap.live && m.pk && bridge.onRemoveModel && (
                <button className="chip chip-danger" onClick={() => bridge.onRemoveModel!(p.id, m.pk)}>删除模型</button>
              )}
            </div>
          ))}
        </div>
      )}
      {snap.live && bridge.onAddModel && (
        <div className="grid2">
          <div>
            <label>手动添加模型</label>
            <input aria-label="手动添加模型" placeholder="填模型名，例如 deepseek-chat"
              value={newModel} onChange={(e) => setNewModel(e.target.value)} />
          </div>
          <div>
            <label>&nbsp;</label>
            <button className="chip" disabled={!newModel.trim()}
              title={!newModel.trim() ? "先填模型名" : undefined}
              onClick={() => { bridge.onAddModel!(p.id, newModel.trim()); setNewModel(""); }}>添加模型</button>
          </div>
        </div>
      )}
      {snap.live && bridge.onEditProvider && (
        <details className="adv-group">
          <summary>编辑供应商（名称 / 地址 / 协议 / Key）</summary>
          <div className="grid2">
            <div><label>显示名称</label>
              <input aria-label="供应商显示名称" value={edit.name}
                onChange={(e) => setEdit((s) => ({ ...s, name: e.target.value }))} /></div>
            <div><label>接口地址（留空用默认）</label>
              <input aria-label="供应商接口地址" placeholder="https://api.example.com/v1" value={edit.baseUrl}
                onChange={(e) => setEdit((s) => ({ ...s, baseUrl: e.target.value }))} /></div>
            <div><label>接口协议</label>
              <FormSelect value={edit.protocol} aria-label="供应商协议"
                onValueChange={(v) => setEdit((s) => ({ ...s, protocol: v }))}>
                <option value="openai_chat">OpenAI 兼容</option>
                <option value="anthropic_messages">Anthropic</option>
                <option value="gemini_generate">Gemini</option>
                <option value="ollama">Ollama</option>
                <option value="custom">自定义</option>
              </FormSelect></div>
            <div><label>新 API Key（不改就留空）</label>
              <input aria-label="新 API Key" type="password" autoComplete="off" placeholder="保存后不回显"
                value={edit.apiKey} onChange={(e) => setEdit((s) => ({ ...s, apiKey: e.target.value }))} /></div>
          </div>
          <p className="sub jc-card-sub">改地址、协议或 Key 后要重新测试连接才算已验证。</p>
          <div className="mh-actions">
            <button className="chip" onClick={() => {
              bridge.onEditProvider!(p.id, { ...edit });
              setEdit((s) => ({ ...s, apiKey: "" }));
            }}>保存供应商修改</button>
          </div>
        </details>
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
        <button className="chip chip-danger" onClick={() => bridge.onRemove(p.id)}>{p.authKind === "subscription_oauth" ? "断开订阅" : "删除"}</button>
      </div>
    </div>
  );
}


function ModelExtraCard({ snap, bridge }: { snap: ConnectSnapshot; bridge: ConnectBridge }) {
  const [f, setF] = useState<Record<string, string>>({
    agentId: snap.employees?.[0]?.id ?? "", modelPk: "", fallbackPk: "",
    taskType: "", autoTask: "", autoContext: "", autoEnabled: "true",
    fallbackPolicy: "on_error",
    presetId: "", presetLabel: "", presetBaseUrl: "", presetModel: "",
    providerId: snap.providers[0]?.id ?? "", accountLabel: "", accountKey: "",
    catName: "", catProvider: "openai", catModel: "", catBaseUrl: "",
    catKey: "", catPresetId: "", catalogId: "", catEnabled: "true",
    spendCap: "", periodDays: "", allowedModels: "",
  });
  const [out, setOut] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setF((s) => ({ ...s, [k]: e.target.value }));
  async function run(action: string) {
    if (busy) return;
    if (!snap.live || !bridge.onModelExtra) {
      setOut("未连接后端：目录/绑定操作连接后可用，未显示任何假结果。");
      return;
    }
    setBusy(true);
    const form = { ...f };
    // Keys are single-use in this card: clear before awaiting the bridge.
    setF((s) => ({ ...s, catKey: "", accountKey: "" }));
    try {
      setOut(await bridge.onModelExtra(action, form));
    } catch (e: any) {
      setOut("操作失败：" + String(e?.message ?? e));
    } finally { setBusy(false); }
  }
  const btn = (action: string, label: string, danger?: boolean) => (
    <button className={"chip" + (danger ? " chip-danger" : "")}
      disabled={busy || !snap.live}
      title={!snap.live ? NOT_CONNECTED_REASON
        : busy ? "处理中，请稍候" : undefined}
      aria-label={!snap.live ? label + "（" + NOT_CONNECTED_REASON + "）"
        : undefined}
      onClick={() => void run(action)}>{label}</button>
  );
  const field = (label: string, k: string, ph = "", type = "text") => (
    <div><label>{label}</label>
      <input aria-label={label} type={type} autoComplete="off" placeholder={ph}
        value={f[k]} onChange={set(k)} /></div>
  );
  return (
    <div className="card">
      <b className="jc-card-title">模型目录与绑定（高级）</b>
      <p className="sub jc-card-sub">
        {snap.live
          ? "目录、预设、员工绑定与自动选模型都直连后端；未连接/未验证如实显示，Key 只随本次请求发后端加密存储或瞬态探活，不进前端存储、不回显。"
          : "连接后可读取目录与绑定。"}
      </p>
      <details className="adv-group">
        <summary>员工模型绑定与自动选模型</summary>
        <div className="grid2">
          <div><label>员工</label>
            <FormSelect value={f.agentId} onValueChange={(v) => setF((s) => ({ ...s, agentId: v }))}
              aria-label="员工" searchable>
              <option value="">选择员工</option>
              {(snap.employees ?? []).map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
            </FormSelect></div>
          <div><label>绑定模型（空=继承全局）</label>
            <FormSelect value={f.modelPk} onValueChange={(v) => setF((s) => ({ ...s, modelPk: v }))}
              aria-label="绑定模型" searchable>
              <option value="">继承全局默认</option>
              {(snap.modelOptions ?? []).map((m) => <option key={m.pk} value={m.pk}>{m.label}</option>)}
            </FormSelect></div>
          <div><label>备用模型（可选）</label>
            <FormSelect value={f.fallbackPk} onValueChange={(v) => setF((s) => ({ ...s, fallbackPk: v }))}
              aria-label="备用模型" searchable>
              <option value="">不设备用</option>
              {(snap.modelOptions ?? []).map((m) => <option key={m.pk} value={m.pk}>{m.label}</option>)}
            </FormSelect></div>
          {field("任务类型（解析用，可选）", "taskType", "例如：chat / coding")}
          <div><label>备用触发（保存绑定时生效）</label>
            <FormSelect value={f.fallbackPolicy} onValueChange={(v) => setF((s) => ({ ...s, fallbackPolicy: v }))}
              aria-label="备用触发">
              <option value="on_error">出错时用备用</option>
              <option value="on_rate_limit">限流时用备用</option>
              <option value="never">不用备用</option>
            </FormSelect></div>
          {field("自动选模型试算：任务描述", "autoTask", "描述要做的任务，只试算不调用模型")}
          {field("自动选试算：补充背景（可选）", "autoContext", "例如：长文档 / 要看图")}
          <div><label>自动选模型开关</label>
            <FormSelect value={f.autoEnabled} onValueChange={(v) => setF((s) => ({ ...s, autoEnabled: v }))}
              aria-label="自动选模型开关">
              <option value="true">开启</option><option value="false">关闭</option>
            </FormSelect></div>
        </div>
        {!(snap.employees?.length) && (
          <p className="sub jc-card-sub">还没有员工可选：先创建员工，再回来绑定模型。</p>)}
        {!(snap.modelOptions?.length) && (
          <p className="sub jc-card-sub">还没有可选模型：先连接供应商并发现模型，绑定选项会出现在这里。</p>)}
        <div className="mh-actions">
          {btn("bindings", "绑定列表")}{btn("bindingGet", "读取绑定")}
          {btn("bindingSave", "保存绑定")}{btn("bindingResolve", "解析实际模型")}
          {btn("autoSettings", "自动选设置")}{btn("autoToggle", "保存自动选开关")}
          {btn("autoPick", "自动选试算")}
        </div>
      </details>
      <details className="adv-group">
        <summary>厂商预设与供应商账号</summary>
        <div className="grid2">
          {field("预设 ID（新厂商）", "presetId", "例如：my-vendor")}
          {field("预设名称", "presetLabel", "显示名称")}
          {field("预设接口地址", "presetBaseUrl", "https://api.example.com/v1")}
          {field("预设默认模型", "presetModel", "模型编号")}
          <div><label>供应商（加账号/看模型）</label>
            <FormSelect value={f.providerId} onValueChange={(v) => setF((s) => ({ ...s, providerId: v }))}
              aria-label="供应商" searchable>
              <option value="">选择供应商</option>
              {snap.providers.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </FormSelect></div>
          {field("账号标签", "accountLabel", "例如：主账号")}
          {field("账号 API Key（可选）", "accountKey", "保存后不回显", "password")}
        </div>
        <div className="mh-actions">
          {btn("presets", "厂商预设列表")}{btn("presetCustom", "注册新厂商预设")}
          {btn("providerAccount", "添加供应商账号")}{btn("providerModels", "供应商模型列表")}
        </div>
      </details>
      <details className="adv-group">
        <summary>目录模型（发现 / 新增 / 默认 / 测试 / 吊销）</summary>
        <div className="grid2">
          {field("目录显示名称", "catName", "唯一名称")}
          {field("目录供应商类型", "catProvider", "例如：openai / ollama")}
          {field("目录模型编号", "catModel", "例如：gpt-…")}
          {field("目录接口地址（可选）", "catBaseUrl", "https://api.example.com/v1")}
          {field("目录 API Key（可选）", "catKey", "只随本次请求，不回显", "password")}
          {field("接入预设 ID（一键接入可选）", "catPresetId", "厂商预设 ID")}
          {field("已存目录模型 ID", "catalogId", "详情/默认/测试/删除/吊销/限额用")}
          <div><label>更新时启用状态</label>
            <FormSelect value={f.catEnabled} onValueChange={(v) => setF((s) => ({ ...s, catEnabled: v }))}
              aria-label="目录模型启用状态">
              <option value="true">启用</option><option value="false">停用</option>
            </FormSelect></div>
          {field("花费上限（限额，可选）", "spendCap", "周期上限金额")}
          {field("限额周期天数（可选）", "periodDays", "1–366")}
          {field("允许模型（逗号分隔，可选）", "allowedModels", "留空=不改此项")}
        </div>
        <div className="mh-actions">
          {btn("catalogList", "目录列表")}{btn("catalogProviders", "目录供应商类型")}
          {btn("catalogLocal", "本地模型状态")}{btn("catalogCreate", "新增目录模型")}
          {btn("catalogDiscover", "发现目录模型")}{btn("catalogOnboard", "一键接入（验活后落盘）")}
          {btn("catalogTest", "测试目录连接")}{btn("catalogDetail", "目录详情")}
          {btn("catalogUpdate", "更新目录模型")}{btn("catalogDefault", "设为目录默认")}
          {btn("catalogTestSaved", "测试已存模型")}{btn("catalogKeyStatus", "Key 状态")}
          {btn("catalogLimits", "保存 Key 限额")}
          {btn("catalogRevoke", "吊销目录 Key", true)}{btn("catalogDelete", "删除目录模型", true)}
        </div>
      </details>
      {out && <div className="mh-note mh-note-pre" role="status">{out}</div>}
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
  const [subOpen, setSubOpen] = useState(false);
  const [custom, setCustom] = useState<CustomSubForm>({
    name: "", authorizationUrl: "", tokenUrl: "", clientId: "", scopes: "",
    issuer: "", baseUrl: "", protocol: "openai_chat", spaceId: snap.defaultSpaceId,
  });
  const setC = (k: keyof CustomSubForm) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setCustom((c) => ({ ...c, [k]: e.target.value }));
  // API Key path form state. apiKey is memory-only and cleared on use.
  const [key, setKey] = useState<KeyForm>({
    type: "", name: "", baseUrl: "",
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

  const subStatus = (supported: boolean | null, note?: string) => !snap.live
    ? "还没连接后端，暂时不能用"
    : supported === null
      ? "正在读取订阅入口"
      : supported
        ? "官方授权 · 授权后自动回本页"
        : (note || "暂无官方订阅授权，先用 API Key");
  return (
    <>
      {snap.notice && (
        <div className="card" role={snap.notice.kind === "ok" ? "status" : "alert"}
          data-oauth-notice={snap.notice.kind}>
          <b className="jc-card-title">
            {snap.notice.kind === "ok" ? "订阅授权已完成" : "订阅授权未完成"}
          </b>
          <div className={snap.notice.kind === "ok" ? "mh-note" : "mh-err"}>{snap.notice.text}</div>
          <div className="mh-actions">
            <button className="chip" onClick={() => bridge.onDismissNotice()}>好</button>
          </div>
        </div>
      )}
      <div className="card jc-connect-key">
        <b className="jc-card-title">用 API Key 连接</b>
        <div className="jc-connect-step">
          <label><span className="stepk">1</span>选供应商</label>
          <FormSelect value={key.type}
            onValueChange={(v) => { discGen.current++; setDisc(null); setKey((k) => ({ ...k, type: v, apiKey: "", keyPresent: false })); go("reset"); }} searchable aria-label="供应商">
            <option value="">请选择供应商（自己选）</option>
            {snap.providerTypes.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
          </FormSelect>
        </div>
        <div className="jc-connect-step">
          <label><span className="stepk">2</span>粘贴 API Key</label>
          <input aria-label="API Key" type="password" autoComplete="off" placeholder="粘贴你的 API Key，保存后不回显"
            value={key.apiKey} onChange={(e) => setKey((k) => ({ ...k, apiKey: e.target.value }))} />
          <div className="field-hint">Key 只发给后端加密保存，这个页面不留。</div>
        </div>
        <div className="jc-connect-step">
          <label><span className="stepk">3</span>获取模型，点连接</label>
          <div className="jc-connect-actions">
            <button className="chip disc-btn" disabled={busy || !key.type} title={!key.type ? "先选供应商" : undefined} onClick={() => void discover()}>
              {phase === "discovering" ? "正在查询可用模型…" : "获取可用模型"}
            </button>
            <button className="btn-p jc-connect-go" disabled={busy || !key.type} title={!key.type ? "先选供应商" : undefined} onClick={() => void add()}>
              {phase === "submitting" ? "连接中…" : "连接"}
            </button>
          </div>
          {!key.type && <div className="field-hint jc-connect-hint">先选供应商，再粘贴 Key，按钮就能点了。</div>}
        </div>
        {disc && (
          <div className="jc-connect-disc">
            {disc.error
              ? <div className="mh-err" role="alert">{disc.error}</div>
              : disc.note
                ? <div className="mh-note">{disc.note}</div>
                : disc.models.map((m) => (
                  <button key={m} type="button" className="disc-item"
                    aria-pressed={key.modelId === m}
                    onClick={() => setKey((k) => ({ ...k, modelId: m }))}>{m}</button>
                ))}
          </div>
        )}
        <div className="jc-connect-step">
          <label>模型</label>
          <input aria-label="模型" placeholder="点上方结果自动填，也可以手填，例如 gpt-…" value={key.modelId}
            onChange={(e) => setKey((k) => ({ ...k, modelId: e.target.value }))} />
        </div>
        <details className="adv-group jc-connect-adv">
          <summary>高级设置（一般不用改）</summary>
          <div className="grid2">
            <div>
              <label>显示名称（可选）</label>
              <input aria-label="显示名称" placeholder="例如：我的 OpenAI 账号" value={key.name}
                onChange={(e) => setKey((k) => ({ ...k, name: e.target.value }))} />
            </div>
            <div>
              <label>归属空间（谁能用）</label>
              <SpaceSelect label="供应商归属空间" value={key.spaceId} spaces={snap.spaces}
                onChange={(v) => setKey((k) => ({ ...k, spaceId: v }))} />
              <div className="field-hint">{COPY.spaceOnlyHint}</div>
            </div>
            <div>
              <label>接口地址（可选，不懂就留空）</label>
              <input aria-label="接口地址" placeholder="https://api.example.com/v1" value={key.baseUrl}
                onChange={(e) => setKey((k) => ({ ...k, baseUrl: e.target.value }))} />
            </div>
            <div>
              <label>接口协议</label>
              <FormSelect value={key.protocol} onValueChange={(v) => setKey((k) => ({ ...k, protocol: v }))} aria-label="协议">
                <option>openai-compatible</option><option>anthropic</option>
                <option>gemini</option><option>ollama</option><option>custom</option>
              </FormSelect>
            </div>
          </div>
        </details>
      </div>
      <div className="card jc-connect-sub">
        <div className="jc-sub-head">
          <b className="jc-card-title">订阅登录</b>
          <button className="jc-sub-other" aria-expanded={subOpen}
            onClick={() => setSubOpen((o) => !o)}>{subOpen ? "收起" : "进入订阅登录"}</button>
        </div>
        {subOpen && (<>
        <p className="jc-sub-note">{snap.live
          ? "选一家走官方授权登录，授权后自动回本页；标「暂无官方订阅授权」的先用上方 API Key。凭证只进后端加密存储。"
          : "还没连接后端，订阅登录暂时不能用。"}</p>
        <div>
          <label>应用 ID（官方授权需要）</label>
          <input aria-label="应用 ID" autoComplete="off" placeholder="你自己注册的应用 ID"
            value={oauthClient} onChange={(e) => setOauthClient(e.target.value)} />
          <div className="field-hint">官方授权需要你自己注册的应用 ID，Jarvis 不内置或借用他人的；没有就先用上方 API Key。</div>
        </div>
        <div className="sub-grid">
          {snap.subs.map(({ id, name, supported, note }) => {
            const loggedIn = !!id && snap.providers.some(
              (p) => p.authKind === "subscription_oauth" && p.type === id);
            const statusText = !snap.live ? "还没连接后端"
              : loggedIn ? "已登录"
              : supported === null ? "正在读取订阅入口"
              : supported ? "官方授权"
              : "暂无官方订阅授权，先用 API Key";
            return (
            <button key={name} className="sub-btn"
              disabled={busy || !snap.live || supported === false}
              aria-label={name + "：" + (!snap.live
                ? NOT_CONNECTED_REASON : subStatus(supported, note))}
              title={!snap.live ? NOT_CONNECTED_REASON
                : subStatus(supported, note)}
              onClick={() => {
                go("oauth");
                bridge.onSubConnect(name, {
                  clientId: oauthClient.trim(), redirectUri: oauthRedirect.trim(), spaceId: oauthSpace,
                });
                go("reset");
              }}>
              <span className={"jc-sub-dot" + (snap.live && (supported || loggedIn) ? " on" : "")} aria-hidden="true" />
              <span>{name}</span>
              <span className="jc-sub-state">{statusText}</span>
            </button>
            );
          })}
        </div>
        {snap.providers.filter((p) => p.authKind === "subscription_oauth").length === 0
          ? <p className="mh-note">还没有已登录的订阅，选一家登录后状态会出现在这里。</p>
          : snap.providers.filter((p) => p.authKind === "subscription_oauth").map((p) => (
            <div key={p.id} className="jc-model-row">
              <span>{p.name} · {p.stateLabel}（刷新/断开在下方供应商卡）</span>
            </div>
          ))}
        <div className="mh-actions">
          <button className="jc-sub-other" aria-expanded={customOpen}
            onClick={() => setCustomOpen((o) => !o)}>其他订阅</button>
        </div>
        <details className="adv-group">
          <summary>订阅高级设置</summary>
          <div className="grid2">
            <div>
              <label>订阅归属空间（谁能用）</label>
              <SpaceSelect label="订阅归属空间" value={oauthSpace} spaces={snap.spaces} onChange={setOauthSpace} />
              <div className="field-hint">发起授权时选定，之后不能改；不选则所有空间都能用。</div>
            </div>
            <div>
              <label>授权后返回地址</label>
              <input aria-label="授权后返回地址" placeholder="默认回本页" value={oauthRedirect}
                onChange={(e) => setOauthRedirect(e.target.value)} />
            </div>
          </div>
        </details>
        {customOpen && (
          <div>
            <div className="grid2">
              <div><label>订阅名称</label>
                <input aria-label="订阅名称" placeholder="例如：某供应商订阅" value={custom.name} onChange={setC("name")} /></div>
              <div><label>授权地址</label>
                <input aria-label="授权地址" placeholder="https://…/oauth/authorize" value={custom.authorizationUrl} onChange={setC("authorizationUrl")} /></div>
              <div><label>令牌地址</label>
                <input aria-label="令牌地址" placeholder="https://…/oauth/token" value={custom.tokenUrl} onChange={setC("tokenUrl")} /></div>
              <div><label>应用编号</label>
                <input aria-label="应用编号" autoComplete="off" placeholder="供应商官方发放的应用编号" value={custom.clientId} onChange={setC("clientId")} /></div>
              <div><label>授权范围（Scopes，空格分隔）</label>
                <input aria-label="授权范围（Scopes，空格分隔）" placeholder="例如：openid profile model.read" value={custom.scopes} onChange={setC("scopes")} /></div>
              <div><label>自动识别地址（可选）</label>
                <input aria-label="自动识别地址（可选）" placeholder="https://…（根地址）" value={custom.issuer} onChange={setC("issuer")} /></div>
              <div><label>模型接口地址（授权后找模型用）</label>
                <input aria-label="模型接口地址" placeholder="https://api.example.com/v1" value={custom.baseUrl} onChange={setC("baseUrl")} /></div>
              <div><label>模型协议</label>
                <FormSelect value={custom.protocol} onValueChange={(v) => setCustom((c) => ({ ...c, protocol: v }))} aria-label="协议">
                  <option value="openai_chat">OpenAI 兼容</option>
                  <option value="anthropic_messages">Anthropic</option>
                  <option value="gemini_generate">Gemini</option>
                </FormSelect></div>
              <div>
                <label>归属空间（谁能用）</label>
                <SpaceSelect label="供应商归属空间" value={custom.spaceId} spaces={snap.spaces}
                  onChange={(v) => setCustom((c) => ({ ...c, spaceId: v }))} />
                <div className="field-hint">{COPY.spaceOnlyHint}</div>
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
        </>)}
      </div>
      {snap.providers.map((p) => (
        <ProviderCard key={p.id} p={p} snap={snap} bridge={bridge} />
      ))}
      <ModelExtraCard snap={snap} bridge={bridge} />
      {snap.live && bridge.onFAction ? (
        <ActionPanel title="本地模型与离线管理"
          sub="本地模型权重与离线运行都走后端真调用；删除与停用类动作执行前先确认。"
          actions={F_CONNECT_ACTIONS} onAction={bridge.onFAction} />
      ) : (
        <div className="card jc-honest">
          <b className="jc-card-title">本地模型与离线管理</b>
          <p className="sub jc-card-sub">{snap.live
            ? "本地模型管理入口暂未接通。"
            : "连接后在这里显示本地模型状态。"}</p>
          <span className="chip">{COPY.unconnected}</span>
        </div>
      )}
    </>
  );
}

export function mountConnectIsland(el: HTMLElement, snap: ConnectSnapshot, bridge: ConnectBridge) {
  return renderInto(el.id, <ConnectPanel snap={snap} bridge={bridge} />);
}
