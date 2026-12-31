# NOTICE-CHECK-E 20261227（声明核查续批 e）

范围：声明残留影子/隐形/一致性形状。notice 首批、notice-b
（限制性拼写/隐形 dist/重复字段/续行注入/许可证真实文件/钉版/
atomic_write）、notice-d（名称整串/SPDX 表达式/home/pins 非钉
中止/copyright 遮盖/有界物化）、license/supply/sbom 已判定面
未重做。探针只临时目录先实证全中。判定仍归唯一权威
`src/common/notice_value.py`，生成器 `packaging/third_party_notices.py`
只做规范解析与一致性对账。

## 真缺陷与修复

1. **拆分 secret 骑行**：`MIT sk- <token>`、NBSP/组合标记变体、
   `https://example.com/sk-/<token>` 此前照进许可证/来源单元格。
   现相邻段（空格/斜杠拆分、组合标记剥离）拼回扫描同判。
2. **影子拼写分裂**：全角 `ＭＩＴ` 读未知中止、`ｃlasspath-exception`
   读未知例外。现 `_clean`/`known_exception` NFKC+Zs 折叠，
   全角 GPL 同读限制性。
3. **分类器影子间距遮盖**：`License::OSI Approved::GPL-3.0`
   （无空格/tab/NBSP）此前被忽略，MIT 表达式遮盖 GPL 声明。
   现分类器规范解析（空白折叠、`::` 可选空格），声明规范去重
   并封 64 条，METADATA 头部封 1000 条，单 BOM 接受。
4. **宽松族不一致**：Boost `BSL-1.0`/`Boost Software License`、
   `CC-BY-4.0`、`Public Domain` 在 license_value 为宽松族，
   notices 却读限制性中止。现与 license_value 同表（MPL 注册
   放行不变）；Business Source `BSL-1.1`、CC-BY-NC 仍限制性。
5. **dist-info 目录名影子**：目录 `evilpkg-9.9.dist-info` 内
   METADATA 写 `innocent 1.0` 此前照列。现目录名与
   METADATA 名称/版本规范对账，不一致中止（真实 tools-venv
   158 包对账零误杀）。
6. **home/版本/pins 形状**：十进制/十六进制/八进制 IP 与 IPv6
   zone home 此前照列（规范 `127.0.0.1`/`[::1]` 保留）；版本
   `1.0.`/`1..0` 照收；pins 内联 `--hash=garbage` 被丢弃未判、
   重复 extras `a[x,X]` 照收。现全判定，pins 单 BOM 接受。

## 验证

守卫 `tests/test_notice_check_e_guard.py` 先红 6 后绿 6；
窄回归 notice 首批/b/d/e 20 passed（`--noconftest` 高载标注，
终态以 CI 为准）；真实 tools-venv 158 dist-info collect 限制性
命中 10，与修前一致；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机 payload、真账号。
