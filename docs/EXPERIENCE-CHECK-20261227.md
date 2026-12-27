# EXPERIENCE-CHECK 2026-12-27

经验残留面：`src/intelligence/correction.py` ExperienceLedger
（+ 网关 intelligence_api experience 端点形状）；verification.py
ExperienceEngine（verification-check）与 episodic
（episode-check）已判定面未重做，探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/experience_value.py`（上限镜像网关
ExperienceIn，直连 API 不再绕过）。

1. `expires_at` 容器 secret/垃圾日期照收照回吐；过期候选仍
   读 live candidate 且照样触发冲突。现只认有界 ISO，
   过期读 `expired`、不触发冲突。
2. text 20 万字无界、key 换行、space 10 万字（sidecar
   报错原文）。现字段有界、标签单行、space 有界，
   中性 IntelError 零回吐；字段 trim 后判定，空白变体
   key 不再绕冲突检测。
3. 篡改存量行原样列出：`status="applied"`、
   `auto_applied=True`、容器 secret、conflict 字符串。
   现读面清洗，status/auto_applied 永不取存量，
   未知键丢弃，垃圾行跳过。
4. 坏行（缺键/非 dict）与 `_rows` 非 list 崩 list/add。
   现清洗后判定，坏行不拖垮。
5. 篡改 id 计数器发重复/字符串/bool id。现判定唯一
   正整数，垃圾计数器按存量最大 id+1。

## 验证

守卫 `tests/test_experience_check_20261227.py` 先红 5 后绿
5 passed；回归 intel20+dual-correction+本批 21 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据；台账进程内、persisted
恒 False 不变）。未验：CI 终态、全量 conftest、常驻旧树、
真账号网关、Windows 真机。
