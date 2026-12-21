# headroom 裁剪审（2026-12-20，headroom-ai==0.46.0）

对象：PyPI `headroom-ai==0.46.0`（import 名 `headroom`），Apache-2.0
（wheel 内 dist-info/licenses/LICENSE 全文 + NOTICE，Copyright 2025
Headroom Contributors；NOTICE 随 wheel 保留，见根 NOTICE.md）。
集成位：裁剪式 library，只取 compress 管线；proxy/wrap/MCP 位
否决，不作第二模型网关（与 model_hub 冲突）。

## 依赖面裁剪

- METADATA 基础 Requires-Dist 12 项；全量解析 69 包（litellm 连带
  boto3/openai/huggingface-hub/tokenizers 等）。
- 实测 compress 管线不需要 litellm / ast-grep-cli / hf-xet：
  `--no-deps` 本体 + 9 最小依赖（opentelemetry-api>=1.45.2,<1.46、
  tiktoken>=0.5.0、pydantic>=2.0.0、click>=8.5.0、rich>=13.0.0、
  pyyaml>=6.0、tomlkit>=0.15.2,<1.0、truststore>=0.10.0、
  filelock>=4.2.1，约束抄 METADATA 实查）import 与压缩全通，
  venv 24 包/110M（POC 与集成真跑两次复现）。
- 本体绝不进 pyproject dependencies/extra（声明即拉 litellm）；
  声明面 = `packaging/headroom-minimal-requirements.txt` 锁版清单
  + `scripts/install_context_compression.py`（--no-deps 安装）+
  pyproject `context-compression` extra（只声明 9 最小依赖）。
  依赖声明门 `scripts/verify_dependency_declaration_surface.py`
  已认该清单为声明面（headroom→headroom-ai 别名）。

## import 图裁剪（实测）

本体 53M/600 个 .py，含 proxy/、providers/、telemetry/、cli/、
copilot 凭证面、dashboard/、tray/、memory/。裸 `import headroom`
实测加载 75 个 headroom 模块，连带 proxy/providers/telemetry
子包（observability.metrics 直接 import
proxy.savings_attribution，硬依赖，import 封锁即失败）。

集成裁剪：`src/ai/context_compression.py` 在 import 前装 stub
finder + 预置 stub——proxy/providers/telemetry/dashboard/tray/
cli/memory 及任何 copilot 模块只得到空 stub，真代码永不执行。
实测（集成真跑脚本）：

- 禁止面真模块加载数 = 0（stub 名单：proxy 及 4 子模块、
  providers.base、telemetry 及 3 子模块、dashboard/tray/cli/
  memory；copilot 零模块）。
- 裁剪后压缩结果与未裁剪逐字一致（日志 65027→224 token、
  JSON agent-lossless 10830→3272 token lossless=True，样本同
  POC 形态）。

## 离线与缓存隔离（实测）

- beacon 默认开 opt-out；集成写死 HEADROOM_OFFLINE=1、
  HEADROOM_BEACON=off、HEADROOM_TELEMETRY=off、DO_NOT_TRACK=1
  （import 前强制覆盖），socket connect 拦截 + strace 复跑零外连。
- headroom 自身 CCR 全局缓存默认落 ~/.headroom/ccr_store.db
  （跨 Space 泄漏面，实测复现）；集成另写死 HEADROOM_STATELESS=1
  + HEADROOM_WORKSPACE_DIR/CONFIG_DIR 指向 JARVIS 自有隔离目录，
  实测零落盘。日志原文只由 JARVIS 按 (space_id, token) 自存
  （TTL 24h、每 Space 64 条/32MB 上限），压缩文本中 headroom
  Retrieve hash 标记替换为 JARVIS 取回标记，取回走 Space 成员门。

## 升级负测登记（依赖面变化）

升级 headroom 版本前必须重跑并更新本文件：

1. METADATA Requires-Dist 变化（新增硬依赖/约束收紧）——最小
   清单与 extra 同步，litellm 仍须可剥离，否则否决升级。
2. import 图：禁止面真模块仍为 0，stub 名单变化登记。
3. 零外连负测（socket 拦截或 strace）+ CCR 零落盘复核。
4. JSON 无损（lossless=True）与日志压缩真数 + Retrieve 标记
   形态复核（标记正则随形态更新）。
5. 许可证/NOTICE 变化复核，oss-registry 同步。

未验：真实脏数据保真率、长会话多轮压缩叠加、Windows 真机
（Rust _core/onnxruntime dylib 路径为上游 Windows 门控代码，
本机 Linux 未验）。
