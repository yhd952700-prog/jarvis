// 旧控制台归属选择（p1 空间 + q 批员工/scopes）：company/space 真值
// 只来自 GET /v1/companies，员工真值只来自 GET /v1/workbench/bots
// （不可变 id，按所属 Space 过滤，重名带短码，绝不按名猜），
// scopes 枚举只来自后端条目 default_scopes（PROVIDERS 真源）。
// JARVIS 本体（总负责人、归属全部空间、非 Bot 行）真值只来自同一
// 响应加法字段 jarvis_agent（后端 JARVIS_ID）；后端未给出时前端
// 绝不硬编码本体 id，预建贾维斯 Bot 行（prebuilt、无 Space）不是
// 本体、永不入选（后端守卫只认本体 id，预建行 id 绑归属必 404）。
// 本模块只组装 id/范围标签 payload，永不含任何凭据值。
//
// 选择值三态（与后端省略语义对齐，见 connection_center
// _ownership_from_kwargs / vault VaultEntryUpdate）：
//   PRESERVE_SELECTION —— space/company/agent 三键全省略（undefined
//     不序列化）：connect 重连保留既有归属、新建落 global_legacy；
//     vault 编辑保持原归属。
//   "" —— 显式全局旧条目 global_legacy（未隔离）：三键显式 "" 清空，
//     新建落全局、重连/编辑即显式解绑。UI 必须明示，绝不静默。
//   <space_id> —— 绑定该空间，company_id 取该空间所属公司的真值
//     配对；agent_id 为所选员工真值，未选员工显式 ""（不绑员工，
//     后端 normalize 拒绝无 space 的 agent，故全局/保持态无员工可选）。

export const PRESERVE_SELECTION = "__preserve__";

export interface CompanySpace {
  company_id: string;
  space_id: string;
  name: string;
}

export interface OwnershipView {
  scope?: string;
  space_id?: string | null;
  company_id?: string | null;
  agent_id?: string | null;
  isolated?: boolean;
}

export interface OwnershipFields {
  space_id: string | undefined;
  company_id: string | undefined;
  agent_id: string | undefined;
}

export function parseCompanies(payload: unknown): CompanySpace[] {
  const list = (payload as { companies?: unknown })?.companies;
  if (!Array.isArray(list)) return [];
  const out: CompanySpace[] = [];
  for (const item of list) {
    const c = item as Partial<CompanySpace>;
    if (c && typeof c.company_id === "string" && c.company_id
        && typeof c.space_id === "string" && c.space_id) {
      out.push({
        company_id: c.company_id,
        space_id: c.space_id,
        name: typeof c.name === "string" ? c.name : "",
      });
    }
  }
  return out;
}

export function ownershipFields(
  companies: CompanySpace[],
  selection: string,
  agentSelection = "",
): OwnershipFields {
  if (selection === PRESERVE_SELECTION) {
    return { space_id: undefined, company_id: undefined, agent_id: undefined };
  }
  if (!selection) return { space_id: "", company_id: "", agent_id: "" };
  const found = companies.find((c) => c.space_id === selection);
  // 选项只来自真值列表；找不到（如条目当前空间已不在列表）时只带
  // space_id 真值、company_id 省略，后端做存在性与配对校验，
  // 前端绝不编造 company 配对。agent 未选显式 "" 清空员工绑定，
  // 不靠省略含糊（后端全量替换归属，省略与 "" 同义但 wire 明示）。
  return {
    space_id: selection,
    company_id: found?.company_id,
    agent_id: agentSelection || "",
  };
}

export function ownershipLabel(
  ownership: OwnershipView | undefined | null,
  companies: CompanySpace[],
): string {
  const spaceId = ownership?.space_id || "";
  if (!spaceId) return "全局旧条目 · 未隔离（global_legacy）";
  const found = companies.find((c) => c.space_id === spaceId);
  return found && found.name
    ? `空间「${found.name}」`
    : `空间 ${spaceId}`;
}

export function selectionOf(
  ownership: OwnershipView | undefined | null,
): string {
  return ownership?.space_id || "";
}

export function agentSelectionOf(
  ownership: OwnershipView | undefined | null,
): string {
  return ownership?.agent_id || "";
}

// ---- 员工（agent_id）选择：真源 GET /v1/workbench/bots ----

export interface AgentOption {
  agent_id: string;
  name: string;
  space_id: string;
  archived: boolean;
  prebuilt: boolean;
  // JARVIS 本体：归属全部空间，任意所选空间均可选（条目仍只属
  // 写入的那个 Space，读面隔离不变，不开后门）。
  allSpaces?: boolean;
}

