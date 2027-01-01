// Create-Bot island. Form flow adapted from Rakazo create-bot-dialog and
// OpenMausBot NewBotDialog (Apache-2.0); JARVIS form: name / one-line
// duty / mascot family + 高级设置折叠六组（身份组织/模型与记忆/
// 技能与插件/安全与审批/协作/用量提醒，默认折叠；组名只说实有内容）。
// 第一位默认 CEO（名字职责可改、非预置）；身份三选一；创建时下拉
// 选已有空间与模型（或继承全局默认）。Live path goes through the
// backend creation-drafts contract via bridge; Hughes 确认才真创建。
// Styling lives in the single ui2 stylesheet (modal/avgrid/avopt/modal-foot
// classes shared with the edit form) — no component-local style block.
import React, { useRef, useState } from "react";
import { useFocusTrap } from "./a11y";
import { createRoot } from "react-dom/client";
import { FormField, FormSelect } from "./form-island";
import { COPY } from "./copy";

export interface CreateAdvanced {
  identity: string; companyId: string; role: string; dept: string;
  model: string; backupModel: string; memoryScope: string;
  permProfile: string; approval: string; budget: string;
  plugins: string; mcp: string; collabMode: string;
}
export interface CreateBridge {
  avatars: { id: string; name: string; src: string }[];
  usedAvatarIds?: string[];
  spaces: { id: string; name: string }[];
  defaultSpaceId: string;
  modelGroups: { label: string; options: string[] }[];
  suggestName(): string;
  initialDuty?: string;
  onConfirm(form: { name: string; desc: string; avatarId: string;
    advanced: CreateAdvanced }): Promise<void>;
  onClose(): void;
}

const GROUPS = ["职位与空间", "模型与记忆", "技能与插件",
  "安全与审批", "协作", "用量提醒"];

const IDENTITY_LABEL: Record<string, string> = {
  chief: "CEO", lead: "空间负责人", member: "成员",
};
const IDENTITY_HINT: Record<string, string> = {
  chief: "管全部空间，向你汇报。",
  lead: "管本空间，向 CEO 汇报。",
  member: "向空间负责人汇报。",
};

