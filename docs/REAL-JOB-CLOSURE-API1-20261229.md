# 真活闭环 API 第一批（2026-12-29，线4）

Hughes 20:53 改正令：半成品不算完成，最后一步闭环才算还账。
46 件真活此前只有后端+CLI、前端入口 0，Hughes 点不到 = 半成品欠账。
本批接后端 API 供前端入口；API 通 ≠ 前端点到，不算还账。

## 端点（require_human 闸门，include_router 层挂）

- `GET /v1/real-jobs/catalog`：46 件清单，每件标
  `api_connected` / `frontend_connected=false`，总数/已接/未接计数。
- `POST /v1/real-jobs/run/{job_id}`：body `{src, out, options?}`，
  真跑对应 `src.documents.*_job` 函数，返回 manifest 标量摘要。
  未接件 501、未知件 404、job 拒绝（输出在源内等）400。

## 已接 12 件（常用优先）

docs-convert、docs-html、images-webp、images-resize、pdf-merge、
pdf-extract、sheets-merge、qr-batch、archive-zip、archive-unzip、
files-duplicates、text-merge。options 白名单：quality 1..100、
max_width 16..20000，越界 400。

## 未接 34 件（标欠账，按批穿插）

images-contact-sheet、images-to-pdf、images-strip-metadata、pdf-split、
sheets-to-csv、contacts-to-csv、contacts-merge、calendar-to-csv、
calendar-merge、mail-to-csv、plist-to-json、json-to-csv、yaml-to-json、
toml-to-json、xml-to-json、ini-to-json、csv-to-json、sqlite-to-csv、
bookmarks-to-csv、feeds-to-csv、subtitles-to-csv、gpx-to-csv、
geojson-to-csv、har-to-csv、opml-to-csv、mbox-to-csv、tsv-to-csv、
epub-to-csv、wav-to-csv、tar-to-csv、zip-to-csv、cert-to-csv、
shortcut-to-csv、env-to-csv。

## 还欠什么

- 前端入口：工作台单例线（美化线）接 catalog/run，Hughes 点得到才算还。
- 真后端切换：CI 绿后线3 切换，常驻旧树上此 API 不存在。
- 未接 34 件按批穿插（Hughes 纠正：分工好就可以，不全线转闭环；
  下一批恢复真活新件）。
- openapi.yaml 同批再生（973 paths，新增 2 路径）。

守卫：`tests/test_real_job_closure_api1_20261229.py` 5 passed
（--noconftest 标注，CI 终态未验）。
