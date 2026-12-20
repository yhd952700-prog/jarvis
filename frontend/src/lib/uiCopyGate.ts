/**
 * 用户可见文案禁词表（与后端登录页文案门禁共用同一份名单）。
 *
 * 唯一权威（fe28 console 退役步6 前置）：本文件位于 ui2 构建层
 * frontend/，tests/gateway/test_login_page_copy.py 必查本文件
 * （fail-closed），后端文案与本表口径一致才不会漂移。旧面同名
 * 文件降为 present-only 镜像：在位时其词表必须与本文件逐项相等
 * （漂移照报），整面缺席跳过，删除批随旧树移除镜像，不再是
 * 第二权威（旧面路径见退役登记，frontend 零引用守卫不回潮）。
 * 来源：已删除的 os 世代源码树 apps/console/console/src/lib/uiCopyGate.test.ts
 * （FULLMARKS P2 consoleos 线删除）；该文件的 vitest 测试体随 os 树删除，
 * 只把 BANNED_UI_PATTERNS 常量原样搬迁，词表内容未改。
 * 本文件是纯数据模块，无 vitest 导入，可进 tsc 构建。
 */

export const BANNED_UI_PATTERNS: Array<{ pattern: RegExp; why: string }> = [
  { pattern: /provider\s*=/, why: '键值形式的内部配置' },
  { pattern: /service\./i, why: '内部服务标识' },
  { pattern: /\bkernel\b/i, why: '内核英文名' },
  { pattern: /阻断性发现/, why: '安全扫描术语' },
  { pattern: /脱敏/, why: '数据处理术语' },
  { pattern: /未采样/, why: '数据处理术语' },
  { pattern: /\bsandbox\b/i, why: '运行环境标识' },
  { pattern: /\bsuccess\b/i, why: '机器状态值（应翻译成"成功"）' },
  { pattern: /\bprovider\b/i, why: '工程术语 provider（应写"服务商/模型服务"）' },
  { pattern: /\bprincipal\b/i, why: '工程字段 principal（应写"账号"）' },
  { pattern: /module_path/i, why: '插件内部字段' },
  { pattern: /state_change/i, why: '内部事件类型' },
  { pattern: /组织与任务/, why: '阶段名里的"组织"会被读成层级归属' },
  { pattern: /embedding/i, why: '向量模型的英文术语' },
  { pattern: /人类主权|admin 角色/, why: '内部角色术语' },
  { pattern: /ACCOUNT_/, why: '内部错误码' },
  { pattern: /CREDENTIAL_/, why: '内部错误码' },
  // ── 允许用户必须知道的文件名，禁止真实机密与绝对路径 ─────────────────
  // `model_config.key` / `model_registry.sqlite3` / `data-dir.txt` 这类
  // 「用户备份时必须一起带走」的文件名是**有意上屏**的，不是内部字段泄露。
  // 仍然禁止：真实密钥值、JWT 密钥、含用户名的绝对磁盘路径。
  { pattern: /[A-Za-z]:\\(?:Users|Documents and Settings)\\[^\\\s]+/i, why: '含用户名的绝对磁盘路径' },
  { pattern: /\/(?:home|Users)\/[^/\s]+/, why: '含用户名的绝对磁盘路径' },
  { pattern: /\bsk-[A-Za-z0-9_-]{16,}/, why: '真实密钥值' },
  { pattern: /\bAIza[0-9A-Za-z_-]{20,}/, why: '真实密钥值' },
  { pattern: /\bJWT_SECRET\b|\bSECRET_KEY\b/, why: 'JWT 密钥' },
  // ── 交付面审计追加：策略代号 / 脚本路径 / 层级词 / 机器串 ────────────
  { pattern: /fail-closed|fail-open/i, why: '策略实现术语' },
  { pattern: /\bPolicy\s*[A-Z]?-?\d+/i, why: '策略代号' },
  { pattern: /\bOD-\d+\b/, why: '内部决策编号' },
  { pattern: /[A-Za-z0-9_-]+\.py\b/, why: '脚本文件名' },
  { pattern: /\bscripts[\\/]/, why: '脚本路径' },
  { pattern: /主体/, why: '层级词（应写"账号"）' },
  { pattern: /主权/, why: '层级词（应写"人工确认"）' },
  { pattern: /内核/, why: '实现层术语（应写"系统/服务"）' },
  { pattern: /后端/, why: '工程术语（应写"本地服务"）' },
  { pattern: /\bSELECT\b/, why: 'SQL 语句' },
  { pattern: /\boutcome\b/i, why: '内部字段名（应写"结果"）' },
  { pattern: /\bJWT\b|\bBearer\b/i, why: '认证协议术语' },
  { pattern: /\bscope\b/i, why: '内部权限字段（应写"权限范围"）' },
  { pattern: /\btenant\b/i, why: '内部账号字段（应写"账号/组织"）' },
  { pattern: /\btoken\b/i, why: '认证字段 token（应写"登录凭证"）' },
  {
    pattern: /[A-Za-z_][A-Za-z0-9_]*\s*=\s*[^\s，。；、]+/,
    why: '键值形式的机器串',
  },
  {
    pattern:
      /Traceback|Exception|ENOENT|ECONNREFUSED|PermissionError|FileNotFoundError|Internal Server Error|Bad Gateway|Service Unavailable|Gateway Timeout|Not Found|Unauthorized|Forbidden/i,
    why: '英文异常原文',
  },
  { pattern: /\bError:|\bError\b/i, why: '英文异常原文' },
]
