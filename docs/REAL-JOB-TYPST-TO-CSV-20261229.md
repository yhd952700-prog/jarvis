# 真活第93件 typst-to-csv（wiring104）
- `.typ` 文件夹转 CSV 清单 + manifest sha256，后端+CLI+API 同批真接通，catalog 93、api_connected 93、pending 0、frontend 0。
- 只计数：=/==/=== 标题、- 列表、+ 编号、#table、#figure、#link、$ 数学行、// 注释行。标题/链接 URL 与标签/图片路径/注释/正文永不导出，坏文件记 failed 不崩，输出在源内拒绝。
- stdlib 行型计数（PSF），不自研解析器冒充成熟、不新增依赖、无许可证变化。前端入口未接标欠账，不算还账。
