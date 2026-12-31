# 半成品库存清点 next1（2026-12-29，线5闭环）

Hughes 改正令：半成品不算完成，最后一步闭环才算还账；分工不变，
各线交错清库存。本清单是清点实证，不是完成、不是还账。

基线实测：本地 integration `cbde98c2e`（proof43，openapi deprecated 归零）。

## 本批真闭一项：SBOM 再生
- 探针：守卫 `tests/test_closure_sbom1_guard.py` 先红 1
  （requirements 漂移 base58/cbor2/jellyfish/jmespath/requests-file/
  tldextract 六家不在 SBOM），巡逻新库合入时 SBOM 没同批再生。
- 真再生 `docs/compliance/sbom-cyclonedx.json`（CycloneDX 成熟工具
  cyclonedx-py，`scripts/generate_sbom.py`）：1072 -> 1078 components，
  requirements pinned 315，脚本自验与 requirements+native+ported+
  dual-engine+frontend+dev-gate+trimmed 恰好一致，uv.lock 527 一致。
- 守卫名单补 jsonpatch/distro/jmespath/jellyfish/tldextract/cbor2/
  dnspython/base58，覆盖门 23 -> 32，防再漏。
- 欠账：合本地未推公开、CI 未验，不算还账；巡逻再加库 SBOM 须同批再生。

## 库存现状（实测计数，负责人不变）
- 未推公开：同步基 261d36978 起 71 提交未同步，线1 ci-watch 单例
  等 CI 终态小批 cherry-pick，永不 merge integration / push --tags。
- 真活：docs/REAL-JOB-*-20261229.md 66 份，后端+CLI 真接通，
  前端入口未接（线2+线3），Hughes 点不到，不算还账。
- 巡逻库：docs/*REALRUN*20261229.md 32 份，库层真装，日常入口未接。
- 删旧：openapi deprecated 5 -> 0（proof43 真迁删），6 面已删、
  release-lock 44 已重盖章；src 内仍有未挂载 deprecated router 定义，
  未核是否死代码，下一批核挂载后真删或留证，不摘标糊弄。
- 老四条全欠：CI 红/真后端没接/Windows 没验/正式包 Release 零。

未验：CI 终态、全量 conftest、Windows 真机、Hughes 目检、前端入口、真切换。