function CreateForm({ bridge, first }: { bridge: CreateBridge; first: boolean }) {
  const [name, setName] = useState(first ? "贾维斯" : "");
  const [desc, setDesc] = useState(bridge.initialDuty || (first ? "管全部空间，向你汇报" : ""));
  const [avatarId, setAvatarId] = useState(
    (bridge.avatars.find((a) => !(bridge.usedAvatarIds ?? []).includes(a.id))
      ?? bridge.avatars[0])?.id ?? "");
  const [adv, setAdv] = useState<CreateAdvanced>({
    identity: first ? "chief" : "member",
    companyId: bridge.spaces.some((s) => s.id === bridge.defaultSpaceId)
      ? bridge.defaultSpaceId : "",
    role: first ? "CEO" : "成员", dept: "",
    model: "继承全局默认", backupModel: "继承全局默认",
    memoryScope: "private", permProfile: "inherit_global",
    approval: "ask_risky", budget: "",
    plugins: first ? "on" : "off", mcp: first ? "on" : "off",
    collabMode: !first && bridge.defaultSpaceId ? "same_space" : "selected",
  });
  const [openGroup, setOpenGroup] = useState(-1);
  const pluginsTouched = useRef(false);
  const set = (patch: Partial<CreateAdvanced>) => setAdv({ ...adv, ...patch });
  // Switching identity re-prefills 职位 only while it still holds a
  // default label; a title Hughes typed himself is never overwritten.
  const setIdentity = (v: string) => setAdv({
    ...adv, identity: v,
    role: Object.values(IDENTITY_LABEL).includes(adv.role.trim())
      ? IDENTITY_LABEL[v] : adv.role,
    companyId: v === "chief" ? "" : adv.companyId,
    dept: v === "member" ? adv.dept : "",
    memoryScope: v === "member" ? adv.memoryScope
      : adv.memoryScope === "department" ? "private" : adv.memoryScope,
    plugins: pluginsTouched.current ? adv.plugins
      : v === "member" ? "off" : "on",
    mcp: pluginsTouched.current ? adv.mcp
      : v === "member" ? "off" : "on",
  });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const budgetOk = !adv.budget.trim()
    || (Number.isFinite(Number(adv.budget)) && Number(adv.budget) >= 0);
  const valid = name.trim().length > 0 && desc.trim().length > 0 && budgetOk;
  // Disabled confirm must say why (full-buttons dual-end audit
  // 2026-12-23: name-only left Hughes guessing what was missing).
  const missing = [!name.trim() && "名字", !desc.trim() && "一句话职责",
    !budgetOk && "每月用量提醒只能填不小于 0 的数字（tokens），或留空不设"]
    .filter(Boolean) as string[];
  const boxRef = useRef<HTMLDivElement>(null);
  useFocusTrap(boxRef, { initialFocus: "#fName" });
  async function confirm() {
    if (!valid || busy) return;
    setBusy(true); setErr("");
    try {
      await bridge.onConfirm({ name: name.trim(), desc: desc.trim(), avatarId, advanced: adv });
    } catch (e: any) {
      setErr("创建失败：" + (e?.message ?? e) + "。可修改后重试。");
      setBusy(false);
    }
  }
  // Identity at the top of the dialog: the first Bot is CEO-only,
  // so no selector — one light line says it all. Later creations
  // get two small cards side by side (fix batch A2 item 28,
  // Hughes screenshot 2026-12-26: big capsules looked like a mode
  // switch, selected state weak): title + duty line, selected
  // outline + check, reporting hint follows the selection.
  // Identity logic and defaults are unchanged.
  const identitySeg = first ? (
    <p className="jc-ceo-line" role="status">
      第一位是 CEO，管全部空间，向你汇报。</p>
  ) : (
    <>
      <p className="field-hint">CEO 已有，选空间负责人或成员</p>
      <div className="jc-identity-cards" role="radiogroup" aria-label="身份">
        {([["lead", "空间负责人", "管空间、派活"],
           ["member", "成员", "干活、汇报"]] as const).map(
          ([v, title, duty]) => (
            <button key={v} type="button" role="radio"
              aria-checked={adv.identity === v}
              aria-label={title + "，" + duty}
              className={"jc-identity-card"
                + (adv.identity === v ? " sel" : "")}
              onClick={() => setIdentity(v)}>
              <span className="jc-identity-title">{title}
                {adv.identity === v
                  ? <span className="jc-identity-check"
                      aria-hidden="true">✓</span> : null}
              </span>
              <span className="jc-identity-duty">{duty}</span>
            </button>
          ))}
      </div>
      <p className="field-hint" role="status">{IDENTITY_HINT[adv.identity]}</p>
    </>
  );
  return (
    <div className="jc-create" ref={boxRef} role="dialog"
      aria-modal="true" tabIndex={-1}
      aria-label={first ? "创建第一位员工" : "创建一位 AI 员工"}>
      <button type="button" className="modal-close" aria-label="关闭"
        title="关闭（Esc）" aria-keyshortcuts="Escape"
        onClick={() => bridge.onClose()}>×</button>
      <div className="jc-create-scroll">
      <h3>{first ? "创建第一位员工" : "创建一位 AI 员工"}</h3>
      {identitySeg}
      <FormField label="名字" htmlFor="fName">
        <span className="jc-name-wrap">
          <input id="fName" value={name} placeholder="例如：小秘"
            onChange={(e) => setName(e.target.value)} />
          {!first && (
          <button type="button" className="jc-name-random"
            onClick={() => setName(bridge.suggestName())}>换个名字</button>)}
        </span>
      </FormField>
      <FormField label="一句话职责" htmlFor="fDesc" error={err || undefined}>
        <input id="fDesc" value={desc} placeholder="例如：帮我处理客户询盘和报价"
          aria-invalid={err ? true : undefined}
          aria-describedby={err ? "fDesc-err" : undefined}
          onChange={(e) => setDesc(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.nativeEvent.isComposing) void confirm(); }} />
      </FormField>
      <div className="avgrid" id="avGrid" role="radiogroup" aria-label="吉祥物家族"
        onKeyDown={(e) => {
          if (!["ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp",
                "Home", "End"].includes(e.key)) return;
          e.preventDefault();
          const list = bridge.avatars;
          const cur = Math.max(0, list.findIndex((a) => a.id === avatarId));
          const next = e.key === "Home" ? 0
            : e.key === "End" ? list.length - 1
            : (cur + (e.key === "ArrowRight" || e.key === "ArrowDown"
                ? 1 : -1) + list.length) % list.length;
          setAvatarId(list[next].id);
          (e.currentTarget.querySelectorAll<HTMLButtonElement>(
            "button")[next])?.focus();
        }}>
        {bridge.avatars.map((a) => (
          <button key={a.id} type="button" role="radio" aria-checked={avatarId === a.id}
            tabIndex={avatarId === a.id ? 0 : -1}
            className={"avopt" + (avatarId === a.id ? " sel av-anim-listening" : "")} title={a.name}
            aria-label={a.name}
            onClick={() => setAvatarId(a.id)}>
            <img loading="lazy" decoding="async" src={a.src} alt={a.name} />
            <span>{a.name}</span>
          </button>
        ))}
      </div>

      <details className="adv">
        <summary>高级设置（默认：{adv.model}模型 · {adv.memoryScope === "private" ? "私有记忆" : adv.memoryScope === "department" ? "部门共享记忆" : "全局共享记忆"} · {adv.approval === "ask_risky" ? "重要动作先批准" : "全部运行"}）</summary>
        {GROUPS.map((g, i) => (
          <details key={g} className="adv-group" open={openGroup === i}
            onToggle={(e) => {
              const open = (e.target as HTMLDetailsElement).open;
              if (open) setOpenGroup(i);
              else if (openGroup === i) setOpenGroup(-1);
            }}>
            <summary>{g}</summary>
            {i === 0 && (<>
              <p className="field-hint" role="status">
                {adv.identity === "chief"
                  ? "汇报链：CEO → Hughes。"
                  : adv.identity === "lead"
                    ? "汇报链：空间负责人 → CEO → Hughes。"
                    : "汇报链：成员 → 空间负责人 → CEO → Hughes。"}
              </p>
              {adv.identity === "chief" ? (
                <p className="field-hint">归属空间：全部空间（CEO 不选单个空间）。</p>
              ) : (<>
                <FormField label="归属空间" htmlFor="fSpace">
                  <FormSelect id="fSpace" aria-label="归属空间" value={adv.companyId}
                    onValueChange={(v) => set({ companyId: v })}>
                    <option value="">暂不归属空间</option>
                    {bridge.spaces.map((s) => (
                      <option key={s.id} value={s.id}>{s.name}</option>
                    ))}
                  </FormSelect>
                </FormField>
                {bridge.spaces.length === 0
                  ? <p className="field-hint">还没有已建空间，可先暂不归属，建好空间后再移入。</p>
                  : null}
              </>)}
              {adv.identity !== "chief" && (
              <FormField label="职位" htmlFor="fRole">
                <input id="fRole" value={adv.role}
                  placeholder="可改成具体职位"
                  onChange={(e) => set({ role: e.target.value })} />
              </FormField>)}
              {adv.identity === "member" && (
              <FormField label="部门（可选）" htmlFor="fDept">
                <input id="fDept" value={adv.dept} placeholder="可选部门，例如：销售部"
                  onChange={(e) => set({ dept: e.target.value })} />
              </FormField>)}
              <p className="field-hint">汇报对象按汇报链自动落位，创建后可在员工资料里改选。生日就是创建日，创建后不可改。性格连上真模型后由它自己讲述。</p>
            </>)}
            {i === 1 && (<>
              <FormField label="模型" htmlFor="fModel">
                <FormSelect id="fModel" aria-label="模型" value={adv.model}
                  onValueChange={(v) => set({ model: v })}>
                  {bridge.modelGroups.map((gr) => gr.label
                    ? <optgroup key={gr.label} label={gr.label}>
                        {gr.options.map((o) => <option key={o} value={o}>{o}</option>)}
                      </optgroup>
                    : gr.options.map((o) => <option key={o} value={o}>{o}</option>))}
                </FormSelect>
              </FormField>
              <FormField label="备用模型（主模型不可用时顶上）" htmlFor="fBackupModel">
                <FormSelect id="fBackupModel" aria-label="备用模型" value={adv.backupModel}
                  onValueChange={(v) => set({ backupModel: v })}>
                  {bridge.modelGroups.map((gr) => gr.label
                    ? <optgroup key={gr.label} label={gr.label}>
                        {gr.options.map((o) => <option key={o} value={o}>{o}</option>)}
                      </optgroup>
                    : gr.options.map((o) => <option key={o} value={o}>{o}</option>))}
                </FormSelect>
              </FormField>
              {bridge.modelGroups.reduce((n, g) => n + g.options.length, 0) <= 1 && (
              <p className="field-hint">还没有已连接的模型，先继承全局默认；去连接模型页连上后，这里会出现真实模型。</p>)}
              <FormField label="记忆范围" htmlFor="fMemoryScope">
                <FormSelect id="fMemoryScope" aria-label="记忆范围" value={adv.memoryScope}
                  onValueChange={(v) => set({ memoryScope: v })}>
                  <option value="private">私有</option>
                  {adv.identity === "member" && <option value="department">部门共享</option>}
                  <option value="global">全局共享</option>
                </FormSelect>
              </FormField>
              <p className="field-hint">空间与公司知识共享创建后在员工资料的记忆范围里开。</p>
            </>)}
            {i === 2 && (<>
              <p className="field-hint">全部技能与工具默认可用，创建后在技能页、工具页按员工关闭；工具类别（浏览器/电脑/终端/文件等）与关闭的技能、连接应用名单也在员工资料里逐项设。{adv.identity === "member" ? "成员的插件与外部工具接口默认先关闭，需要时再开。" : ""}</p>
              <FormField label="插件" htmlFor="fPlugins">
                <FormSelect id="fPlugins" aria-label="插件"
                  value={adv.plugins}
                  onValueChange={(v) => { pluginsTouched.current = true; set({ plugins: v }); }}>
                  <option value="on">默认开启</option>
                  <option value="off">创建时先关闭</option>
                </FormSelect>
              </FormField>
              <FormField label="外部工具接口（MCP）" htmlFor="fMcp">
                <FormSelect id="fMcp" aria-label="外部工具接口"
                  value={adv.mcp}
                  onValueChange={(v) => { pluginsTouched.current = true; set({ mcp: v }); }}>
                  <option value="on">默认开启</option>
                  <option value="off">创建时先关闭</option>
                </FormSelect>
              </FormField>
            </>)}
            {i === 3 && (<>
              <FormField label="权限档位（它能做什么）" htmlFor="fPermProfile">
                <FormSelect id="fPermProfile" aria-label="权限档位" value={adv.permProfile}
                  onValueChange={(v) => set({ permProfile: v })}>
                  <option value="inherit_global">继承全局默认</option>
                  <option value="readonly">只读与拟稿</option>
                  <option value="custom">自定义（创建后在员工资料细调）</option>
                  <option value="all_open">全部开放（付款/合同等保留边界仍问你）</option>
                </FormSelect>
              </FormField>
              <FormField label="审批（做之前要不要等你批准）" htmlFor="fApproval">
                <FormSelect id="fApproval" aria-label="审批" value={adv.approval}
                  onValueChange={(v) => set({ approval: v })}>
                  <option value="ask_all">{COPY.approvalAskAll}</option>
                  <option value="ask_risky">{COPY.approvalAskRisky}</option>
                  <option value="auto_all">全部运行（购买始终问）</option>
                </FormSelect>
              </FormField>
            </>)}
            {i === 4 && (<>
              <FormField label="协作范围" htmlFor="fCollabMode">
                <FormSelect id="fCollabMode" aria-label="协作范围"
                  value={adv.collabMode}
                  onValueChange={(v) => set({ collabMode: v })}>
                  <option value="selected">按名单协作（创建后勾选具体对象）</option>
                  {adv.identity !== "chief" && (
                  <option value="same_space">{COPY.sameSpaceCollab}{adv.companyId ? "" : "（选了空间后生效）"}</option>)}
                  <option value="none">先不协作</option>
                </FormSelect>
              </FormField>
              <p className="field-hint">协作名单创建后在员工资料里勾选具体对象；通知（任务完成/受阻/等待审批/预算提醒）也在员工资料里逐项开关，默认全开。CEO 和空间负责人可提创建草稿，你确认后才真创建。</p>
            </>)}
            {i === 5 && (<>
              <p className="field-hint">这里只是每月提醒，不中断运行；美元软上限与提醒比例创建后在员工资料里设。花费上限在设置里统一管（默认每位员工每天 5 美元、每任务 1 美元，超限自动停）。</p>
              <FormField label="每月用量提醒（tokens，只提醒不中断，留空不设）" htmlFor="fBudget">
                <input id="fBudget" inputMode="numeric" value={adv.budget}
                  placeholder="例如 1000000 tokens"
                  onChange={(e) => set({ budget: e.target.value })} />
              </FormField>
            </>)}
          </details>
        ))}
      </details>
      {!valid && (
        <p className="field-hint jc-create-hint" id="jcCreateHint" role="status">
          {budgetOk ? "还差" + missing.join("和") + "，填好就能确认创建。" : missing.join("；") + "。"}</p>
      )}
      </div>
      <div className="modal-foot">
        <button type="button" className="btn-g" onClick={() => bridge.onClose()}>取消</button>
        <button type="button" className={"btn-p" + (busy ? " busy" : "")}
          disabled={!valid || busy}
          aria-describedby={!valid ? "jcCreateHint" : undefined}
          onClick={() => void confirm()}>
          {busy ? "创建中…" : "确认创建"}
        </button>
      </div>
    </div>
  );
}

export function mountCreateIsland(el: HTMLElement, bridge: CreateBridge, first: boolean) {
  const root = createRoot(el);
  root.render(<CreateForm bridge={bridge} first={first} />);
  return () => root.unmount();
}
