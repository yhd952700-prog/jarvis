// 旧控制台归属选择（p1）：company/space 真值只来自 GET /v1/companies
// （一公司一 Space，与 ui2-workbench adapter listCompanies 同源）。
// 本模块只组装 id 标签 payload，永不含任何凭据值。
//
// 选择值三态（与后端省略语义对齐，见 connection_center
// _ownership_from_kwargs / vault VaultEntryUpdate）：
//   PRESERVE_SELECTION —— 省略 space_id/company_id（undefined 不序列化）：
//     connect 重连保留既有归属、新建落 global_legacy；vault 编辑保持原归属。
//   "" —— 显式全局旧条目 global_legacy（未隔离）：新建落全局、
//     重连/编辑即显式解绑。UI 必须明示，绝不静默。
//   <space_id> —— 绑定该空间，company_id 取该空间所属公司的真值配对。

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
): OwnershipFields {
  if (selection === PRESERVE_SELECTION) {
    return { space_id: undefined, company_id: undefined };
  }
  if (!selection) return { space_id: "", company_id: "" };
  const found = companies.find((c) => c.space_id === selection);
  // 选项只来自真值列表；找不到（如条目当前空间已不在列表）时只带
  // space_id 真值、company_id 省略，后端做存在性与配对校验，
  // 前端绝不编造 company 配对。
  return { space_id: selection, company_id: found?.company_id };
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
