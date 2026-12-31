# 半成品总清点（2026-12-29 20:54 PST，线5闭环还账第一批）

Hughes 20:53 改正令：半成品不算完成，最后一步闭环才算还账；先清半成品库存再开新件。
本清单是清点实证，不是完成、不是还账。每项标闭环负责人和下一步。

基线实测：本地 integration `90f7f2a76`；公开仓头 `5c97dce8a`（ci53 同步，cherry-pick）；
同步基 integration `261d36978`。

## 1. 本地未推公开：5 提交

`261d36978..integration` 实测 5 提交未同步：
xxhash 巡逻、删旧 proof33、真活45 快捷方式、美化 b328、删旧 proof34。
另本批锁再生（xxhash 进 uv.lock 元数据 + requirements）待合。
- 闭环负责人：线1 ci-watch/public-sync 单例。
- 下一步：等新 CI 52681587364 终态，绿后小批 cherry-pick 这 5+1 提交，
  永不 merge integration、永不 push --tags；红则先修红。

## 2. 真活无前端入口：45 件已合 + 1 件在途

`docs/REAL-JOB-*-20261229.md` 实测 45 份（文档转换到快捷方式清单），
全部后端+CLI 真接通、判定 0，前端入口 0——Hughes 日常点不到。
第 46 件在途（real-job-wiring-46 分支基线 498c16570）。
- 闭环负责人：线2 工作台单例（入口）+ 线3 真后端（切换后才真可用）。
- 下一步：CI 绿→真后端切换→工作台接真活入口（一件先行端到端，
  再批量）；在此之前真活件数再涨也不算还账，线4 应优先接入口而非开新件。

## 3. 巡逻库无日常入口 + 锁/SBOM

`docs/*REALRUN*20261229.md` 实测 23 家库层真装真跑单出口
（humanize/RapidFuzz/ftfy/natsort/pathvalidate/holidays/pytimeparse2/Babel/
parse/send2trash/flashtext/pypinyin/slugify/inflect/sortedcontainers/
intervaltree/glom/pint/deepdiff/astral/zstandard/msgpack/xxhash），
日常入口 0。
锁实证：xxhash 已进 pyproject+NOTICE+uv.lock 包条目，但 uv.lock
元数据与 requirements.txt 漏登记（`uv lock --check` 红：
added xxhash>=3.5）——本批直接闭环：`uv lock` 补元数据、
requirements 按文件头命令再生（仅新增 xxhash==4.1.0，
其余为 via 注释 churn），`uv lock --check` 绿。
守卫 `tests/test_closure_lock_guard.py` 钉住：
pyproject 巡逻直接依赖必须出现在 requirements.txt，防再漏。
SBOM：只有 2026-12-27 检查报告（docs/SBOM-CHECK-*.md），
23 家新库未进 SBOM 再生——欠。
- 闭环负责人：锁本批已闭（待同步公开）；SBOM 欠合并协调员/线1；
  日常入口同第 2 项线2+线3。
- 下一步：SBOM 按 uv.lock 再生并核 NOTICE 23 家齐全，随正式包批。

## 4. 删旧 6 面等批

backup/export、backup/import、delete-my-data、recovery/local、
export/all、knowledge/query：调用方已迁完、彩排三幕过，
2026-12-29 12:56 已报 Hughes 一次批，未答复；export/recovery
另待 FILES 裁定 + Boss 重盖章。旧面后端仍在，未删。
- 闭环负责人：Hughes 批（6 面）+ FILES 裁定；执行线5。
- 下一步：批后同批真删 + openapi/client 再生 + release-lock 同步重盖章；
  批前 proof 批次不再开新件堆证据。

## 5. 老四条（总欠账）

CI 红（新 CI 在跑未终态）、真后端没接（常驻旧树 degraded mock）、
Windows 没验、正式包/Release 零。估计接通 2026-12-31 至 2027-01-02 挂墙。
- 闭环负责人：线1 CI 绿 → 线3 切换 → 线2 入口 → 正式包批。
- 下一步：只报新结果，绿链接到手才算第一根还账。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、
SBOM 再生、前端入口、真切换。
