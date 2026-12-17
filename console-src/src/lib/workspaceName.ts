// 底栏/侧栏的贾维斯入口不再写死名字，跟着可改名配置走；出厂默认仍是贾维斯。
// （2026-11-12 G 组口径；配置键 jarvis.workspace.name_zh，留给设置页改名用。）
function readWorkspaceNameZh(): string {
  try {
    if (typeof window === 'undefined') return '贾维斯';
    return window.localStorage.getItem('jarvis.workspace.name_zh') || '贾维斯';
  } catch {
    return '贾维斯';
  }
}
export const workspaceName = {name_zh: readWorkspaceNameZh()};
