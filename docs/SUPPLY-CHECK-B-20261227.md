# SUPPLY-CHECK-B 20261227

供应链残留面续批（supply-check 首批、sbom-check a/b 已判定面未重做，
探针只临时目录先实证全中）。判定仍归唯一权威
`src/common/sbom_value.py`，无第二判定。

真缺陷与修复：
1. 版本形状未判定：`alpha==1.0@https://evil/x.whl`、`==../../evil`、
   `==banana!!`、贴连选项 `==1.0--extra-index-url=...`、贴连哈希
   全读 pinned ok。现版本须 PEP 440 形状；extras 合法 pin
   `alpha[extra]==1.0` 此前误读 unpinned，现照过。
2. pin 后尾随垃圾未判定：`alpha==1.0 banana/URL --hash=...` 照 ok，
   标记 `; banana` 照 ok。现 pin 后只许 --hash 与判定环境标记
   （已知变量+比较），真标记 `sys_platform == 'win32'` 照过。
3. 注释续行藏行：`# pad \` 续行吞掉下一行未钉要求，余下 pin 读 ok。
   现注释不续行，被吞行照判。
4. 许可证空话照过：Unknown license/N/A/proprietary/no license/-/
   LicenseRef-Proprietary 与残缺表达式 `MIT OR`、`((MIT` 全读有
   许可证。现空话短语归一判定、SPDX 表达式语法判定（AND/OR/WITH
   平衡），真表达式与 Apache License 2.0 名称照过。
5. SBOM specVersion 垃圾（banana）照过、name=unknown/version=latest
   照过、foo.bar 与 foo-bar 重复名漏检（规范化只换下划线）。现
   specVersion 须 1.x、unknown/latest 读缺失、重复名与锁文件同
   规范化。candidate20 旧 fixture 同步 sbom-b versionless 契约
   （补 version，断言不变）。
6. 漏洞未判定严重度证据被 low 掩盖：database_specific 字符串/
   负数 cvss_score、垃圾 severity、非 dict database_specific 全
   静默丢弃读 pass。现 present 未判定即 unknown fail；真 OSV
   severity 列表 [{type:CVSS_V3,score:"9.8"}] 此前读 unknown，
   现按分数判定；包 version/ecosystem 在场垃圾读 fail。

验证：守卫 tests/test_supply_check_b_20261227.py 先红 6 后绿 6；
窄回归守卫+supply 首批+sbom a/b+candidate20 40 passed
（--noconftest 高载标注，generate 两测因稀疏树缺
scripts/generate_sbom.py 排除，终态以 CI 为准）；真实
packaging/ci-*-requirements.txt 四份仍判定 ok；ruff F,E9 净；
tests 零删除。
存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真上游报告。
