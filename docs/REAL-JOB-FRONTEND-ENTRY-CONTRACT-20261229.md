# REAL-JOB-FRONTEND-ENTRY-CONTRACT

还账第3条配合线2：98件真活 catalog 每件 frontend_entry 补齐 group/中文输入输出标签/占位/options schema（images-webp quality、images-resize max_width、images-contact-sheet cols，其余空），线2一个通用面板即可逐件接入口。frontend_connected 仍 False：面板未接+真后端未切换前 Hughes 点不到，不算还账。守卫 test_real_job_frontend_entry_contract_20261229 真跑 catalog 全件+freemind endpoint roundtrip。

wiring113 逐件真跑核（还账第3条，不新开99件）：只用契约字段拼 src/out 路径模拟线2面板，98件 endpoint 逐件 POST——91件空源200真跑、2件空源诚实400拒绝（images-to-pdf/sheets-merge「没有可…」不交付空文件）、5件本机 tools-venv 缺已声明库按名跳过（pdf-merge/pdf-split/pdf-extract 缺 pypdf、feeds-to-csv 缺 feedparser、subtitles-to-csv 缺 pysubs2，CI 全依赖环境须全跑）。真发现契约缺口：out_kind=file 不带扩展名，面板填无后缀路径逐件400——已补 frontend_entry.out_suffix（默认 .csv，例外 .png/.pdf/.xlsx/.zip/.json/.vcf/.ics/.md，folder 为 None）+ src_suffix（archive-unzip=.zip）+ out_placeholder 带后缀。守卫 test_real_job_entry_run_all_20261229 先红 KeyError 后绿，与 wiring112 契约守卫合跑 4 passed（--noconftest 标注）。frontend_connected 仍 0：线2面板未接+真后端未切换+Hughes 点不到，不销账。
