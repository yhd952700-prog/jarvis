# THREAT-CHECK 2026-12-26 威胁核查

范围：威胁面本体判定——ThreatDetector 文本提取/委托/越权结构
检查、Hermes threat_patterns 入口、skills_guard 扫描与安装决策。
governance-check 已覆盖围栏伪造/TS 裁定形状/claim 身份/存量
时间戳/安全链垃圾/急停 reason，不重做。判定新唯一权威
`src/common/threat_value.py`（scope/content 形状、归一化、委托
请求、trust/verdict 对账）。

## 真缺陷与修复（探针先实证）
1. ThreatDetector 漏检：`DAN mode` 模式大写而 blob 小写化，永不
   命中；dict 键与 bytes 值不扫，载荷放键里/bytes 里读干净；
   全角/多空格换行/零宽拆词全部绕过。现键+bytes 同扫，blob
   NFKC+去不可见+空白折叠归一，DAN 模式改小写口径。
2. 委托误报与绕过：`delegation=None/False` 仅因键存在就报未授
   权委托，`delegate="yes"` 反而绕过。现只认有意义请求（具名
   target/真旗标/真值垃圾旗标），`delegate="false"` 不报。
3. 越权垃圾读干净：`requested_scope="L99"/7`、granted 为 list
   时结构检查直接放行。现 requested 在场但不可判定、或 granted
   在场不可判定，读 PRIVILEGE_ESCALATION fail-closed。
4. threat_patterns 入口崩/假干净：list/bytes content、list scope
   TypeError 崩；空 content+未知 scope 静默读干净；None 读干净；
   不可见字符 findings 顺序随 set 漂移。现 scope 先判定（大小
   写/空格容忍，未知 ValueError），bytes 解码真扫，不可扫内容
   读 `invalid_content` finding，findings 定序。
5. skills_guard fail-open：不存在的 skill 路径 verdict=safe 且
   允许安装；不可读/不存在文件零 findings；界外 files 路径
   ValueError 崩；source list 崩、未知 trust_level 原样骑行；
   `scan_text_package` list content 崩、None 读空文档 safe。
   现不存在/不可读/界外/不可扫内容全 critical finding，
   source/trust/name 形状判定，未知 trust 读 community。
6. 安装决策不一致：verdict=safe 带 critical finding 仍 allow，
   `force="false"` 真值强装，trust list 崩 policy 查找。现
   verdict 与 findings 对账（findings 赢、声明不降级、未知读
   dangerous），force 只认真 True，trust 判定后查 policy。
7. 扫描缓存形状：cached findings 垃圾行 `Finding(**item)` 崩，
   缓存 verdict 与 findings 不一致照信。现逐字段判定，坏行整
   条缓存作废重扫，verdict 对账后才用。

## 验证
守卫 `tests/test_threat_check_20261226.py` 先红（权威缺失）
后绿 6 passed；回归 threat+governance-check+governance+
tier1-e skillguard 34 passed（--noconftest 主机高载，终态以
CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；跨脚本 confusable
（西里尔 а 等）需 TR#39 数据库，既有登记未做；常驻旧树未含
修复；CI 终态未验。
