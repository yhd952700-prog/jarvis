# LOCALMODEL-CHECK 2026-12-26

本地模型 harness 核查。判定唯一权威
`src/common/localmodel_value.py`（TS 核心裁定形状清洗；
fallback/offline 既有判定未重做）。守卫
`tests/test_localmodel_check_20261226.py`，离线 mock TS 裁定，
探针先实证、先红后修。

## 真缺陷与修复

1. **假 ready**：裁定 `ready="false"`/`available="false"`
   经 bool() 读真，离线面报 offline_ready。现只有真 True
   且真后端行 available 才 ready，pick 只认可用真后端。
2. **垃圾行崩面**：backend 行缺键/未知枚举 KeyError 崩
   status 面。现白名单清洗、坏行跳过、重复后端首条胜，
   status_tier 与 ready 不一致读 engine_missing。
3. **垃圾 chosen 落 llama**：route `chosen="banana"` 落
   llama_cpp 加载路，垃圾 error_code 照信。现全判定
   fail-closed unknown_backend，needs_pick 只有真 True。
4. **probe 模型名骑行**：models 裸串取首字、容器首项
   repr 进状态面。现只认 list 首项有界单行字符串。
5. **load 崩面/并发**：Llama 构造异常裸抛；generate 与
   unload 并发无锁。现构造失败读 llama_cpp_failed，
   llama 生成持锁、卸载后诚实 no_local_model。

## 残留

存量坏行不回写（删数据待 Hughes 批）；Ollama 私网地址
为既有口径（allow_private_service）未动。CI 终态、全量
conftest、常驻旧树、真 GGUF/Ollama 未验。
