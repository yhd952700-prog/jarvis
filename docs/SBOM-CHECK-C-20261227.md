# SBOM-CHECK-C 20261227

范围：清单残留 exact/secret/无界/一致性形状；sbom 首批/b、supply 首批/b/e、license/notice 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/sbom_value.py`（WITH 已知例外委托 `notice_value.known_exception`，sole list 不复制）。

## 真缺陷与修复
1. 空格拆分 secret（`sk- <token>`）照进组件名/漏洞 id/findings。现 `_text` compact 拼写同判定。
2. 组件身份字段在场不判：type/scope 垃圾、purl 非 pkg 形、bom-ref secret/重复、hashes 算法/长度/hex 垃圾、supplier secret/字符串形、name 路径穿越/URL 形照过。现全判定（缺席仍缺席；scoped npm purl 与真 SBOM 形状保留），bom-ref 重复进 duplicates。
3. SPDX `MIT WITH BananaException` 照读授权。现 WITH 只认已知例外（Classpath 等保留）。
4. 锁文件 extras 影子重复（`My_Extra,my-extra`）照 pinned。现规范化 extras 去重判定（marker 后 hash 为既有合法契约，保留）。
5. 漏洞 severity type 垃圾（`BANANA`+score 1.0）造 low pass；CVSS 0.0 读 unjudged；id 垃圾形与 aliases secret/字符串形照骑。现 type 只认 CVSS_V2/V3/V4，0.0 为已判定 none（low 桶），id/aliases token 形有界判定。

## 验证
- 守卫 `tests/test_sbom_check_c_20261227.py` 先红 5 后绿 5。
- 真实 SBOM 1040 组件 missing 与修前一致（见 journal 实测数），duplicates 0。
- 窄回归与 ruff/premerge 见 journal（`--noconftest` 高载标注，终态以 CI 为准）；tests 零删除。
- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
