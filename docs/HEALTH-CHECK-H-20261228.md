# HEALTH-CHECK-H 20261228

健康残留影子/隐形/evil/一致性续批（e/f/g 拦停未做，本批续）。
判定仍归唯一权威 `src/common/health_value.py`，身份委托 grant
权威、拆分 secret 委托 grant，不另立副本。探针只临时目录先
实证全中。24 家嘲讽按 Hughes 令常开到变态真狠；本批还账点：
影子拼写就是第二个 Space、影子数字时刻永不提醒、日期尾巴
就是第二天、磁盘空闲能超过总量、未来缓存钉死 ok。

## 真缺陷与修复

1. **Space/id 第二身份**：`agent:alice`/`alice:ads`/`%61lice`/
   `CON`/`../alice`/边缘标点/双点照作 Space 与裸名并存，
   全角 alice 互不可见、list/delete/ack 够不着。现
   `remind_identity_or_none` 委托 grant 权威：全角/human:/
   填充折叠为一身份，命名空间/ADS/编码/Windows/穿越/保留
   （含 `global_legacy` 冒充、`*` 通配）拒绝；clean row
   id/space 同判定。
2. **文本影子/拆分 secret**：PUA/未分配字形、行首组合标记、
   `s.k-<token>`/`ghp/<token>` 照骑标签。现拒绝；café/中文/
   emoji 保留。
3. **时刻/日期影子**：`0８:0０` 影子数字时刻照收存盘却在
   clean row 被丢、永不提醒；`2026-12-28garbage`/
   `20261228` 日期截断照收、ack 与 due 规范日永不匹配。
   现时刻只认 ASCII 数字，日期只认规范 `YYYY-MM-DD`
   （填充规范化，ack/due 共用规范日）。
4. **磁盘/百分比/端口一致性**：free 超过总量照报 931GiB
   空闲（used+free>total 造假），-0.0 照骑 JSON，`08080`
   是 8080 第二拼写。现不一致读不可用、-0.0 归一、
   前导零端口拒绝。旧 b/d 夹具不一致真值配套改一致，
   不降断言。
5. **就绪缓存未来钉死**：篡改未来缓存戳让
   `now-cached<ttl` 恒真，stale ok 永不过期。现
   `judged_cache_fresh` 只认 `[now-ttl, now]`；接线键
   deadline/timeout 判定 exact 数值，evil-eq/NaN 不跑钩子、
   不分裂接线身份。
6. **verdict staged 一致性**：due eligible 小时 99 照过、
   label limit 200.0/select count True/delete removed True
   等值骑行、ack exists 垃圾真值。现 exact int/范围/布尔
   判定。

## 验证

守卫 `tests/test_health_check_h_20261228.py` 先红 6 后绿 6；
窄回归 health a/b/c/d 28 passed + 磁盘两例改夹具后绿，
dual life-health-remind + health-judgement 7 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：命名空间/
ADS/编码/保留 Space 与 id、影子文本/时刻、非规范日期、
前导零端口今后拒绝，全角 Space 折叠为一身份。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真宿主测量。
