# Real job: ipynb to-csv (wiring108)
`.ipynb` Jupyter 笔记本文件夹转 CSV 清单（cell/code/markdown/raw/other/output/executed_code 计数 + has_kernelspec/has_language_info + nbformat 版本）+manifest sha256。单元格源码/输出文字/元数据值永不导出，坏文件记 failed 不崩，输出在源内拒绝。CLI `ipynb to-csv`，catalog 95→96，API runner 同批接通不留 pending。前端入口未接标欠账，半成品不算还账。
