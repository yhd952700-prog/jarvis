# TEXT-CHECK 20261227

范围：文本残留面——知识文件类型 caller verdict 回填
（filetype_action/mime_for/validate_suffix/supported_types/
extract_content 分支）、提取输入/委托结果/错误形状、
html_sanitize exact 文本与状态版本。encoding/codec/json/parse/
caption/subtitle/chunking/knowledge-d 适配信封已判定未重做，
探针只临时目录实证全中。判定唯一权威
`src/common/text_value.py`，secret 键名委托
`redaction._is_secret_key`。

真缺陷与修复：
1. verdict 回填未判定：容器 action/mime repr（含 secret）骑行、
   非映射崩、额外 secret 键照收、supported 裸串拆字、
   supported_types 裸串拆单字/垃圾项骑行。现 exact 键集 +
   action/mime/supported 形状 + 与 staged suffix 事实对账
   （known↔非 unsupported、unsupported↔octet-stream），
   垃圾中性 503。
2. filename/suffix 垃圾裸崩、十万字/控制字符文件名照收。
   现 exact 有界无控制判定，垃圾 TypeError 中性不回吐，
   垃圾后缀读未知。
3. extract 输入：容器 description/path 裸崩、十万字说明照索引、
   `allow_low_quality="false"` 真值透传。现 exact 判定，
   说明封顶 4096，旗标只认真 True，path 只认具体 Path 类。
4. 委托结果照信：容器 text/title、page_count="false"、
   secret metadata 原样进 ExtractedContent。现结果判定，
   metadata secret 键丢弃、值 exact 有界，垃圾中性 422。
5. 提取错误原文回吐 + 垃圾 code/status 照收。现中性文案，
   code/status 判定回落 extraction_failed/422。
6. html_sanitize：str 子类钩子照进、攻击者类型名无界回吐进
   错误、状态 version str() 强转。现 exact 文本判定，
   错误中性，version exact 有界。

验证：守卫先红 6 后绿 6 passed；窄回归守卫+dual filetype+
knowledge-d+chunking 26 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 nh3（本 venv 缺）、真账号。
