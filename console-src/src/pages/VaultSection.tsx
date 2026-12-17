import React from "react";
import {api} from "../lib/api";
import {AgentPicker, OwnershipPicker, useAgents, useCompanies} from "../components/OwnershipPicker";
import {agentLabel, agentSelectionOf, ownershipFields, ownershipLabel, selectionOf, type OwnershipView} from "../lib/ownership";

/* Vault（凭据库）条目管理：登录 / 卡片 / 联系人。
   条目加密存在本机 Vault，不上传、不明文存放。列表只显示掩码值
   （密码全掩码、卡号只留末四位）；完整凭据只在点「查看完整」时
   由单条 GET 取回，且只在本页会话内显示。 */

type EntryType = "login" | "card" | "contact";

const TYPE_LABELS: Record<EntryType, string> = {login: "登录", card: "卡片", contact: "联系人"};

const TYPE_FIELDS: Record<EntryType, {name: string; label: string; secret: boolean; input?: string}[]> = {
  login: [
    {name: "username", label: "用户名", secret: false},
    {name: "password", label: "密码", secret: true, input: "password"},
    {name: "url", label: "网址", secret: false},
    {name: "notes", label: "备注", secret: false},
  ],
  card: [
    {name: "cardholder", label: "持卡人", secret: false},
    {name: "number", label: "卡号", secret: true, input: "password"},
    {name: "expiry", label: "有效期", secret: false},
    {name: "notes", label: "备注", secret: false},
  ],
  contact: [
    {name: "name", label: "姓名", secret: false},
    {name: "phone", label: "电话", secret: false},
    {name: "email", label: "邮箱", secret: false, input: "email"},
    {name: "address", label: "地址", secret: false},
    {name: "notes", label: "备注", secret: false},
  ],
};

const REQUIRED: Record<EntryType, string[]> = {
  login: ["username", "password"],
  card: ["number"],
  contact: ["name"],
};

interface VaultEntry {
  id: string;
  type: EntryType;
  label: string;
  fields: Record<string, string>;
  created_at: string;
  updated_at: string;
  ownership?: OwnershipView;
}

function fieldLabel(type: EntryType, name: string): string {
  const found = TYPE_FIELDS[type].find(f => f.name === name);
  return found ? found.label : name;
}