export function parseAgents(payload: unknown): AgentOption[] {
  const list = (payload as { bots?: unknown })?.bots;
  if (!Array.isArray(list)) return [];
  const out: AgentOption[] = [];
  for (const item of list) {
    const b = item as {
      id?: unknown; name?: unknown; space_id?: unknown;
      archived?: unknown; prebuilt?: unknown;
    };
    if (b && typeof b.id === "string" && b.id) {
      out.push({
        agent_id: b.id,
        name: typeof b.name === "string" ? b.name : "",
        space_id: typeof b.space_id === "string" ? b.space_id : "",
        archived: b.archived === true,
        prebuilt: b.prebuilt === true,
      });
    }
  }
  // JARVIS 本体加法字段：只认后端给出的真值 id + all_spaces 标记；
  // 缺失/畸形即不出现（绝不前端发明本体）。与已有行同 id 不重复。
  const jarvis = (payload as { jarvis_agent?: unknown })?.jarvis_agent as
    { id?: unknown; name?: unknown; all_spaces?: unknown } | undefined;
  if (jarvis && typeof jarvis.id === "string" && jarvis.id
      && jarvis.all_spaces === true
      && !out.some((a) => a.agent_id === jarvis.id)) {
    out.push({
      agent_id: jarvis.id,
      name: typeof jarvis.name === "string" && jarvis.name
        ? jarvis.name : jarvis.id,
      space_id: "",
      archived: false,
      prebuilt: false,
      allSpaces: true,
    });
  }
  return out;
}

export function agentShortCode(agentId: string): string {
  return agentId.slice(-6);
}

// 所选空间内可选员工：JARVIS 本体（全部空间）恒在首位，其余只列
// space_id 真值一致、未归档、非预建的员工（跨 Space 绑定后端中性
// 404，前端不给假选项）。重名员工标签带 id 短码区分，value 恒为
// 不可变 agent_id，绝不按名猜。保持/全局态无可选（后端拒绝无
// space 的 agent 假绑定，本体亦不例外）。
export function agentOptionsForSpace(
  agents: AgentOption[],
  spaceSelection: string,
): { agent_id: string; label: string }[] {
  if (!spaceSelection || spaceSelection === PRESERVE_SELECTION) return [];
  const jarvis = agents.filter((a) => a.allSpaces && !a.archived);
  const inSpace = agents.filter(
    (a) => !a.allSpaces && a.space_id === spaceSelection
      && !a.archived && !a.prebuilt,
  );
  const nameCount = new Map<string, number>();
  for (const a of inSpace) {
    const key = a.name || a.agent_id;
    nameCount.set(key, (nameCount.get(key) || 0) + 1);
  }
  return [
    ...jarvis.map((a) => ({
      agent_id: a.agent_id,
      label: `${a.name || a.agent_id}（总负责人 · 全部空间）`,
    })),
    ...inSpace.map((a) => {
      const base = a.name || a.agent_id;
      const dup = (nameCount.get(base) || 0) > 1;
      return {
        agent_id: a.agent_id,
        label: dup ? `${base}（#${agentShortCode(a.agent_id)}）` : base,
      };
    }),
  ];
}

// 当前绑定员工不在可选列表（已归档/已移出该空间/已删除等）时的
// 诚实选项：保留真值可选回，绝不静默清空；提交时后端做
// 存在性校验，不存在即报错明示。
export function staleAgentOption(
  agents: AgentOption[],
  spaceSelection: string,
  currentAgentId: string,
): { agent_id: string; label: string } | null {
  if (!currentAgentId) return null;
  const options = agentOptionsForSpace(agents, spaceSelection);
  if (options.some((o) => o.agent_id === currentAgentId)) return null;
  const known = agents.find((a) => a.agent_id === currentAgentId);
  const why = !known
    ? "不在员工列表"
    : known.archived
      ? "已归档"
      : known.space_id !== spaceSelection
        ? "不在所选空间"
        : "不可选";
  const name = known?.name ? `${known.name} ` : "";
  return {
    agent_id: currentAgentId,
    label: `当前绑定：${name}#${agentShortCode(currentAgentId)}（${why}）`,
  };
}

export function agentLabel(
  ownership: OwnershipView | undefined | null,
  agents: AgentOption[],
): string {
  const agentId = ownership?.agent_id || "";
  if (!agentId) return "未绑员工";
  const found = agents.find((a) => a.agent_id === agentId);
  if (!found) return `员工 #${agentShortCode(agentId)}（不在员工列表）`;
  if (found.allSpaces) {
    return `${found.name || found.agent_id}（总负责人 · 全部空间）`;
  }
  const sameName = agents.filter(
    (a) => (a.name || a.agent_id) === (found.name || found.agent_id),
  ).length;
  const base = found.name || found.agent_id;
  return sameName > 1
    ? `员工「${base}（#${agentShortCode(agentId)}）」`
    : `员工「${base}」`;
}

// ---- scopes 选择：枚举真源后端条目 default_scopes ----

export function parseDefaultScopes(entry: unknown): string[] {
  const list = (entry as { default_scopes?: unknown })?.default_scopes;
  if (!Array.isArray(list)) return [];
  return list.filter(
    (s): s is string => typeof s === "string" && s.length > 0,
  );
}

// 三态：selected=null（未改）或全选 -> 省略（后端默认范围）；
// 子集 -> 显式真值（按后端枚举顺序）；全不选 -> error 拦截
// （后端空 scopes 回落默认，绝不假装零授权）。枚举外的值丢弃，
// 不发明范围。
export function scopesPayload(
  defaultScopes: string[],
  selected: string[] | null,
): { scopes: string[] | undefined; error?: string } {
  if (selected === null) return { scopes: undefined };
  const picked = defaultScopes.filter((s) => selected.includes(s));
  if (picked.length === 0) {
    return {
      scopes: undefined,
      error: "授权范围不能全不选：后端空范围会回落默认范围，"
        + "请至少选一项，或全选使用后端默认。",
    };
  }
  if (picked.length === defaultScopes.length) return { scopes: undefined };
  return { scopes: picked };
}
