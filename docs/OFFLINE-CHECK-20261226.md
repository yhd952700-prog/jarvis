# OFFLINE-CHECK 2026-12-26

判定收归新唯一权威 `src/common/offline_value.py`；connectivity/
local-model 配置形状已 fallback-check 覆盖，未重做。探针先实证。

## 真缺陷与修复
1. **假在线**：探针 `online="false"` 经 bool() 读在线。现只有
   真 True 在线，垃圾探针读离线不崩，detail/checked_at 容器清洗。
2. **后端行形状**：available 假值、坏行、未知能力名误标
   local_scheduler、selected_index 越界。现行清洗、未知能力跳过、
   下标判定。
3. **生成请求形状**：空白 prompt、未知/巨长 backend、bool
   max_tokens、未知字段 approval_id 全收。现 extra=forbid +
   判定器，垃圾 422。
4. **llama 输出 repr 骑行**：容器/数字 text str() 化成答案。
   现只认真文本，空/垃圾读 empty_response；load 后端名与
   LocalModelError message/code 同判定不 repr。

## 残留
存量坏行读面清洗不回写（删数据待 Hughes 批）；真本地模型/
真断网未验。
