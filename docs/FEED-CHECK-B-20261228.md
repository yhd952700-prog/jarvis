# FEED-CHECK-B 20261228

订阅/feed 残留新形状核查；feed 首批、rss、source-c
已判定面未重做，探针只临时目录先实证。判定归唯一权威
`src/common/rss_value.py`（space 身份委托 grant、主机形状
委托 admin egress、拆分 secret 委托 grant）与
`src/common/feed_value.py`（markdown/关键词/verdict）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复

1. **链接凭证/secret/影子主机**：带密码链接、secret/
   拆分 secret 路径/查询/fragment、下划线/hex/八进制/
   十进制 inet_aton/编码/边缘连字符主机、编码穿越段
   照进条目与摘要。现拒绝；大小写/尾点/默认端口规范
   为一链接，IDN 转 punycode，普通查询/fragment/café
   路径/规范 IPv4 保留。
2. **Space 第二身份**：`agent:alice`/`alice:ads`/
   `alice::$DATA`/`%61lice`/`CON`/`alice/bob`/`../alice`/
   保留拼写照作订阅/摘要/账本 Space，与裸 Space 并存
   互不可见。现委托 grant 身份权威拒绝，`human:`/
   全角折叠为一 Space，`global_legacy`/café 保留；
   账本影子 space 行读面丢弃该字段。
3. **摘要 markdown 注入**：标题 `[click](javascript:…)`
   与 `![x](tracker)` 在 digest markdown 渲染成活链接/
   图片，主题/来源/摘要同病。现 markdown 面转义，
   items 平文不变。
4. **主题影子关键词/重复主题**：全角/不可见拆分关键词
   永不命中规范标题，`GPU`/`gpu` 两份主题重复标记。
   现关键词折叠判定、主题名大小写去重首写胜。
5. **verdict 造假残留**：重复 entry_index、titled 行
   title_id=-1、limit_text `007`/`-0`/全角数字照过
   对账。现拒绝，limit 只认规范 ASCII 十进制。
6. **订阅 URL 第二身份/未来发布时间**：大小写/尾点/
   默认端口/fragment 拼写是第二个订阅，2099 年
   published_at 照入账毒化排序/淘汰且与账本读面
   口径不一致。现 URL 规范化为一身份（fragment 丢弃），
   未来发布时间（>今+300s）读 None。

## 验证

守卫 `tests/test_feed_check_b_20261228.py` 先红 6 后绿 6；
窄回归见 journal（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：凭证/
secret/影子主机链接、影子 Space、今后拒绝，订阅 URL
规范化后与存量旧拼写行比对时以规范形为准。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、真抓取/
真账号。
