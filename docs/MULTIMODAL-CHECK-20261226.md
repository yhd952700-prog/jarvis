# MULTIMODAL-CHECK 2026-12-26 多模态核查登记

vision/perception-check 已覆盖 perception 输入/记录与 gateway
multimodal HTTP 面，不重做；本批查残留多模态响应面：
providers content-parts（OpenAI 兼容/Anthropic/Gemini）文本提取。
新唯一权威 `src/common/multimodal_value.py`。

## 真缺陷与修复（探针先实证，守卫先红 5 后绿 5）
1. **非文本 part 冒充回复**：image/thinking/tool part 带 `text`
   字段原样拼进回复（Anthropic server_tool_use/redacted_thinking
   同病，只跳四种）。现只认 text/output_text/input_text 与无
   type 的裸文本 part，其余一律不进回复。
2. **容器 content repr 骑行**：dict content 原 `str()` 成 repr
   （token 字段照出），int/bool 读 "123"/"True"。现单 part
   dict 只取 text，垃圾读空。
3. **爆炸属性崩提取**：SDK part `.text` 属性爆炸、type 为
   `__eq__` 爆炸对象原崩。现安全取属性、type 只认字符串。
4. **payload 形状**：choices 为 tuple、choice/message 为 SDK
   对象原读空。现 dict/对象同口径，爆炸 content 读空不崩。
5. **假非空回复**：`_require_nonempty_text` 对 int/list/dict
   用 `str()` 判非空并原样返回（Gemini 非字符串 response.text
   可当成功回复）。现只有真非空白字符串过门。

残留：存量坏行不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真账号多模态回复。
