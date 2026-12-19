# Jarvis 外部插件 SDK（开发者文档）

版本：v1（FULLMARKS Step2 Wave 4，E16）· 状态：SDK + 一个只读外部插件已落地；
市场本身（上架 / 审核 / 分成）随商业化，不在本版。

## 1. 这是什么

外部插件是第三方代码在 Jarvis 里运行的唯一受控路径。插件**不进网关进程**：
安装时只校验不导入，执行时在审计钩子沙箱子进程里跑。与内置插件
（`src/kernels/plugin`，进程内加载）与技能包（`src/gateway/skills.py`）
是三条不同的线，不要混用。

路线图映射：#49 插件沙盒（本 SDK 的沙箱执行层）、#31 技能商店与 #675
生态市场（市场面随商业化，本版只搭 SDK 架子，不做上架/审核/分成）。

## 2. 插件包长什么样

一个目录，三件东西缺一不可：

```
my-plugin/
  manifest.json   # 声明（身份、入口、工具、权限）
  main.py         # 入口脚本（只一个文件入口）
  data.json       # 包内自带数据（可选；只读）
```

### manifest.json

```json
{
  "id": "readonly-greetings",
  "name": "Readonly Greetings",
  "version": "1.0.0",
  "description": "一句话说明插件是干什么的。",
  "entrypoint": "main.py",
  "tools": [
    {"name": "greet", "description": "按语言代码返回一句问候语。"}
  ],
  "permissions": ["read_own_files"],
  "network": false
}
```

字段规则（校验失败即拒绝安装，不留商量余地）：

| 字段 | 规则 |
|---|---|
| `id` | 小写字母/数字/下划线/连字符，首字符字母或数字，最长 64。 |
| `name` / `version` | 非空字符串。 |
| `entrypoint` | 包内相对 `.py` 路径，不许绝对路径、不许 `..`。 |
| `tools` | 至少一个；工具名小写字母开头，只含小写字母/数字/下划线，包内唯一；跨插件重名在注册时拒绝。 |
| `permissions` | 只允许 `read_own_files`、`write_run_dir`、`network`；未知权限一律拒绝安装。 |
| `network` | 布尔值；为 `true` 时 `permissions` 须同时含 `network`。 |

包内不允许符号链接（含链接的包拒绝安装）。

## 3. 权限声明（声明了才有，声明了也不等于能用）

| 权限 | 含义 |  enforcement |
|---|---|---|
| `read_own_files` | 读自己包目录内的文件 | 沙箱审计钩子：包目录外读一律拒绝。 |
| `write_run_dir` | 写本次运行目录 | 沙箱审计钩子：运行目录外写一律拒绝。 |
| `network` | 联网 | manifest 声明 **且** 机主/管理员批准时带 network 标记，两者缺一不可；否则 `socket.connect` / `getaddrinfo` 直接拒绝。 |

没有声明的权限不存在申请路径；声明了的权限在批准前也不生效。

## 4. 生命周期（安装 → 注册 → 执行 → 卸载）

| 步骤 | 端点 | 谁能调 | 做了什么 |
|---|---|---|---|
| 安装 | `POST /v1/external-plugins` `{"source_dir": "<本机包目录>"}` | 管理员 | 校验 manifest、拷包进数据目录、记录入口脚本 SHA-256；**不导入代码**。 |
| 注册 | `POST /v1/external-plugins/{id}/register` | 管理员 | 重算入口哈希比对、登记工具名（重名拒绝）；仍不导入代码。 |
| 批准 | `POST /v1/external-plugins/{id}/approve` `{"network": false}` | 管理员 | 首次运行批准（fail-closed：没批准连进程都不拉起）；network 批准只对声明了 network 的插件有效。 |
| 执行 | `POST /v1/external-plugins/{id}/execute` `{"tool": "...", "params": {...}}` | 管理员 | 沙箱子进程跑入口；成功 200，沙箱越界 403 `sandbox_denied`，插件自身失败 502。 |
| 卸载 | `DELETE /v1/external-plugins/{id}` | 管理员 | 删包目录 + 注册记录；之后再执行即 404。 |
| 查看 | `GET /v1/external-plugins` / `GET /v1/external-plugins/{id}` | 人类主 | 真实注册状态（installed / registered、approved与否）。 |

安装只接受本机目录（`source_dir`），不接受 URL 下载——外部代码进系统
的口子只有一个，且每一步都有审计事件（`v10.external_plugin.*`）。

## 5. 沙箱边界（越界即拒绝，不存在“先跑起来再说”）

执行时子进程挂审计钩子，与技能包沙箱同一套规则：

* 读：只允许运行目录、插件包目录、Python 运行时库；其余一律拒绝
  （符号链接按解析后的真实路径判定）。
* 写：只允许运行目录。
* 联网：默认拒绝；只在 manifest 声明 + 批准带 network 标记时放行。
* 原生库：`ctypes.dlopen` / `dlsym` 一律拒绝。
* 篡改：执行前重算入口脚本 SHA-256，与安装记录不一致即拒绝——
  批准后改脚本不能再用旧批准蒙混过关。
* 超时：默认 30 秒；超时即失败，不挂起。

## 6. 入口脚本约定

* 调用参数从环境变量 `JARVIS_SKILL_PARAMS` 读，JSON 形如
  `{"tool": "greet", "params": {"lang": "zh"}}`。
* 必须只打印**一个 JSON 对象**到 stdout（`{"summary": ..., ...}`）；
  多余输出会被当成失败文本处理。
* 返回码 0 为成功，非 0 为插件失败（网关回 502 并附摘要）。
* 脚本里不要 `import` 包目录外的本地模块——沙箱读规则会拒绝。

示例见 `examples/external-plugins/readonly-greetings/`（只读问候插件：
读包内 `greetings.json`，按语言代码返回一句问候语）。

## 7. 明确不做的事

* 市场：上架、审核、分成、排行榜、试用——随商业化（路线图 #675），
  本版不做；本 SDK 不产生任何收款行为。
* 通用 HTTP 执行口子：不设“传能力名就替你跑”的通用端点（设计决策
  §10.8.3-1）；执行只走已注册 + 已批准的声明工具。
* 进程内加载外部代码：外部插件永不 `import` 进网关进程。

## 8. 保险库凭证（vault_ref，批准后注入子进程 env）

manifest 可声明 `vault_ref`（单个对象或列表，1–8 个）引用保险库条目，
**绝不**在 manifest / params 里写 raw 凭证（出现即拒绝安装/执行）：

```json
{"vault_ref": {"entry_id": "<条目id>", "field": "password", "inject_as": "api_token"}}
```

* 执行请求须带 `agent_id`（批准绑定的员工，其实际 Space 须与插件
  Space 一致）；缺失或跨 Space 一律 fail-closed，不建审批、不执行。
* 未批准：execute 回 403 `vault_use_not_approved` 并建/复用绑
  条目+Space+员工的 credential 审批（保留边界，Hughes 批准）；
  批准后重试同一 execute 放行**一次**，重放须重新审批。
* 锁定 / 条目属其他 Space / 批准已被在途调用认领（409
  `vault_use_claimed`）：拒绝执行且不烧既有批准。
* 明文只进子进程环境变量 `JARVIS_VAULT_<INJECT_AS 大写>`
  （上例 `JARVIS_VAULT_API_TOKEN`），入口脚本用 `os.environ` 读取；
  不进 params、`input.json`、注册表、审批单、审计、日志与 HTTP
  响应，插件输出回显明文会被脱敏。`inject_as` 大小写不敏感重复
  在安装时拒绝（env 名碰撞）。
