# SBOM-CHECK-D 20261227

范围：清单残留影子/隐形/一致性形状；sbom 首批/b/c、supply 首批/b/e、license a-e、notice a-e 已判定面未重做，探针只临时目录先实证。判定仍归唯一权威 `src/common/sbom_value.py`（WITH 已知例外委托 `notice_value.known_exception`，sole list 不复制）。

## 真缺陷与修复
1. 影子身份分裂：全角/西里尔同形拼写的组件名与 bom-ref 是两个身份，重复检查躲过；影子词表（type/scope/许可证表达式）读垃圾。现判定折叠 NFKD+同形+去组合标记（只判不改存量/呈现文本），重复按规范身份，影子词表读真值；café/中文名保留。
2. 组合标记拆分 secret（`sk-<组合标记><token>`）绕 exact 脱敏进组件名/锁文件 findings；纯标点名（`!!!`）照存。现 compact 拼写同判定，文本须字母/数字/符号实质。
3. evil str 子类键在组件/漏洞 dict 查找跑 eq 钩子崩判定；全角影子键与判定键双读。现 exact-str-key 视图（顶层/组件/许可证/hashes/party/描述条目/漏洞各层），evil/规范重复键整份拒绝。
4. 描述字段在场不判：group/description/copyright/externalReferences/properties 里的 secret 照骑通过 SBOM。现 present 即判定 secret/隐形/有界（描述界 4096，真实 property 值约 800 字保留；空值是缺席不误杀）。同 alg 变体 hash（真实 SBOM node win-x64/arm64）是合法形状，未立冲突规则——探针误判已撤。
5. 漏洞影子拼写：全角 severity/ecosystem/CVE id/alias 读未知或整份失败，影子包名与判定包双行、低重复可遮 critical。现影子读真值，findings 按规范包+advisory 身份合并保留最重。

## 验证
- 守卫 `tests/test_sbom_check_d_20261227.py` 先红 5 后绿 5。
- 真实 SBOM 1040 组件 missing 265 与修前一致、duplicates 0（描述判定初版误杀 2 组件：空 property 值与变体 hash，批内修正后复测一致）。
- 窄回归守卫+sbom 首批/b/c+supply 首批/b/e 41 passed（`--noconftest` 高载标注，generate 两测补 scripts 后绿，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
- 存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
