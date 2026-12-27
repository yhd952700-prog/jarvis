// Employee profile island: read-only profile + full edit form, one authority.
// Sectioned profile/settings structure adapted from OpenMausBot bot-panel
// DetailsTab/SettingsPage (a6a2b8b4, Apache-2.0) and Rakazo bot-settings
// PanelSection/SettingsCard + bot-profile-patch (1cf4ae33, Apache-2.0);
// budget summary shape adapted from Paperclip AgentBudgetsPanel
// (76e93e69, MIT); Hermes profiles detail (f475d8c5, MIT) and OpenClaw
// agents memory panel (66c4daa2, MIT, Solid — form only) audited, no code
// copied. OpenMausBot enterprise/ was not read or used.
// State authority stays with the JARVIS adapter/store bridge: the island
// renders a structured snapshot, holds only local form fields, and emits
// intents. Live sections (curated memory / permission / budget) load via
// bridge callbacks scoped to the employee's own Space by the host.
// Styling lives in the single ui2 stylesheet — no component-local style.
import React, { useEffect, useState } from "react";
import { FormSelect } from "./form-island";
import { COPY } from "./copy";
import { createRoot } from "react-dom/client";
import { AvatarEditor, AVATAR_SOURCE_MAX_BYTES, AVATAR_SOURCE_TYPES }
  from "./avatar-editor";
import { EmptyState, LoadingSkeleton } from "./state-island";
import { ActionPanel, type OrgAction, type OrgActionFn }
  from "./org-stage-island";

export interface ProfileData {
  id: string; name: string; desc: string; role: string; dept: string;
  companyId: string; parentAgentId: string;
  avatarId: string | null; customAvatar: string | null;
  avatarSrc: string; avatarAlt: string;
  birthday: string; personality: string[]; personalityDesc: string;
  statusLabel: string; spaceLabel: string; bossLabel: string;
  // Real status for mascot motion (host statusOf authority).
  status?: string;
  model: string; backupModel: string; memoryScope: string;
  providerId: string; skills: string; toolPerm: string;
  permProfile: string; approval: string;
  collaborators: string[]; notifyEvents: string[];
  budgetAlertUSD: number | null;
  advancedConfig: Record<string, any> | null;
  configSource: string;
}
export interface ProfileForm {
  advancedConfig: Record<string, any>;
  name: string; desc: string; role: string; dept: string;
  parentAgentId: string; model: string; backupModel: string;
  memoryScope: string; providerId: string; skills: string;
  birthday: string; personality: string[]; personalityDesc: string;
  companyId: string; companyNewName: string;
  collaborators: string[]; notifyEvents: string[];
  budgetAlertUSD: number | null;
  toolPerm: string; permProfile: string; approval: string; perm: string;
  avatar_id: string | null; custom_avatar: string | null;
}
export interface ProfileSections {
  curated: string[]; curatedError: string;
  permissionLabel: string; approvalLabel: string; budgetLabel: string;
}
export interface ProfileBridge {
  data: ProfileData;
  avatars: { id: string; name: string; src: string }[];
  companies: { id: string; name: string }[];
  bosses: { id: string; name: string }[];
  peers: { id: string; name: string }[];
  deptOptions: string[];
  modelGroups: { label: string; options: string[] }[];
  hasApiModels: boolean;
  allSkills: string[];
  allApps?: { id: string; name: string }[];
  approvalOptions: string[];
  live: boolean;
  loadSections(): Promise<ProfileSections>;
  addCurated(text: string): Promise<string[]>;
  removeCurated(text: string): Promise<string[]>;
  onSave(form: ProfileForm): Promise<ProfileData>;
  onUploadAvatar?(file: File): Promise<string>;
  onDeleteAvatar?(): Promise<void>;
  onClose(): void;
  onArchive(): void;
  onDelete(): void;
  onShowModels(): void;
  onEmployeeAction?: OrgActionFn;
}

