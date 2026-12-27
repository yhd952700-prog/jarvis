# ASANA-CHECK 2026-12-26

Asana 适配器本体核查。判定唯一权威
`src/common/asana_value.py`（通用布尔/计数/深拷贝委托
`crm_value`，路径段转义归 `path_quote`，配置形状归
`integration_value` 既有权威未重做）。守卫
`tests/test_asana_check_20261226.py`，离线 mock，
探针先实证、先红后修。

## 真缺陷与修复

1. **kwargs 覆盖/审批单漏入**：`create_task` 的
   `workspace="evil"` kwarg 覆盖具名 workspace，
   `approval_id` 经 **kwargs 原样进 task/project/comment
   载荷，未知键照发。现白名单逐键判定（bool/gid/text/
   date/datetime/gid_list/json），approval_id 不进载荷，
   未知键零调用拒绝。
2. **假值旗标**：`completed="false"`、`public="false"`、
   `is_pinned="false"` 照发，`archived="false"` 经
   str().lower() 照发 "false" 串；读面
   completed/archived/public/is_organization/is_pinned
   ="false" 原样骑行读真。现写面须真 bool，读面只有
   真 True。
3. **形状垃圾照发/崩面**：list name/tags 裸串照发，list
   gid 被 quote 成 repr 路径，delete list gid 缓存键
   unhashable 崩，limit="x"/True、opt_fields list、
   insert_before list、due_on 垃圾日期、due_on+due_at
   同给、空 update 照发空 PUT。现写面全判定零调用拒绝，
   tags 裸串是一个条目。
4. **读面崩整表/repr 骑行**：tasks/projects/workspaces/
   attachments 坏行 AttributeError 崩整表，assignee/
   workspace/parent/projects 垃圾形状崩，id/name 容器
   原样骑行，extra 浅别名，next_page 垃圾原样。现坏行/
   无 gid 行跳过、字段清洗、extra 深拷贝，数据类直构
   同判定。
5. **URL**：`javascript:` permalink/download/view/
   permanent 原样骑行。现只认 http(s) 有 host 无
   userinfo，垃圾读空。
6. **connect 身份**：users/me gid/name/email 为 list
   照样 CONNECTED 或崩，workspace gid list 骑行进后续
   调用。现身份清洗，无 gid 读 ERROR 拒绝，workspace
   取首个合法 gid。

## 登记残留

- 存量坏行不回写清洗（删数据待 Hughes 批）。
- 真 Asana 账号、CI 终态、全量 conftest、常驻旧树
  未验，终局证明仍是 CI。
