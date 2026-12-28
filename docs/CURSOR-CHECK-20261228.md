# CURSOR-CHECK 2026-12-28

游标残留影子/隐形形状核查。pagination-check（page_value
per_page/page/cursor/envelope、GH/GL/Figma/Stripe 已判定面）与
event-check-e（cursor-stream 规范）未重做；探针只临时目录先实证。

## 真缺陷（探针实证）
1. page/crm/airtable/enterprise 游标判定各一份本地副本：
   bidi/零宽/NBSP/填充/非字符/纯标点/同形/secret 与分隔拆分
   secret 游标多面照骑，evil str 子类 strip/iter 钩子运行
   （crm/airtable/ent 造 secret、page 迭代钩子），全角拼写
   第二身份。
2. 读面 crm_page/slk_page/ntn_page 坏游标（bidi/secret）照骑
   或（slk）判定抛错崩读面。
3. Linear after 写面原样发、pageInfo endCursor/hasNextPage
   原样回（secret 游标、"false" 假下一页）；Monday cursor
   原样回（容器照骑）、boards/items 容器形状可崩。
4. Dropbox cursor 填充/纯标点照收、全角第二身份。

## 修复
唯一权威 `src/common/cursor_value.py`（cursor_or_none/
cursor_or_raise，身份委托 usage_value.usage_label_or_none，
内部空白拒绝）；page/crm/airtable/enterprise/slack/notion/
dropbox/Linear/Monday 游标面全部委托，本地副本删除。
全角规范一身份，café/CJK/base64 `+/=` 合法游标保留；
坏游标读面读 None 不崩，写面拒绝。

## 验证
守卫 tests/test_cursor_check_20261228.py 先红 4 后绿 5 passed；
窄回归 pagination/page/crm/airtable/enterprise/notion/slack/
dropbox/figma/hubspot 共 82 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/未验
存量坏行读面拒绝/读 None，不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：全角游标
今后规范为一身份，隐形/同形/secret 游标拒绝。未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号。