/* 接口586 A组织簇：员工档案/权限档案管理动作目录（真接 Adapter）。 */
const EMPLOYEE_ACTIONS: OrgAction[] = [
 {"id": "pauseEmployeeV1", "label": "暂停员工（档案面）", "group": "生命周期", "fields": [{"k": "agentId", "label": "员工", "req": true, "def": "@name"}]},
 {"id": "resumeEmployeeV1", "label": "恢复员工（档案面）", "group": "生命周期", "fields": [{"k": "agentId", "label": "员工", "req": true, "def": "@name"}]},
 {"id": "restoreEmployee", "label": "恢复已归档员工", "group": "生命周期", "fields": [{"k": "id", "label": "员工 ID", "req": true, "def": "@id"}]},
 {"id": "copyEmployee", "label": "复制员工", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.name", "label": "副本名"}, {"k": "body.copy_skills", "label": "复制技能", "type": "checkbox", "def": "true"}, {"k": "body.copy_capabilities", "label": "复制能力", "type": "checkbox", "def": "true"}, {"k": "body.copy_prompts", "label": "复制提示词", "type": "checkbox", "def": "true"}]},
 {"id": "exportEmployee", "label": "导出员工配置", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}]},
 {"id": "getProbation", "label": "试用期状态", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}]},
 {"id": "promoteProbation", "label": "试用期转正", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.reason", "label": "原因"}]},
 {"id": "demoteProbation", "label": "打回试用期", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.reason", "label": "原因"}], "confirm": "确认把该员工打回试用期？"},
 {"id": "getEmployeeQuality", "label": "员工质量", "group": "生命周期", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}]},
 {"id": "releaseEmployeeBudget", "label": "预算放行（临时额度）", "group": "预算与模型", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.extra_cost", "label": "追加费用", "type": "number"}, {"k": "body.extra_calls", "label": "追加调用数", "type": "number"}, {"k": "body.extra_tokens", "label": "追加 Token", "type": "number"}, {"k": "body.hours", "label": "有效小时", "type": "number", "def": "24"}, {"k": "body.reason", "label": "原因"}]},
 {"id": "getEmployeeModel", "label": "专用模型", "group": "预算与模型", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}]},
 {"id": "setEmployeeModel", "label": "设置专用模型（空=清除）", "group": "预算与模型", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.model_id", "label": "模型配置 ID（空=改回全局默认）", "type": "nulltext"}]},
 {"id": "listCorrectionRules", "label": "纠正规矩", "group": "纠错与记忆", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "includeRevoked", "label": "含已撤销", "type": "checkbox"}]},
 {"id": "addCorrectionRule", "label": "新增纠正规矩", "group": "纠错与记忆", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "body.content", "label": "规矩内容", "type": "textarea", "req": true}, {"k": "body.source", "label": "来源"}]},
 {"id": "revokeCorrectionRule", "label": "撤销纠正规矩", "group": "纠错与记忆", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}, {"k": "ruleId", "label": "规矩 ID", "req": true}, {"k": "body.reason", "label": "撤销原因"}], "confirm": "确认撤销这条纠正规矩？"},
 {"id": "listEmployeeMemories", "label": "员工产生的记忆", "group": "纠错与记忆", "fields": [{"k": "name", "label": "员工名", "req": true, "def": "@name"}]},
 {"id": "listBotMemory", "label": "员工记忆条目", "group": "纠错与记忆", "fields": [{"k": "botId", "label": "员工 ID", "req": true, "def": "@id"}]},
 {"id": "writeBotMemory", "label": "写入员工记忆", "group": "纠错与记忆", "fields": [{"k": "botId", "label": "员工 ID", "req": true, "def": "@id"}, {"k": "body.text", "label": "记忆内容", "type": "textarea", "req": true}]},
 {"id": "listSharedBotMemory", "label": "共享记忆检索", "group": "纠错与记忆", "fields": [{"k": "botId", "label": "员工 ID", "req": true, "def": "@id"}, {"k": "q", "label": "检索词"}, {"k": "limit", "label": "条数", "type": "number", "def": "20"}]},
 {"id": "deleteBotMemory", "label": "删除记忆条目", "group": "纠错与记忆", "fields": [{"k": "botId", "label": "员工 ID", "req": true, "def": "@id"}, {"k": "entryId", "label": "记忆条目 ID", "req": true}], "confirm": "确认删除该记忆条目？"},
 {"id": "patchCuratedMemory", "label": "改精选记忆", "group": "纠错与记忆", "fields": [{"k": "botId", "label": "员工 ID", "req": true, "def": "@id"}, {"k": "body.old_text", "label": "原文", "type": "textarea", "req": true}, {"k": "body.content", "label": "新文", "type": "textarea", "req": true}]},
 {"id": "listAgentPermissions", "label": "已配置员工权限", "group": "权限档案", "fields": [{"k": "spaceId", "label": "空间 ID（可选）"}]},
 {"id": "listPermissionAudit", "label": "权限审计", "group": "权限档案", "fields": [{"k": "agentId", "label": "员工 ID", "def": "@id"}, {"k": "limit", "label": "条数", "type": "number", "def": "50"}]},
 {"id": "listPermissionPolicies", "label": "审批策略列表", "group": "权限档案"},
 {"id": "createPermissionPolicy", "label": "新建审批策略", "group": "权限档案", "fields": [{"k": "body.name", "label": "策略名", "req": true}, {"k": "body.description", "label": "说明"}, {"k": "body.mode", "label": "模式", "def": "ask_risky"}, {"k": "body.rules", "label": "规则 JSON", "type": "json"}]},
 {"id": "patchPermissionPolicy", "label": "改审批策略", "group": "权限档案", "fields": [{"k": "policyId", "label": "策略 ID", "req": true}, {"k": "body.name", "label": "新名"}, {"k": "body.description", "label": "新说明"}, {"k": "body.mode", "label": "模式", "type": "text"}, {"k": "body.rules", "label": "规则 JSON", "type": "json"}]},
 {"id": "deletePermissionPolicy", "label": "删除审批策略", "group": "权限档案", "fields": [{"k": "policyId", "label": "策略 ID", "req": true}], "confirm": "确认删除该审批策略？"},
];

const APPROVAL_BOUNDARY =
  "付款 / 购买 / 合同 / 支出 / API Key 是保留边界，始终需 Hughes 确认，不在「全部开放」范围内，不得擅自放宽";
// Approval hint single source (sixth batch B: the walkfix
// enhanceAdvanced enhancer that rewrote #approvalHint / the approval
// options / hid the tool-permission select after render is deleted;
// the island renders the final options and hint directly).
function approvalHint(v: string, live: boolean): string {
  const base = "保留边界：" + APPROVAL_BOUNDARY +
    "。敏感类：对外发送 / 发布始终先经你批准。" +
    (live ? "权限与审批保存到真实后端。" : "未连接后端：只保存选择，不真实放行。");
  return (v || "").indexOf("全部开放") === 0
    ? "已选全部开放：保留边界与敏感类以外的动作不再逐项等你审批，直接执行。" + base
    : "审批规则决定动作执行前要不要等你批准；权限方案决定它能做什么，两者分开设置。" + base;
}
// One permission choice: tool permission is derived from the permission
// profile (formerly the walkfix enhancer hid #fToolPerm and synced it
// from #fPermProfile after render).
function toolPermOf(permProfile: string): string {
  return /全部开放/.test(permProfile)
    ? "全部开放（当前环境实际支持的权限；保留边界仍需确认）"
    : /只读/.test(permProfile)
      ? "安全默认（只读与拟稿优先）"
      : "可执行本地工具，重要动作先批准";
}
function approvalShort(v: string): string {
  v = v || "";
  if (v.indexOf("全部开放") === 0) return "全部开放";
  if (v.indexOf("全部动作") === 0) return "全部动作先批";
  if (v.indexOf("重要动作") === 0) return "重要动作先批";
  return "保留边界始终确认";
}
function skillsDisabled(v: string): string[] {
  const m = String(v || "").match(/已关闭：([^）)]+)/);
  return m ? m[1].split(/[、,，]/).map((x) => x.trim()).filter(Boolean) : [];
}
function skillsValue(off: string[]): string {
  return off.length ? "全部可用（已关闭：" + off.join("、") + "）" : "全部可用";
}
function isObj(v: any): boolean { return !!v && typeof v === "object" && !Array.isArray(v); }
function str(v: any, d = ""): string { return typeof v === "string" && v ? v : d; }
function strArr(v: any): string[] {
  return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
}

