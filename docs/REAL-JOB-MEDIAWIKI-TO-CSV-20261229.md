# Real job: mediawiki to-csv (wiring100, job 91)
后端+CLI+API runner 同批真接通（catalog 91, api_connected 91, pending 0, frontend 0）。
`.mediawiki` 文件夹转 CSV 结构计数清单 + manifest sha256；标题/段落/链接/模板/引用/分类/正文永不导出，坏文件记 failed，输出在源内拒绝。
半成品标欠账：前端入口未接、Hughes 点不到、未推公开、CI 未验，不算还账。stdlib (PSF)，无新依赖。