export function VaultSection() {
  const [entries, setEntries] = React.useState<VaultEntry[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState("");
  const [msg, setMsg] = React.useState("");
  const [showForm, setShowForm] = React.useState(false);
  const [formType, setFormType] = React.useState<EntryType>("login");
  const [formLabel, setFormLabel] = React.useState("");
  const [formFields, setFormFields] = React.useState<Record<string, string>>({});
  const [editing, setEditing] = React.useState<VaultEntry | null>(null);
  const [full, setFull] = React.useState<VaultEntry | null>(null);
  const [q, setQ] = React.useState("");
  const [cat, setCat] = React.useState("全部");
  const [locked, setLocked] = React.useState(false);
  const [genPw, setGenPw] = React.useState("");
  const [strength, setStrength] = React.useState("");
  const {companies, loadError: companiesError} = useCompanies();
  const {agents, loadError: agentsError} = useAgents();
  // 归属选择（p1）：新建默认全局旧条目明示（保留既有落点，不静默），
  // 编辑默认条目当前归属；未改动时省略字段保持原归属，改选才显式带真值。
  const [formOwn, setFormOwn] = React.useState("");
  // 员工选择（q 批）：换空间即清员工；编辑默认条目当前绑定真值。
  const [formAgent, setFormAgent] = React.useState("");
  async function refreshLock(){try{const d:any=await api("/v1/vault/status");setLocked(!!d.locked)}catch{}}
  React.useEffect(()=>{refreshLock()},[]);
  async function toggleLock(){try{const d:any=await api(locked?"/v1/vault/unlock":"/v1/vault/lock",{method:"POST",body:JSON.stringify({})});setLocked(!!d.locked);setFull(null);setMsg(d.locked?"凭据库已锁定。":"凭据库已解锁。");if(!d.locked)load()}catch(e:any){setMsg(e.message||"锁定操作未成功")}}
  async function genPassword(){try{const d:any=await api("/v1/vault/generate-password",{method:"POST",body:JSON.stringify({length:20})});setGenPw(d.password||"");setStrength(d.strength?`强度 ${d.strength.label}（${d.strength.score}/4）`:"");if(showForm&&formType==="login")setFormFields(f=>({...f,password:d.password}))}catch(e:any){setMsg(e.message||"生成未成功")}}
  async function checkStrength(pw:string){if(!pw){setStrength("");return}try{const d:any=await api("/v1/vault/strength",{method:"POST",body:JSON.stringify({password:pw})});setStrength(`强度 ${d.label}（${d.score}/4）`)}catch{}}
  async function exportVault(){try{const d:any=await api("/v1/vault/export");const blob=new Blob([JSON.stringify(d,null,2)],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="jarvis-vault-export-masked.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);setMsg("已导出（掩码版，不含完整凭据）。")}catch(e:any){setMsg(e.message||"导出未成功")}}
  async function autofill(entry:VaultEntry){try{const d:any=await api(`/v1/vault/entries/${entry.id}`);const user=d.fields?.username||"";const pw=d.fields?.password||"";await navigator.clipboard.writeText(pw);setFull(d);setMsg(`自动填充：用户名 ${user}，密码已复制到剪贴板，去登录页粘贴。`)}catch(e:any){setMsg(e.message||"自动填充未成功")}}

  const load = React.useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = (await api("/v1/vault/entries")) as {entries: VaultEntry[]};
      setEntries(data.entries || []);
    } catch (e) {
      setError(e instanceof Error ? e.message : "加载未成功，请稍后重试");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => { load(); }, [load]);

  function startAdd(type: EntryType) {
    setEditing(null);
    setFormOwn("");
    setFormAgent("");
    setFormType(type);
    setFormLabel("");
    setFormFields({});
    setFull(null);
    setShowForm(true);
  }

  function startEdit(entry: VaultEntry) {
    setEditing(entry);
    setFormOwn(selectionOf(entry.ownership));
    setFormAgent(agentSelectionOf(entry.ownership));
    setFormType(entry.type);
    setFormLabel(entry.label);
    // 凭据字段留空表示不修改，绝不把掩码值当新值提交。
    const initial: Record<string, string> = {};
    for (const spec of TYPE_FIELDS[entry.type]) {
      initial[spec.name] = spec.secret ? "" : (entry.fields[spec.name] || "");
    }
    setFormFields(initial);
    setFull(null);
    setShowForm(true);
  }

  async function submitForm() {
    const label = formLabel.trim();
    if (!label) { setMsg("请填写名称"); return; }
    const fields: Record<string, string> = {};
    for (const spec of TYPE_FIELDS[formType]) {
      const value = (formFields[spec.name] || "").trim();
      if (!editing && REQUIRED[formType].includes(spec.name) && !value) {
        setMsg(`请填写${spec.label}`);
        return;
      }
      // 编辑时凭据字段留空 = 不修改；新建时必填已校验，非必填空值不提交。
      if (editing && spec.secret && !value) continue;
      if (value) fields[spec.name] = value;
    }
    setMsg("");
    // 编辑未改归属（空间+员工都没改）-> 三键省略（保持原归属，
    // 删空间不锁死编辑）；任一改动三键齐带真值/显式 "" 清空
    // （后端以 space_id 出现为归属替换开关）。新建始终显式带所选归属。
    const own = editing && formOwn === selectionOf(editing.ownership)
        && formAgent === agentSelectionOf(editing.ownership)
      ? {space_id: undefined, company_id: undefined, agent_id: undefined}
      : ownershipFields(companies, formOwn, formAgent);
    try {
      if (editing) {
        await api(`/v1/vault/entries/${editing.id}`, {
          method: "PATCH",
          body: JSON.stringify({label, fields, space_id: own.space_id, company_id: own.company_id, agent_id: own.agent_id}),
        });
        setMsg("已保存修改");
      } else {
        await api("/v1/vault/entries", {
          method: "POST",
          body: JSON.stringify({type: formType, label, fields, space_id: own.space_id, company_id: own.company_id, agent_id: own.agent_id}),
        });
        setMsg(formOwn ? "已添加条目（已绑所选空间）" : "已添加条目（全局旧条目 · 未隔离 global_legacy）");
      }
      setShowForm(false);
      setEditing(null);
      await load();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "保存未成功，请稍后重试");
    }
  }

  async function removeEntry(entry: VaultEntry) {
    if (!window.confirm(`确定删除「${entry.label}」吗？删除后无法恢复。`)) return;
    try {
      await api(`/v1/vault/entries/${entry.id}`, {method: "DELETE"});
      if (full && full.id === entry.id) setFull(null);
      setMsg("已删除条目");
      await load();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "删除未成功，请稍后重试");
    }
  }

  async function viewFull(entry: VaultEntry) {
    try {
      const data = (await api(`/v1/vault/entries/${entry.id}`)) as VaultEntry;
      setFull(data);
      setMsg("");
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "查看未成功，请稍后重试");
    }
  }

  const grouped = (["login", "card", "contact"] as EntryType[])
    .filter(type => cat === "全部" || cat === type)
    .map(type => ({
      type,
      items: entries.filter(e => e.type === type && (!q.trim() || `${e.label} ${e.fields.username||""} ${e.fields.url||""}`.includes(q.trim()))),
    }));

  return <section id="settings-vault">
    <h2>Vault（凭据库）</h2>
    <p>访问凭据与密钥保存在本机 Vault（凭据库）中，不上传、不明文存放。模型密钥在模型管理中填写与更换。列表只显示掩码值；完整凭据只在你点「查看完整」时显示一次。</p>
    <div className="wb-page-actions" aria-label="Vault 搜索与锁定">
      <label>搜索<input aria-label="搜索 Vault" value={q} onChange={e=>setQ(e.target.value)} placeholder="名称、用户名或网址"/></label>
      <label>分类<select aria-label="Vault 分类" value={cat} onChange={e=>setCat(e.target.value)}><option value="全部">全部分类</option><option value="login">登录</option><option value="card">卡片</option><option value="contact">联系人</option></select></label>
      <button type="button" className="wb-primary-btn" onClick={toggleLock}>{locked?"解锁凭据库":"锁定凭据库"}</button>
      <button type="button" className="wb-primary-btn" onClick={exportVault}>导出（掩码）</button>
      <button type="button" className="wb-primary-btn" onClick={genPassword}>生成强密码</button>
      {genPw&&<span role="status">已生成：{genPw} {strength}</span>}
    </div>
    {locked&&<div className="wb-notice" role="alert">凭据库已锁定：列表与完整凭据不可读，点「解锁凭据库」恢复。</div>}
    {loading
      ? <div className="wb-empty" role="status">正在加载…</div>
      : error
        ? <div className="wb-notice" role="alert">{error}</div>
        : grouped.map(({type, items}) => <div key={type}>
          <h3>{TYPE_LABELS[type]}（{items.length}）</h3>
          {items.length === 0
            ? <div className="wb-empty" role="status">暂无{TYPE_LABELS[type]}条目。</div>
            : <div className="wb-page-list">{items.map(entry => <article key={entry.id} className="wb-result-card">
              <dl className="wb-kv">
                <div className="wb-kv-row"><dt>名称</dt><dd>{entry.label}</dd></div>
                <div className="wb-kv-row"><dt>归属</dt><dd>{ownershipLabel(entry.ownership, companies)} · {agentLabel(entry.ownership, agents)}</dd></div>
                {TYPE_FIELDS[entry.type].map(spec => <div key={spec.name} className="wb-kv-row">
                  <dt>{spec.label}</dt><dd>{entry.fields[spec.name] || "—"}</dd>
                </div>)}
              </dl>
              <div className="wb-page-actions">
                <button type="button" className="wb-primary-btn" onClick={() => viewFull(entry)}>查看完整</button>
                <button type="button" className="wb-primary-btn" onClick={() => startEdit(entry)}>编辑</button>
                <button type="button" className="wb-primary-btn" onClick={() => removeEntry(entry)}>删除</button>{entry.type==="login"&&<button type="button" className="wb-primary-btn" onClick={() => autofill(entry)}>自动填充</button>}
              </div>
            </article>)}</div>}
          <div className="wb-page-actions">
            <button type="button" className="wb-primary-btn" onClick={() => startAdd(type)}>添加{TYPE_LABELS[type]}条目</button>
          </div>
        </div>)}
    {full && <div className="wb-result-card" role="status">
      <h3>完整凭据：{full.label}</h3>
      <dl className="wb-kv">
        {TYPE_FIELDS[full.type].map(spec => <div key={spec.name} className="wb-kv-row">
          <dt>{spec.label}</dt><dd>{full.fields[spec.name] || "—"}</dd>
        </div>)}
      </dl>
      <div className="wb-page-actions">
        <button type="button" className="wb-primary-btn" onClick={() => setFull(null)}>隐藏</button>
      </div>
    </div>}
    {showForm && <div className="wb-result-card">
      <h3>{editing ? `编辑${TYPE_LABELS[formType]}条目` : `添加${TYPE_LABELS[formType]}条目`}</h3>
      <div className="wb-page-list">
        <label>名称 <input aria-label="名称" value={formLabel} onChange={e => setFormLabel(e.target.value)} /></label>
        {TYPE_FIELDS[formType].map(spec => <label key={spec.name}>{spec.label}
          {REQUIRED[formType].includes(spec.name) && !editing ? "（必填）" : ""}
          {editing && spec.secret ? "（留空表示不修改）" : ""}
          <input
            aria-label={spec.label}
            type={spec.input || "text"}
            value={formFields[spec.name] || ""}
            onChange={e => {setFormFields({...formFields, [spec.name]: e.target.value}); if(spec.name==="password")checkStrength(e.target.value)}}
          />
        </label>)}
      </div>
      <OwnershipPicker label="条目归属空间" value={formOwn} onChange={(v) => {setFormOwn(v); setFormAgent("");}} companies={companies} loadError={companiesError} />
      <AgentPicker label="条目归属员工" value={formAgent} onChange={setFormAgent} agents={agents} spaceSelection={formOwn} loadError={agentsError} />
      <div className="wb-page-actions">
        <button type="button" className="wb-primary-btn" onClick={submitForm}>保存</button>
        <button type="button" className="wb-primary-btn" onClick={() => { setShowForm(false); setEditing(null); }}>取消</button>
      </div>
    </div>}
    {strength&&<p role="status">密码{strength}</p>}{msg && <span role="status">{msg}</span>}
  </section>;
}
