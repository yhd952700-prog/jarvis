# 真活第92件 gemtext-to-csv（wiring103）
- `.gmi`/`.gemini` 文件夹转 CSV 清单 + manifest sha256，后端+CLI+API 同批真接通，catalog 92、api_connected 92、pending 0、frontend 0。
- 只计数：#/##/### 标题、=> 链接、* 列表、> 引用、``` 预格式化块、纯文本行；预格式化内不计标题/链接。标题/链接 URL 与标签/引用/正文永不导出，坏文件记 failed 不崩，输出在源内拒绝。
- stdlib 结构计数（PSF），不自研解析器冒充成熟、不新增依赖、无许可证变化。前端入口未接标欠账，不算还账。