// advanced_config normalization (single source; formerly the profile-page
// script's advCfgOf). Defaults are structure only — configSource in the
// snapshot states whether values are backend truth or default structure.
function advCfgOf(e: ProfileData): Record<string, any> {
  const d: Record<string, any> = {
    version: 1,
    identity: { position: "", collaboration_role: "member", is_chief: false },
    model_memory: { provider_id: "", memory: { private: true, department_shared: false, space_knowledge: false, company_knowledge: false } },
    skills_tools: { disabled_skills: [], disabled_apps: [], plugins_enabled: true, mcp_enabled: true,
      tool_categories: { browser: true, computer: true, terminal: false, files: true, mcp: true, plugins: true } },
    security: { permission_profile: "inherit_global", approval_policy: "ask_risky",
      reserved_boundary: ["payment", "purchase", "contract", "spending", "credential"] },
    collaboration: { mode: "same_space", peer_agent_ids: [], scope: "same_space",
      notifications: { completed: true, blocked: true, approval: true, budget: true } },
    budget: { soft_limit_usd: null, warn_at_ratio: 0.8, monthly_token_limit: null,
      model_resource_note: "", soft_only: true },
  };
  const c = isObj(e.advancedConfig) ? (e.advancedConfig as Record<string, any>) : null;
  if (!c) return d;
  const m = (a: any, b: any) => ({ ...a, ...(isObj(b) ? b : {}) });
  const ident = m(d.identity, c.identity);
  ident.position = str(ident.position);
  ident.collaboration_role = ["chief", "lead"].includes(ident.collaboration_role)
    ? ident.collaboration_role : (ident.is_chief ? "chief" : "member");
  ident.is_chief = ident.collaboration_role === "chief";
  const sec = m(d.security, c.security);
  sec.reserved_boundary = strArr(sec.reserved_boundary).length
    ? strArr(sec.reserved_boundary) : d.security.reserved_boundary;
  sec.permission_profile = str(sec.permission_profile, d.security.permission_profile);
  sec.approval_policy = str(sec.approval_policy, d.security.approval_policy);
  const col = m(d.collaboration, c.collaboration);
  col.mode = str(col.mode, d.collaboration.mode);
  col.scope = str(col.scope, d.collaboration.scope);
  col.peer_agent_ids = strArr(col.peer_agent_ids);
  const bud = m(d.budget, c.budget);
  bud.soft_limit_usd = Number.isFinite(bud.soft_limit_usd) ? bud.soft_limit_usd : null;
  bud.warn_at_ratio = Number.isFinite(bud.warn_at_ratio) ? bud.warn_at_ratio : d.budget.warn_at_ratio;
  bud.monthly_token_limit = Number.isFinite(bud.monthly_token_limit) ? bud.monthly_token_limit : null;
  bud.model_resource_note = str(bud.model_resource_note);
  const st = isObj(c.skills_tools) ? c.skills_tools : {};
  return {
    version: 1, identity: ident,
    model_memory: { provider_id: str((c.model_memory || {}).provider_id),
      memory: m(d.model_memory.memory, (c.model_memory || {}).memory) },
    skills_tools: { disabled_skills: strArr(st.disabled_skills),
      disabled_apps: strArr(st.disabled_apps),
      plugins_enabled: st.plugins_enabled !== false,
      mcp_enabled: st.mcp_enabled !== false,
      tool_categories: m(d.skills_tools.tool_categories, st.tool_categories) },
    security: sec,
    collaboration: { mode: col.mode, scope: col.scope, peer_agent_ids: col.peer_agent_ids,
      notifications: m(d.collaboration.notifications, col.notifications) },
    budget: bud,
  };
}

function Row({ k, v }: { k: string; v: string }) {
  return <div className="set-line"><div><b>{k}</b><span>{v}</span></div></div>;
}
function Group({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <details className="bc-dgroup" data-adv-group={n}>
      <summary>{title}</summary>{children}
    </details>
  );
}

function ProfileView({ bridge, data, onEdit }: {
  bridge: ProfileBridge; data: ProfileData; onEdit(): void;
}) {
  const [sections, setSections] = useState<ProfileSections | null>(null);
  const [sectionsErr, setSectionsErr] = useState("");
  const [curInput, setCurInput] = useState("");
  const [curBusy, setCurBusy] = useState(false);
  useEffect(() => {
    if (!bridge.live) return;
    let alive = true;
    bridge.loadSections()
      .then((s) => { if (alive) setSections(s); })
      .catch((e: any) => { if (alive) setSectionsErr(String(e?.message ?? e)); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data.id]);
  const c = advCfgOf(data);
  const isChief = c.identity.collaboration_role === "chief";
  const isLead = c.identity.collaboration_role === "lead";
  const roleLbl = isChief ? "CEO"
    : c.identity.collaboration_role === "lead" ? "空间负责人" : "成员";
  const chainLbl = isChief
    ? "CEO 管理所有空间负责人，向 Hughes 汇报"
    : c.identity.collaboration_role === "lead"
      ? "空间负责人管理本空间成员，向 CEO 汇报"
      : "成员向空间负责人汇报，再由 CEO 向 Hughes 汇报";
  const mem = c.model_memory.memory;
  const onOff = (v: any) => (v ? "开" : "关");
  const memTxt = "私有 " + onOff(mem.private !== false) + " · 部门共享 " + onOff(mem.department_shared) +
    " · 空间知识 " + onOff(mem.space_knowledge) + " · 空间共享知识 " + onOff(mem.company_knowledge);
  const off: string[] = c.skills_tools.disabled_skills || [];
  const cats = c.skills_tools.tool_categories || {};
  const catTxt = ([["browser", "浏览器"], ["computer", "电脑"], ["terminal", "终端"],
    ["files", "文件"], ["mcp", "扩展"], ["plugins", "插件"]] as [string, string][])
    .map(([k, label]) => label + (k === "terminal" ? "(后端开关控制)" : "") + " " + onOff(cats[k])).join(" · ");
  const permLbl = ({ inherit_global: "继承全局默认", readonly: "只读与拟稿",
    all_open: "全部开放(保留边界审批不变)", custom: "自定义" } as Record<string, string>)
    [c.security.permission_profile] || c.security.permission_profile;
  const apprLbl = ({ ask_risky: COPY.approvalAskRisky, ask_all: COPY.approvalAskAll,
    auto_all: "全部开放(保留边界仍需确认)" } as Record<string, string>)
    [c.security.approval_policy] || c.security.approval_policy;
  const boundLbl: Record<string, string> = { payment: "付款", purchase: "购买", contract: "合同",
    spending: "支出", credential: "API Key" };
  const boundTxt = (c.security.reserved_boundary || [])
    .map((k: string) => boundLbl[k] || k).join(" / ") || "付款 / 购买 / 合同 / 支出 / API Key";
  const col = c.collaboration;
  const peerTxt = (col.peer_agent_ids || []).map((id: string) => {
    const p = bridge.peers.find((x) => x.id === id);
    return p ? p.name : "已不在当前名单：" + String(id).slice(0, 13) + "…";
  }).join("、");
  const colTxt = col.mode === "none" ? "不协作"
    : col.mode === "selected" ? "只与指定员工协作" + (peerTxt ? "：" + peerTxt : "（未指定）")
    : COPY.sameSpaceCollab;
  const ntf = col.notifications || {};
  const ntfTxt = ([["completed", "任务完成"], ["blocked", "受阻"], ["approval", "待审批"],
    ["budget", "预算提醒"]] as [string, string][])
    .map(([k, label]) => label + " " + onOff(ntf[k])).join(" · ");
  const bud = c.budget;
  const budTxt = bud.soft_limit_usd != null
    ? "软上限 $" + bud.soft_limit_usd + " · " + Math.round((bud.warn_at_ratio || 0.8) * 100) + "% 提醒"
    : "未设软上限";
  const pers = data.personality.length ? data.personality.join("、") : "接通模型后由它自己讲述";
  async function curatedAct(fn: () => Promise<string[]>) {
    if (curBusy) return;
    setCurBusy(true);
    try {
      const entries = await fn();
      setSections((s) => (s ? { ...s, curated: entries, curatedError: "" } : s));
      setCurInput("");
    } catch (e: any) {
      setSections((s) => (s ? { ...s, curatedError: String(e?.message ?? e) } : s));
    } finally { setCurBusy(false); }
  }
  return (
    <div className="jc-profile">
      <button type="button" className="modal-close" aria-label="关闭"
        onClick={() => bridge.onClose()}>×</button>
      <div className="jc-profile-head">
        <div className={"jc-profile-av av-anim-" + (data.status || "idle")}>
          <img loading="lazy" decoding="async" src={data.avatarSrc} alt={data.avatarAlt} />
        </div>
        <h3 className="jc-profile-name">{data.name}</h3>
        <p className="jc-profile-desc">{data.desc || data.role}</p>
      </div>
      <div className="set-card jc-profile-card">
        <Row k="生日" v={data.birthday || "—"} />
        <Row k="性格" v={pers} />
        <Row k="职责" v={data.desc || data.role || "—"} />
        <Row k="状态" v={data.statusLabel} />
        <Row k="空间" v={isChief ? "全部空间" : data.spaceLabel} />
        <Row k="部门" v={isChief || isLead ? "无部门" : (data.dept || "未分部门")} />
        <Row k="汇报对象" v={data.bossLabel} />
        <Row k="模型" v={data.model || "继承全局默认"} />
        <Row k="用量" v="见设置 · 用量" />
      </div>
      <p className="sub jc-profile-src">高级配置来源：{data.configSource}</p>
      <Group n={1} title="1 身份组织">
        <Row k="身份" v={roleLbl} />
        <Row k="岗位" v={data.role || roleLbl} />
        <Row k="部门" v={isChief || isLead ? "无部门" : (data.dept || "未分部门")} />
        <Row k="归属空间" v={isChief ? "全部空间" : data.spaceLabel} />
        <Row k="汇报对象" v={data.bossLabel} />
        <Row k="汇报链" v={"成员 → 空间负责人 → CEO → Hughes（" + chainLbl + "）"} />
      </Group>
      <Group n={2} title="2 模型与记忆">
        <Row k="供应商" v={data.providerId || (bridge.live ? "后端未提供 / 未设置" : "未设置（继承全局默认供应商）")} />
        <Row k="当前模型" v={data.model || "继承全局默认"} />
        <Row k="备用模型" v={data.backupModel || "继承全局默认"} />
        <Row k="记忆范围" v={({ private: "私有", department: "部门", global: "全局" } as Record<string, string>)[data.memoryScope] || data.memoryScope || "私有"} />
        <Row k="记忆开关" v={memTxt} />
      </Group>
      <Group n={3} title="3 技能与应用">
        <Row k="技能" v={off.length ? "已关闭：" + off.join("、") : "全部可用"} />
        <Row k="连接应用" v={(c.skills_tools.disabled_apps || []).length
          ? "已关闭：" + (c.skills_tools.disabled_apps || []).join("、") : "全部默认可用"} />
        <Row k="插件 / 扩展" v={"插件 " + onOff(c.skills_tools.plugins_enabled) +
          " · 扩展 " + onOff(c.skills_tools.mcp_enabled)} />
        <Row k="工具" v={catTxt} />
      </Group>
      <Group n={4} title="4 安全与审批">
        <Row k="权限" v={sections?.permissionLabel || permLbl} />
        <Row k="审批" v={sections?.approvalLabel || apprLbl} />
        <Row k="保留边界" v={boundTxt + " 始终需 Hughes 确认"} />
      </Group>
      <Group n={5} title="5 协作与通知">
        <Row k="协作范围" v={colTxt} />
        <Row k="通知" v={ntfTxt} />
      </Group>
      <Group n={6} title="6 预算与限制">
        <Row k="月预算" v={budTxt + " · 软提醒不中断"} />
        <Row k="月额度软上限" v={bud.monthly_token_limit != null ? String(bud.monthly_token_limit) : "未设"} />
        <Row k="模型资源说明" v={bud.model_resource_note || "未填写"} />
        {bridge.live && <Row k="后端硬预算" v={sections ? sections.budgetLabel : "正在读取…"} />}
      </Group>
      <Group n={7} title="7 记忆精选">
        {!bridge.live
          ? <p className="sub">还没连接后端，精选记忆连接后在这里显示，不显示假数据。</p>
          : !sections && !sectionsErr
            ? <LoadingSkeleton label="正在读取…" rows={2} />
            : (
              <>
                {(sectionsErr || sections?.curatedError) &&
                  <p className="sub" role="alert">{sectionsErr || sections?.curatedError}</p>}
                {sections && sections.curated.length
                  ? sections.curated.map((t) => (
                    <div className="set-line" key={t}><div><span>{t}</span></div>
                      <button type="button" className="chip chip-danger" disabled={curBusy}
                        onClick={() => void curatedAct(() => bridge.removeCurated(t))}>删除</button>
                    </div>))
                  : sections && !sections.curatedError && (
                    <EmptyState title="暂无精选记忆"
                      text="在下面记一条，之后会一直带着。" />)}
                <label>新增精选记忆
                  <input value={curInput} placeholder="记一条精选记忆（有界，超限拒绝）"
                    onChange={(e) => setCurInput(e.target.value)} />
                </label>
                <button type="button" className="chip" disabled={curBusy || !curInput.trim()}
                  onClick={() => void curatedAct(() => bridge.addCurated(curInput.trim()))}>记住</button>
              </>
            )}
      </Group>
      {bridge.live && bridge.onEmployeeAction ? (
        <ActionPanel title="员工管理（生命周期 / 预算模型 / 纠错记忆 / 权限档案）"
          actions={EMPLOYEE_ACTIONS}
          defaults={{ name: data.name, id: data.id }}
          onAction={bridge.onEmployeeAction} />
      ) : (
        <p className="sub">员工管理需连接后端后使用，未连接时不显示假入口。</p>
      )}
      <div className="danger-zone">
        <div className="dz-title">危险操作</div>
        <div className="dz-note">{COPY.archiveNote}</div>
        <div className="dz-btns">
          <button type="button" onClick={() => bridge.onArchive()}>归档员工</button>
          <button type="button" onClick={() => bridge.onDelete()}>删除员工</button>
        </div>
      </div>
      <div className="modal-foot">
        <button type="button" className="btn-g"
          onClick={() => bridge.onClose()}>关闭</button>
        <button type="button" className="btn-p" onClick={onEdit}>编辑</button>
      </div>
    </div>
  );
}

interface EditState {
  name: string; desc: string; role: string; dept: string;
  companyId: string; companyNewName: string; parentAgentId: string;
  avatarId: string | null; customAvatar: string | null;
  model: string; backupModel: string; memoryScope: string; providerId: string;
  disabledSkills: string[]; disabledApps: string[];
  plugins: boolean; mcp: boolean;
  toolCategories: Record<string, boolean>;
  memDept: boolean; memSpace: boolean; memCompany: boolean;
  permProfile: string; approval: string;
  collaborators: string[]; collabScope: string;
  monthlyToken: string; notifyEvents: string[]; budgetAlert: string;
  warnRatio: string; modelNote: string;
}
const PERM_LABELS: Record<string, string> = {
  inherit_global: "继承全局默认", readonly: "只读与拟稿",
  custom: "自定义（创建后在员工资料细调）",
  all_open: "全部开放（权限范围；保留边界审批不变）",
};
function editInit(d: ProfileData): EditState {
  // Same source as the view: advanced_config truth. Snapshot label
  // fields (collaborators/notifyEvents/budgetAlertUSD/permProfile/
  // approval) are not derived from the config by the host, so
  // deriving the edit form from them alone overwrote the backend
  // peer list / notifications / soft limit / disabled lists /
  // security codes on save (beauty6-b17).
  const c = advCfgOf(d);
  const hasCfg = isObj(d.advancedConfig);
  let approval = hasCfg
    ? ({ ask_all: COPY.approvalAskAll, ask_risky: COPY.approvalAskRisky,
        auto_all: "全部开放（不逐项审批；付款 / 购买 / 合同 / 支出 / API Key 仍需 Hughes 确认）" } as Record<string, string>)
        [c.security.approval_policy] || COPY.approvalAskRisky
    : (d.approval || COPY.approvalAskRisky);
  if (approval.indexOf("全部开放") === 0 && approval.indexOf("不逐项") < 0)
    approval = "全部开放（不逐项审批；付款 / 购买 / 合同 / 支出 / API Key 仍需 Hughes 确认）";
  else if (approval.indexOf("全部开放") !== 0 &&
           approval.indexOf("全部动作") !== 0)
    approval = COPY.approvalAskRisky;
  let permProfile = hasCfg
    ? (PERM_LABELS[c.security.permission_profile] || "继承全局默认")
    : (d.permProfile || "继承全局默认");
  if (permProfile === "全部开放") permProfile = PERM_LABELS.all_open;
  if (permProfile === "安全默认") permProfile = "继承全局默认";
  if (/开发|运营/.test(permProfile)) permProfile = PERM_LABELS.custom;
  const mem = c.model_memory.memory;
  const ntf = c.collaboration.notifications || {};
  const notifyFromCfg = ([["completed", "completed"], ["blocked", "blocked"],
    ["approval", "awaiting_approval"], ["budget", "budget_alert"]] as [string, string][])
    .filter(([k]) => ntf[k] !== false).map(([, v]) => v);
  return {
    name: d.name, desc: d.desc, role: d.role,
    dept: d.dept && d.dept !== "未分部门" ? d.dept : "",
    companyId: d.companyId, companyNewName: "", parentAgentId: d.parentAgentId,
    avatarId: d.avatarId, customAvatar: d.customAvatar,
    model: d.model || "继承全局默认", backupModel: d.backupModel || "继承全局默认",
    memoryScope: d.memoryScope || "private", providerId: d.providerId || "",
    disabledSkills: [...new Set([...(c.skills_tools.disabled_skills || []),
      ...skillsDisabled(d.skills)])],
    disabledApps: [...(c.skills_tools.disabled_apps || [])],
    plugins: c.skills_tools.plugins_enabled !== false,
    mcp: c.skills_tools.mcp_enabled !== false,
    toolCategories: { ...(c.skills_tools.tool_categories || {}) },
    memDept: !!mem.department_shared, memSpace: !!mem.space_knowledge,
    memCompany: !!mem.company_knowledge,
    permProfile, approval,
    collaborators: hasCfg ? [...(c.collaboration.peer_agent_ids || [])]
      : [...d.collaborators],
    collabScope: c.collaboration.mode || "same_space",
    monthlyToken: c.budget.monthly_token_limit == null ? "" : String(c.budget.monthly_token_limit),
    notifyEvents: hasCfg ? notifyFromCfg
      : d.notifyEvents.length ? [...d.notifyEvents]
      : ["completed", "blocked", "awaiting_approval", "budget_alert"],
    budgetAlert: c.budget.soft_limit_usd != null
      ? String(c.budget.soft_limit_usd)
      : d.budgetAlertUSD == null ? "" : String(d.budgetAlertUSD),
    warnRatio: String(Math.round((c.budget.warn_at_ratio || 0.8) * 100)),
    modelNote: c.budget.model_resource_note || "",
  };
}
function buildForm(d: ProfileData, f: EditState): ProfileForm {
  const prev: Record<string, any> = isObj(d.advancedConfig) ? (d.advancedConfig as Record<string, any>) : {};
  const permCode = /全部开放/.test(f.permProfile) ? "all_open"
    : /只读/.test(f.permProfile) ? "readonly"
    : /自定义/.test(f.permProfile) ? "custom" : "inherit_global";
  const apprCode = /全部动作/.test(f.approval) ? "ask_all"
    : /全部开放/.test(f.approval) ? "auto_all" : "ask_risky";
  const mt = f.monthlyToken !== "" ? Number(f.monthlyToken) : null;
  const warnPct = Number(f.warnRatio);
  const warnRatio = Number.isFinite(warnPct) && warnPct > 0 && warnPct <= 100
    ? warnPct / 100 : 0.8;
  const notify = (k: string) => f.notifyEvents.includes(k);
  const advancedConfig = {
    version: 1,
    identity: { ...(prev.identity || {}), position: f.role.trim(),
      collaboration_role: (prev.identity || {}).collaboration_role || "member",
      is_chief: (prev.identity || {}).collaboration_role === "chief" },
    model_memory: { provider_id: f.providerId.trim(),
      memory: { private: true,
        department_shared: f.memDept,
        space_knowledge: f.memSpace,
        company_knowledge: f.memCompany } },
    skills_tools: { ...(prev.skills_tools || {}),
      disabled_skills: f.disabledSkills,
      disabled_apps: f.disabledApps,
      plugins_enabled: f.plugins,
      mcp_enabled: f.mcp,
      tool_categories: f.toolCategories },
    security: { permission_profile: permCode, approval_policy: apprCode,
      reserved_boundary: (prev.security || {}).reserved_boundary ||
        ["payment", "purchase", "contract", "spending", "credential"] },
    collaboration: { mode: f.collabScope, scope: "same_space",
      peer_agent_ids: f.collaborators,
      notifications: { completed: notify("completed"), blocked: notify("blocked"),
        approval: notify("awaiting_approval"), budget: notify("budget_alert") } },
    budget: { soft_limit_usd: f.budgetAlert !== "" ? Number(f.budgetAlert) : null,
      warn_at_ratio: warnRatio,
      monthly_token_limit: mt != null && Number.isFinite(mt) ? mt : null,
      model_resource_note: f.modelNote.trim(),
      soft_only: true },
  };
  return {
    advancedConfig,
    name: f.name.trim(), desc: f.desc.trim(), role: f.role.trim(),
    dept: (f.dept.trim() === "未分部门" ? "" : f.dept.trim()) || "未分部门",
    parentAgentId: f.parentAgentId, model: f.model, backupModel: f.backupModel,
    memoryScope: f.memCompany || f.memSpace ? "global"
      : f.memDept ? "department" : "private",
    providerId: f.providerId.trim(),
    skills: skillsValue(f.disabledSkills),
    // Birthday is immutable and personality is never fabricated: both are
    // carried through unchanged from the snapshot.
    birthday: d.birthday,
    personality: d.personality.length ? d.personality : [],
    personalityDesc: d.personality.length ? d.personalityDesc : "",
    companyId: f.companyId === "__new" ? "" : f.companyId,
    companyNewName: f.companyId === "__new" ? f.companyNewName.trim() : "",
    collaborators: f.collaborators, notifyEvents: f.notifyEvents,
    budgetAlertUSD: f.budgetAlert !== "" ? Number(f.budgetAlert) : null,
    toolPerm: toolPermOf(f.permProfile), permProfile: f.permProfile,
    approval: f.approval, perm: f.approval,
    avatar_id: f.avatarId || null, custom_avatar: f.customAvatar || null,
  };
}

function ProfileEdit({ bridge, data, onSaved, onCancel }: {
  bridge: ProfileBridge; data: ProfileData;
  onSaved(d: ProfileData): void; onCancel(): void;
}) {
  const [f, setF] = useState<EditState>(() => editInit(data));
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [pendingAvatar, setPendingAvatar] = useState<File | null>(null);
  const [openGroup, setOpenGroup] = useState(-1);
  const set = (patch: Partial<EditState>) => setF((s) => ({ ...s, ...patch }));
  const toggleIn = (list: string[], v: string) =>
    list.includes(v) ? list.filter((x) => x !== v) : [...list, v];
  async function save() {
    if (busy) return;
    if (!f.name.trim() || !f.desc.trim()) { setErr("名称和职责不能为空"); return; }
    if (f.companyId === "__new") { setErr("编辑时新建空间请先建好再选"); return; }
    setBusy(true); setErr("");
    try {
      const updated = await bridge.onSave(buildForm(data, f));
      onSaved(updated);
    } catch (e: any) {
      setErr(String(e?.message ?? e));
      setBusy(false);
    }
  }
  const advSummary = "模型：" + (f.model === "inherit" ? "继承全局默认" : f.model) +
    " · 权限：" + f.permProfile + " · 审批：" + approvalShort(f.approval);
  const sub = (i: number, title: string, children: React.ReactNode) => (
    <details className="adv-sub" open={openGroup === i}
      onToggle={(e) => {
        const open = (e.target as HTMLDetailsElement).open;
        if (open) setOpenGroup(i);
        else if (openGroup === i) setOpenGroup(-1);
      }}>
      <summary>{title}</summary>{children}
    </details>
  );
  const [modelNote, setModelNote] = useState("");
  const modelOption = (o: string, disabledValue?: string) => {
    const dis = Boolean(disabledValue) && o === disabledValue &&
      o !== "继承全局默认";
    return <option key={o} value={o} disabled={dis}>{o}</option>;
  };
  const modelSelect = (id: string, value: string,
    onChange: (v: string) => void, disabledValue?: string) => (
    <FormSelect id={id} value={value} onValueChange={(v) => onChange(v)} searchable aria-label="模型">
      {bridge.modelGroups.map((g) => g.label
        ? <optgroup key={g.label} label={g.label}>
            {g.options.map((o) => modelOption(o, disabledValue))}
          </optgroup>
        : g.options.map((o) => modelOption(o, disabledValue)))}
    </FormSelect>
  );
  const setMainModel = (v: string) => {
    if (v !== "继承全局默认" && f.backupModel === v) {
      set({ model: v, backupModel: "继承全局默认" });
      setModelNote("备用模型不能与主模型相同，已改回继承全局默认。");
    } else { set({ model: v }); setModelNote(""); }
  };
  return (
    <div className="jc-profile-edit">
      <button type="button" className="modal-close" aria-label="关闭"
        onClick={() => bridge.onClose()}>×</button>
      <h3>编辑员工 · {data.name}</h3>
      <label>名字
        <input id="fName" value={f.name} placeholder="给它起个名字"
          onChange={(e) => set({ name: e.target.value })} />
      </label>
      <label>一句话职责
        <textarea id="fDesc" rows={2} value={f.desc}
          placeholder="例如：负责市场调研，盯东南亚竞品"
          onChange={(e) => set({ desc: e.target.value })} />
      </label>
      <label>吉祥物头像</label>
      <div className="avgrid" id="avGrid" role="radiogroup" aria-label="吉祥物家族">
        {bridge.avatars.map((a) => (
          <button key={a.id} type="button" role="radio" aria-checked={f.avatarId === a.id}
            className={"avopt" + (f.avatarId === a.id ? " sel av-anim-idle" : "")} aria-label={a.name}
            onClick={() => set({ avatarId: a.id, customAvatar: null })}>
            <img loading="lazy" decoding="async" src={a.src} alt={a.name} />
            <span>{a.name}</span>
          </button>
        ))}
      </div>
      <div className="jc-avatar-row">
        {f.customAvatar ? (
          <>
            <img className="jc-avatar-preview" src={f.customAvatar}
              alt="当前自定义头像" width={56} height={56} />
            <span className="chip">当前显示自定义头像（优先于吉祥物）</span>
          </>
        ) : null}
        {bridge.onUploadAvatar ? (
          <label className="chip jc-upload-chip">
            上传自定义头像
            <input type="file" accept="image/png,image/jpeg,image/webp"
              aria-label="上传自定义头像" className="jc-file-hidden"
              onChange={(ev) => {
                const file = ev.target.files && ev.target.files[0];
                ev.target.value = "";
                if (!file) return;
                if (!AVATAR_SOURCE_TYPES.includes(file.type)) {
                  setErr("头像只支持 PNG / JPG / WebP 图片"); return;
                }
                if (file.size > AVATAR_SOURCE_MAX_BYTES) {
                  setErr("原图超过 20MB，换一张小一点的"); return;
                }
                setErr("");
                setPendingAvatar(file);
              }} />
          </label>
        ) : null}
        {f.customAvatar && bridge.onDeleteAvatar ? (
          <button type="button" className="chip chip-danger" onClick={() => {
            setErr("");
            bridge.onDeleteAvatar!()
              .then(() => set({ customAvatar: null,
                avatarId: bridge.avatars[0] ? bridge.avatars[0].id : null }))
              .catch((e: any) => setErr(String(e?.message ?? e)));
          }}>删除自定义头像</button>
        ) : null}
        <button type="button" className="avshuffle"
          onClick={() => {
            const a = bridge.avatars[Math.floor(Math.random() * bridge.avatars.length)];
            if (a) set({ avatarId: a.id, customAvatar: null });
          }}>随机一款</button>
      </div>
      {pendingAvatar && bridge.onUploadAvatar ? (
        <AvatarEditor
          file={pendingAvatar}
          onCancel={() => setPendingAvatar(null)}
          onConfirm={async (cropped) => {
            const src = await bridge.onUploadAvatar!(cropped);
            set({ customAvatar: src, avatarId: null });
            setPendingAvatar(null);
          }}
        />
      ) : null}
      <details className="adv">
        <summary>高级设置
          <span className="adv-summary" id="advSummary">{advSummary}</span>
        </summary>
        {sub(0, "身份组织", <>
          <p className="field-hint" role="status">
            身份：{advCfgOf(data).identity.collaboration_role === "chief"
              ? "CEO（管理所有空间负责人，向 Hughes 汇报，归属全部空间）"
              : advCfgOf(data).identity.collaboration_role === "lead"
                ? "空间负责人（管理本空间成员，向 CEO 汇报）"
                : "成员（向空间负责人汇报）"}。
            汇报链：成员 → 空间负责人 → CEO → Hughes。
          </p>
          <label>职位
            <input id="fRole" value={f.role} onChange={(e) => set({ role: e.target.value })} />
          </label>
          <label>所属空间
            <FormSelect id="fCompany" value={f.companyId}
              onValueChange={(v) => set({ companyId: v })} searchable aria-label="所属空间">
              <option value="">暂不入职</option>
              {bridge.companies.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              <option value="__new">＋ 新建空间</option>
            </FormSelect>
          </label>
          {f.companyId === "__new" && (
            <input id="fCompanyNew" placeholder="新空间名称" value={f.companyNewName}
              className="jc-field-gap"
              onChange={(e) => set({ companyNewName: e.target.value })} />
          )}
          <details className="adv dept-opt" id="fDeptWrap">
            <summary>部门（可选）
              <span className="dept-opt-val" id="fDeptSummary">{f.dept.trim() || "直接在空间"}</span>
            </summary>
            <label>所属部门（自己填写，填新名即创建新部门）
              <input id="fDept" list="deptList" value={f.dept}
                placeholder="例如：增长 / 财务 / 你新建的部门"
                onChange={(e) => set({ dept: e.target.value })} />
            </label>
            <datalist id="deptList">
              {bridge.deptOptions.map((x) => <option key={x} value={x} />)}
            </datalist>
          </details>
          <label>汇报对象
            <FormSelect id="fBoss" value={f.parentAgentId}
              onValueChange={(v) => set({ parentAgentId: v })} searchable aria-label="汇报对象">
              <option value="">直接向 Hughes 汇报</option>
              {bridge.bosses.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
            </FormSelect>
          </label>
          <label>生日</label>
          <div className="field-hint">{data.birthday || "未设置"}（创建日，不可修改）</div>
          <label>性格</label>
          <div className="field-hint" id="fPersonalityAuto">
            {data.personality.length ? data.personality.join("、") : "接通模型后由它自己讲述"}
          </div>
        </>)}
        {sub(1, "模型与记忆", <>
          <label>主模型{modelSelect("fModel", f.model, setMainModel)}</label>
          <label>备用模型{modelSelect("fBackup", f.backupModel,
            (v) => { set({ backupModel: v }); setModelNote(""); }, f.model)}</label>
          {modelNote && <div className="mh-note" role="status">{modelNote}</div>}
          <div className="mh-note" id="modelSourceNote">
            {bridge.hasApiModels
              ? "主模型和备用模型同源，每个都标注来源（订阅 / API Key·供应商）。订阅授权后自动拉取该账号真实可用模型。"
              : <>还没有已连接的模型，现在只能继承全局默认。
                  <button type="button" className="chip"
                    onClick={() => bridge.onShowModels()}>去连接模型</button>
                  {" "}连接后这里会出现真实模型名。</>}
          </div>
          <label>记忆范围
            <FormSelect id="fMemoryScope" value={f.memoryScope}
              onValueChange={(v) => set({ memoryScope: v,
                memDept: v !== "private", memSpace: v === "global",
                memCompany: false })} aria-label="记忆范围">
              <option value="private">私有：只属于它自己</option>
              <option value="department">部门：与同部门共享</option>
              <option value="global">全局：全团队共享</option>
            </FormSelect>
          </label>
          <label>记忆开关（逐项）</label>
          <div className="skill-chips" id="fMemorySwitches">
            {([["memDept", "部门共享"], ["memSpace", "空间知识"],
              ["memCompany", "公司知识"]] as [keyof EditState, string][])
              .map(([k, label]) => (
                <button key={k} type="button"
                  aria-pressed={f[k] ? "true" : "false"}
                  onClick={() => set({ [k]: !f[k] } as Partial<EditState>)}>{label}</button>
              ))}
          </div>
          <div className="mh-note">私有记忆恒开。部门共享须先归属部门，空间/公司知识须先归属空间，后端会校验，不会静默降级。</div>
          <label>供应商标识（可选）
            <input id="fProviderId" value={f.providerId} placeholder="可空，创建后不可改" readOnly />
          </label>
          <div className="mh-note">供应商标识 与员工名称、模型无关，是独立的不可变标识；留空表示不指定（继承全局默认供应商）。员工详情里只读显示，创建后不可在此修改。</div>
        </>)}
        {sub(2, "技能与应用", <>
          <label>技能</label>
          <div className="field-hint jc-field-strong">全部技能默认可用。</div>
          <details className="adv jc-field-gap">
            <summary>关闭个别技能（可选）</summary>
            <div className="skill-chips">
              {bridge.allSkills.map((sk) => (
                <button key={sk} type="button"
                  aria-pressed={f.disabledSkills.includes(sk) ? "false" : "true"}
                  onClick={() => set({ disabledSkills: toggleIn(f.disabledSkills, sk) })}>{sk}</button>
              ))}
            </div>
          </details>
          <label>连接应用</label>
          <div className="field-hint jc-field-strong">全部连接应用默认可用（还须应用已连接）。</div>
          <details className="adv jc-field-gap">
            <summary>关闭个别连接应用（可选）</summary>
            <div className="skill-chips">
              {(bridge.allApps || []).length
                ? (bridge.allApps || []).map((a) => (
                  <button key={a.id} type="button"
                    aria-pressed={f.disabledApps.includes(a.id) ? "false" : "true"}
                    onClick={() => set({ disabledApps: toggleIn(f.disabledApps, a.id) })}>{a.name}</button>
                ))
                : <span className="field-hint">应用目录未提供，已关闭名单保留不丢。</span>}
            </div>
          </details>
          <label>插件
            <FormSelect id="fPlugins" aria-label="插件"
              value={f.plugins ? "on" : "off"}
              onValueChange={(v) => set({ plugins: v === "on" })}>
              <option value="on">开启</option>
              <option value="off">关闭</option>
            </FormSelect>
          </label>
          <label>外部工具接口（MCP）
            <FormSelect id="fMcp" aria-label="外部工具接口"
              value={f.mcp ? "on" : "off"}
              onValueChange={(v) => set({ mcp: v === "on" })}>
              <option value="on">开启</option>
              <option value="off">关闭</option>
            </FormSelect>
          </label>
          <label>工具类别</label>
          <div className="skill-chips" id="fToolCategories">
            {([["browser", "浏览器"], ["computer", "电脑"],
              ["terminal", "终端"], ["files", "文件"],
              ["mcp", "扩展"], ["plugins", "插件"]] as [string, string][])
              .map(([k, label]) => (
                <button key={k} type="button"
                  aria-pressed={f.toolCategories[k] !== false ? "true" : "false"}
                  onClick={() => set({ toolCategories: {
                    ...f.toolCategories,
                    [k]: f.toolCategories[k] === false } })}>{label}</button>
              ))}
          </div>
        </>)}
        {sub(3, "安全与审批", <>
          <label>权限（它能做什么）
            <FormSelect id="fPermProfile" value={f.permProfile}
              onValueChange={(v) => set({ permProfile: v })} aria-label="权限档位">
              {Object.values(PERM_LABELS)
                .map((p) => <option key={p} value={p}>{p}</option>)}
            </FormSelect>
          </label>
          <label>审批（做之前要不要等你批准）
            <FormSelect id="fApproval" value={f.approval}
              onValueChange={(v) => set({ approval: v })} aria-label="审批档位">
              {bridge.approvalOptions.map((p) => <option key={p} value={p}>{p}</option>)}
            </FormSelect>
          </label>
          <div className="mh-note" id="approvalHint">{approvalHint(f.approval, bridge.live)}</div>
        </>)}
        {sub(4, "协作与通知", <>
          <label>协作名单</label>
          <div className="skill-chips" id="fCollab">
            {bridge.peers.filter((x) => x.id !== data.id).length
              ? bridge.peers.filter((x) => x.id !== data.id).map((x) => (
                <button key={x.id} type="button"
                  aria-pressed={f.collaborators.includes(x.id) ? "true" : "false"}
                  onClick={() => set({ collaborators: toggleIn(f.collaborators, x.id) })}>{x.name}</button>
              ))
              : <span className="field-hint">还没有其他员工，创建同事后可在这里勾选。</span>}
          </div>
          <label>协作范围（只同空间，禁跨空间）
            <FormSelect id="fCollabScope" value={f.collabScope}
              onValueChange={(v) => set({ collabScope: v })} aria-label="协作范围">
              <option value="same_space">{COPY.sameSpaceCollab}</option>
              <option value="selected">只与指定员工协作</option>
              <option value="none">不协作</option>
            </FormSelect>
          </label>
          <label>通知方式</label>
          <div className="skill-chips" id="fNotify">
            {([["completed", "任务完成"], ["blocked", "受阻等待"],
              ["awaiting_approval", "等待审批"], ["budget_alert", "预算提醒"]] as [string, string][])
              .map(([k, label]) => (
                <button key={k} type="button"
                  aria-pressed={f.notifyEvents.includes(k) ? "true" : "false"}
                  onClick={() => set({ notifyEvents: toggleIn(f.notifyEvents, k) })}>{label}</button>
              ))}
          </div>
        </>)}
        {sub(5, "预算与限制", <>
          <label>月 Token 软上限（只提醒不中断，留空不设）
            <input id="fMonthlyToken" type="number" min="0" value={f.monthlyToken}
              placeholder="例如 1000000"
              onChange={(e) => set({ monthlyToken: e.target.value })} />
          </label>
          <div className="mh-note">配置生效：保存即落库，新消息/新任务起生效；运行中任务不热更新，按启动时配置跑完。</div>
          <label>预算提醒（每月，只提醒不暂停）
            <FormSelect id="fBudgetAlert" value={f.budgetAlert}
              onValueChange={(v) => set({ budgetAlert: v })} aria-label="预算提醒">
              <option value="">跟随用量区全局阈值</option>
              <option value="0">不提醒</option>
              <option value="5">$5</option>
              <option value="10">$10</option>
              <option value="20">$20</option>
              <option value="50">$50</option>
              <option value="100">$100</option>
            </FormSelect>
          </label>
          <label>提醒比例（达到软上限的百分之几时提醒）
            <input id="fWarnRatio" type="number" min="1" max="100"
              value={f.warnRatio} placeholder="例如 80"
              onChange={(e) => set({ warnRatio: e.target.value })} />
          </label>
          <label>模型资源说明（可选）
            <input id="fModelNote" value={f.modelNote}
              placeholder="例如：优先用已连接的订阅额度"
              onChange={(e) => set({ modelNote: e.target.value })} />
          </label>
        </>)}
      </details>
      <div className="safenote">付款 / 购买 / 合同 / API Key 始终需你确认。</div>
      <div className="danger-zone">
        <div className="dz-title">危险操作</div>
        <div className="dz-note">{COPY.archiveNote}</div>
        <div className="dz-btns">
          <button type="button" onClick={() => bridge.onArchive()}>归档员工</button>
          <button type="button" onClick={() => bridge.onDelete()}>删除员工</button>
        </div>
      </div>
      {err && <p className="err" role="alert">{err}</p>}
      <div className="modal-foot">
        <button type="button" className="btn-g" onClick={onCancel}>取消</button>
        <button type="button" className="btn-p" disabled={busy}
          onClick={() => void save()}>
          {busy ? "保存中…" : "保存修改"}
        </button>
      </div>
    </div>
  );
}

export function ProfileIsland({ bridge, initialMode }: {
  bridge: ProfileBridge; initialMode: "view" | "edit";
}) {
  const [data, setData] = useState<ProfileData>(bridge.data);
  const [mode, setMode] = useState<"view" | "edit">(initialMode);
  if (mode === "edit")
    return <ProfileEdit bridge={bridge} data={data}
      onSaved={(d) => { setData(d); setMode("view"); }}
      onCancel={() => setMode("view")} />;
  return <ProfileView bridge={bridge} data={data} onEdit={() => setMode("edit")} />;
}

export function mountProfileIsland(
  el: HTMLElement, bridge: ProfileBridge, initialMode: "view" | "edit",
) {
  const root = createRoot(el);
  root.render(<ProfileIsland bridge={bridge} initialMode={initialMode} />);
  return () => root.unmount();
}
